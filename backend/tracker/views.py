"""Vistas web y API. El API de dispositivos usa token; UI usa sesión y CSRF."""
import io
import json
import uuid
from datetime import timedelta
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError, RequestDataTooBig
from django.core.mail import EmailMessage
from django.db.models import Count
from django.http import (FileResponse, HttpResponse, HttpResponseBadRequest,
                         HttpResponseNotAllowed, JsonResponse)
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST
from friotrack.certificate import render_certificate
from friotrack.security import validate_temperature
from .models import (AssistanceRequest, AuditEvent, Delivery, Route, TemperatureReading,
                     ThermalAlert, Truck)
from .security import authenticate_device, is_manager, is_driver, require_driver, require_manager
from .services import get_driver_route, ingest_precalculated_alert, ingest_reading, validate_evidence
from .rate_limit import consume_device_request
from .thermal import evaluate_route, notify_alert, current_route_state
from accounts.permissions import allowed, can_view_route, can_operate_route


@login_required
def home(request):
    if is_manager(request.user): return redirect("dashboard")
    if is_driver(request.user): return redirect("driver_home")
    raise PermissionDenied("Usuario sin perfil asignado")


def build_fleet():
    """Combina estado de flota persistido y última muestra recibida; nunca inventa lectura."""
    trucks = list(Truck.objects.all().order_by("code"))
    last = {}
    for row in TemperatureReading.objects.select_related("route__truck").order_by("-recorded_at", "-received_at"):
        if row.truck_id not in last:
            last[row.truck_id] = row
    output = []
    for truck in trucks:
        reading = last.get(truck.pk)
        temperature = reading.temperature_c if reading else None
        severity = "sin_datos"
        if reading:
            state = current_route_state(reading.route)
            severity = {"NORMAL": "optima", "PRECAUCION": "fuera_meta",
                        "ALERTA_CRITICA": "critica", "CADENA_ROTA": "critica"}.get(state, "sin_datos")
        output.append({
            "code": truck.code, "plate": truck.plate, "city": truck.city,
            "state": truck.state, "state_label": truck.get_state_display(),
            "latitude": truck.latitude, "longitude": truck.longitude,
            "temp": temperature, "severity": severity,
            "last_at": reading.recorded_at.isoformat() if reading else None,
        })
    return output


def fleet_summary():
    counts = {key: 0 for key, label in Truck.State.choices}
    counts.update(dict(Truck.objects.values_list("state").annotate(n=Count("pk"))))
    return {
        "total": sum(counts.values()), "bodega": counts[Truck.State.BODEGA],
        "ruta": counts[Truck.State.RUTA], "entregado": counts[Truck.State.ENTREGADO],
        "rechazado": counts[Truck.State.RECHAZADO],
        "alertas": ThermalAlert.objects.filter(detected_at__gte=timezone.now()-timedelta(days=2)).count(),
    }


@login_required
def dashboard(request):
    require_manager(request.user)
    latest = list(ThermalAlert.objects.select_related("route", "route__truck").all()[:8])
    deliveries = list(Delivery.objects.select_related("route").order_by("-pk")[:7])
    return render(request, "tracker/dashboard.html", {
        "fleet": build_fleet(), "summary": fleet_summary(),
        "alerts": latest, "deliveries": deliveries, "is_demo": True,
    })


@login_required
@require_GET
def status_api(request):
    require_manager(request.user)
    return JsonResponse({"summary": fleet_summary(), "trucks": build_fleet()})


@login_required
@require_GET
def driver_status_api(request):
    """Solo entrega lecturas de rutas del conductor autenticado (OWASP A01)."""
    require_driver(request.user)
    route_code = request.GET.get("ruta", "")
    route = Route.objects.filter(
        driver=request.user, is_active=True, date=timezone.localdate(),
        code=route_code,
    ).first()
    if not route:
        return JsonResponse({"error": "Ruta no disponible para el conductor"}, status=404)
    state = current_route_state(route)
    latest = TemperatureReading.objects.filter(route=route).order_by("-recorded_at").first()
    return JsonResponse({
        "state": state, "critical": state in ("ALERTA_CRITICA", "CADENA_ROTA"),
        "temperature_c": latest.temperature_c if latest else None,
        "recorded_at": timezone.localtime(latest.recorded_at).strftime("%d/%m/%Y %H:%M") if latest else None,
    })


