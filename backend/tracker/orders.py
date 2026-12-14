"""Pedidos de despacho. La entrega conserva el estado y la evidencia de cierre."""
from django import forms
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Max
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods
from accounts.permissions import allowed, visible_routes
from .models import AuditEvent, Delivery, OrderLine, Route


class OrderForm(forms.Form):
    route = forms.ModelChoiceField(label="Ruta", queryset=Route.objects.none())
    client = forms.CharField(label="Cliente", max_length=130)
    address = forms.CharField(label="Dirección de entrega", max_length=220)

    def __init__(self, *args, routes, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["route"].queryset = routes.filter(is_active=True, truck__is_active=True)
        for product in OrderLine.Product:
            self.fields["kg_" + product.value] = forms.IntegerField(label=f"{product.label} (kg)",
                required=False, min_value=0, max_value=10000)

    def clean(self):
        data = super().clean()
        if not any(data.get("kg_" + p.value) for p in OrderLine.Product):
            raise forms.ValidationError("Indique los kilos de al menos un producto.")
        return data

    @transaction.atomic
    def create(self, actor):
        if not self.is_valid():
            return None
        data = self.cleaned_data
        route = self.fields["route"].queryset.select_for_update().filter(pk=data["route"].pk).first()
        if not route:
            self.add_error("route", "La ruta ya no está disponible.")
            return None
        last = route.deliveries.aggregate(last=Max("priority"))["last"] or 0
        delivery = Delivery.objects.create(route=route, client=data["client"], address=data["address"], priority=last+1)
        OrderLine.objects.bulk_create([
            OrderLine(delivery=delivery, product=p.value, kg=data["kg_"+p.value])
            for p in OrderLine.Product if data.get("kg_"+p.value)
        ])
        AuditEvent.objects.create(actor=actor, action="PEDIDO_CREADO", detail=f"Entrega {delivery.pk}")
        return delivery


def order_routes(user):
    return visible_routes(user, Route.objects.select_related("truck")).order_by("code")


def orders_for(routes):
    return Delivery.objects.filter(route__in=routes).select_related("route", "route__truck").prefetch_related("lines").order_by("-pk")


@login_required
@require_http_methods(["GET", "POST"])
def orders(request):
    if not any(allowed(request.user, perm) for perm in ("view_all_routes", "view_own_routes")):
        raise PermissionDenied
    routes = order_routes(request.user)
    can_create = allowed(request.user, "manage_fleet")
    form = OrderForm(request.POST if request.method == "POST" else None, routes=routes) if can_create else None
    if request.method == "POST":
        if not can_create:
            raise PermissionDenied
        if form.create(request.user):
            return redirect("orders")
    deliveries = orders_for(routes)
    page = Paginator(deliveries, 10).get_page(request.GET.get("page"))
    return render(request, "tracker/orders.html", {"form":form, "orders":page, "products":list(OrderLine.Product)})