@login_required
def driver_home(request):
    require_driver(request.user)
    routes = list(Route.objects.filter(driver=request.user, is_active=True, date=timezone.localdate()).select_related("truck").order_by("code"))
    selected = request.GET.get("ruta", "")
    route = next((r for r in routes if r.code == selected), None) if selected else (routes[0] if routes else None)
    deliveries = list(Delivery.objects.filter(route=route).prefetch_related("lines").order_by("priority", "pk")) if route else []
    latest = TemperatureReading.objects.filter(route=route).order_by("-recorded_at").first() if route else None
    current_state = current_route_state(route) if route else "SIN_DATOS"
    return render(request, "tracker/driver.html", {
        "routes": routes, "route": route, "deliveries": deliveries,
        "latest": latest, "thermal_state": current_state,
        "assignments": route.truck.sensor_assignments.filter(ended_at__isnull=True,
            started_at__lte=timezone.now(), sensor__status="ACTIVO").select_related("sensor").order_by("sensor__code") if route else [],
    })


@login_required
@require_POST
def record_reading(request):
    require_driver(request.user)
    if not allowed(request.user, "register_readings"):
        raise PermissionDenied("Registro de lecturas no autorizado")
    route = get_driver_route(request.user, request.POST.get("route_id", ""))
    try:
        temp = validate_temperature(float(request.POST.get("temperature_c", "")))
    except (ValueError, TypeError):
        messages.error(request, "Temperatura inválida")
        return redirect(reverse("driver_home", query={"ruta": route.code}))
    try:
        ingest_reading(request.user, {"id": str(uuid.uuid4()), "route_id": route.code,
            "truck_id": route.truck.code, "driver_id": request.user.username,
            "timestamp_utc": timezone.now().isoformat(), "temperature_c": temp,
            "sensor_code": request.POST.get("sensor_code") or None})
    except ValidationError as exc:
        messages.error(request, "; ".join(exc.messages))
        return redirect(reverse("driver_home", query={"ruta": route.code}))
    messages.success(request, f"Lectura manual {temp:.1f} °C registrada para {route.code}")
    return redirect(reverse("driver_home", query={"ruta": route.code}))


@login_required
@require_POST
def update_delivery(request, pk):
    require_driver(request.user)
    delivery = get_object_or_404(Delivery.objects.select_related("route", "route__truck"), pk=pk)
    if not can_operate_route(request.user, delivery.route):
        raise PermissionDenied("La entrega no pertenece a este conductor")
    action = request.POST.get("action", "")
    if action not in ("ENTREGADO", "RECHAZADO"):
        return HttpResponseBadRequest("Acción no válida")
    if delivery.state in ("ENTREGADO", "RECHAZADO"):
        messages.warning(request, "La entrega ya fue cerrada")
        return redirect(reverse("driver_home", query={"ruta": delivery.route.code}))
    upload = request.FILES.get("evidence")
    note = request.POST.get("note", "").strip()[:1800]
    if action == "ENTREGADO":
        try:
            validate_evidence(upload)
        except ValidationError as err:
            messages.error(request, "; ".join(err.messages))
            return redirect(reverse("driver_home", query={"ruta": delivery.route.code}))
    elif not note:
        messages.error(request, "Debe indicar el motivo del rechazo")
        return redirect(reverse("driver_home", query={"ruta": delivery.route.code}))
    if upload:
        try:
            validate_evidence(upload)
        except ValidationError as err:
            messages.error(request, "; ".join(err.messages))
            return redirect(reverse("driver_home", query={"ruta": delivery.route.code}))
        delivery.evidence = upload
    delivery.state, delivery.note, delivery.completed_at = action, note, timezone.now()
    delivery.save()
    # Refleja el cierre completo de la ruta en los KPIs gerenciales.
    others_open = Delivery.objects.filter(route=delivery.route).exclude(state__in=["ENTREGADO", "RECHAZADO"]).exists()
    if not others_open:
        has_reject = Delivery.objects.filter(route=delivery.route, state="RECHAZADO").exists()
        delivery.route.truck.state = "RECHAZADO" if has_reject else "ENTREGADO"
        delivery.route.truck.save(update_fields=["state"])
    AuditEvent.objects.create(actor=request.user, action="ENTREGA_CERRADA", detail=f"Entrega {pk}: {action}")
    messages.success(request, "Entrega actualizada")
    if action == "ENTREGADO" and delivery.client_email:
        records = TemperatureReading.objects.filter(route=delivery.route).order_by("recorded_at")
        if records.exists():
            data = [{"id": str(r.id), "timestamp_utc": r.recorded_at.isoformat(),
                     "temperature_c": r.temperature_c} for r in records]
            buf = io.BytesIO()
            render_certificate(buf, data, delivery.route.code)
            msg = EmailMessage("Certificado demostrativo de cadena de frío", "Adjunto PDF sin firma digital legal. Consulte la trazabilidad.",
                               settings.DEFAULT_FROM_EMAIL, [delivery.client_email])
            msg.attach(f"certificado_demo_{delivery.route.code}.pdf", buf.getvalue(), "application/pdf")
            try: msg.send(fail_silently=False)
            except Exception:
                messages.warning(request, "Entrega guardada, pero el correo no pudo enviarse; revise la configuración SMTP")
    return redirect(reverse("driver_home", query={"ruta": delivery.route.code}))


@login_required
@require_GET
def private_evidence(request, pk):
    delivery = get_object_or_404(Delivery.objects.select_related("route"), pk=pk)
    if not can_view_route(request.user, delivery.route):
        raise PermissionDenied("No autorizado")
    if not delivery.evidence: return HttpResponseBadRequest("No existe evidencia")
    upload = delivery.evidence.open("rb")
    resp = FileResponse(upload, as_attachment=True, filename="evidencia_" + str(pk) + (".png" if upload.read(8).startswith(b"\x89PNG") else ".jpg"))
    upload.seek(0)
    return resp


@login_required
@require_GET
def certificate_pdf(request, pk):
    route = get_object_or_404(Route, pk=pk)
    if not can_view_route(request.user, route):
        raise PermissionDenied("Ruta no autorizada")
    readings = list(TemperatureReading.objects.filter(route=route).order_by("recorded_at"))
    if not readings:
        return HttpResponseBadRequest("Ruta sin lecturas para certificado demostrativo")
    data = [{"id": str(r.id), "timestamp_utc": r.recorded_at.isoformat(),
             "temperature_c": r.temperature_c} for r in readings]
    mem = io.BytesIO()
    render_certificate(mem, data, route.code)
    response = HttpResponse(mem.getvalue(), content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="certificado_demo_{route.code}.pdf"'
    return response


@login_required
@require_POST
def request_assistance(request, pk):
    if not allowed(request.user, "request_assistance"):
        raise PermissionDenied("Asistencia no autorizada")
    route = get_object_or_404(Route, pk=pk)
    if not can_view_route(request.user, route):
        raise PermissionDenied("Ruta no autorizada")
    AssistanceRequest.objects.create(route=route, requested_by=request.user, note="Auxilio solicitado desde panel gerencial (simulado)")
    messages.success(request, "Solicitud de auxilio registrada (simulación; no despacha un vehículo real)")
    return redirect("dashboard")


@require_GET
def health(request):
    return JsonResponse({"status": "ok", "system": "friotrack", "mode": "demo"})


def _api_json(request, scope, limit):
    if request.method != "POST": return None, HttpResponseNotAllowed(["POST"])
    user = authenticate_device(request)
    if user is None:
        return None, JsonResponse({"error": "Token inválido o expirado"}, status=401)
    if not consume_device_request(scope, user.pk, limit):
        response = JsonResponse({"error": "Límite de solicitudes excedido"}, status=429)
        response["Retry-After"] = str(60)
        return None, response
    try:
        length = int(request.META.get("CONTENT_LENGTH") or 0)
        if length < 0 or length > 16384:
            return None, JsonResponse({"error": "Cuerpo demasiado grande"}, status=413)
        body = request.body
        if len(body) > 16384:
            return None, JsonResponse({"error": "Cuerpo demasiado grande"}, status=413)
        data = json.loads(body.decode("utf-8"))
        if not isinstance(data, dict):
            return None, JsonResponse({"error": "Se requiere un objeto JSON"}, status=400)
    except RequestDataTooBig:
        return None, JsonResponse({"error": "Cuerpo demasiado grande"}, status=413)
    except (ValueError, UnicodeDecodeError):
        return None, JsonResponse({"error": "JSON malformado"}, status=400)
    return (user, data), None


@csrf_exempt  # Solo API Bearer, nunca auth por cookies; csrf funciona en formularios de sesión.
def ingest_api(request):
    ctx, error = _api_json(request, "readings", 120)
    if error is not None: return error
    try: answer = ingest_reading(*ctx)
    except PermissionDenied: return JsonResponse({"error": "Ruta no autorizada"}, status=403)
    except ValidationError as err: return JsonResponse({"error": "; ".join(err.messages)}, status=400)
    return JsonResponse(answer, status=201 if answer["created"] else 200)


@csrf_exempt
def alert_api(request):
    ctx, error = _api_json(request, "alerts", 30)
    if error is not None: return error
    try: answer = ingest_precalculated_alert(*ctx)
    except PermissionDenied: return JsonResponse({"error": "Ruta no autorizada"}, status=403)
    except ValidationError as err: return JsonResponse({"error": "; ".join(err.messages)}, status=400)
    return JsonResponse(answer)
