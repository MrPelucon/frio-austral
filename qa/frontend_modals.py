"""Pruebas de navegador del frontend con API simulada; no usa ninguna BD."""
import base64
import json
import time
from urllib.parse import urlparse
from urllib.request import urlopen

from playwright.sync_api import sync_playwright, expect

BASE = "http://127.0.0.1:5173"
PERMISSIONS = ["view_fleet", "view_all_routes", "manage_fleet", "manage_monitoring",
               "register_readings", "manage_incidents", "add_incident_action", "manage_access"]
USER = {"id": 1, "username": "prueba", "first_name": "Prueba",
        "roles": ["gerente"], "permissions": ["accounts." + p for p in PERMISSIONS]}
TOKEN = "x." + base64.urlsafe_b64encode(b'{"sid":"modal-test"}').decode().rstrip("=") + ".x"
TRUCK = {"id": 1, "code": "CAM-01", "plate": "FA-0001", "city": "Castro",
         "state": "BODEGA", "is_active": True, "branch": 1, "branch_name": "Sur"}
SENSOR = {"id": 1, "code": "S-01", "status": "ACTIVO", "device_status": "ACTIVO",
          "available_for_assignment": True, "description": ""}
ROLE = {"id": 1, "name": "gerente", "permissions": ["view_fleet"], "editable": True}


def paged(rows):
    return {"results": rows, "count": len(rows), "next": None, "previous": None}


def wait_server():
    for _ in range(60):
        try:
            with urlopen(BASE, timeout=1) as response:
                if response.status == 200:
                    return
        except OSError:
            time.sleep(1)
    raise RuntimeError("Vite no responde.")


def run(browser):
    page = browser.new_page(viewport={"width": 1280, "height": 630})
    writes = []
    reject = False

    def mock(route):
        nonlocal reject
        req = route.request
        path = urlparse(req.url).path
        status = 200
        if path == "/api/auth/csrf/":
            data = {"csrfToken": "test"}
        elif path == "/api/auth/refresh/":
            data = {"access": TOKEN, "csrfToken": "test"}
        elif path == "/api/auth/me/":
            data = USER
        elif req.method in {"POST", "PATCH", "DELETE"}:
            writes.append((req.method, path))
            status = 400 if reject else 201
            data = {"detail": "Validación de prueba"} if reject else {"id": 2}
        else:
            responses = {
                "/api/v1/notifications/": {"items": [], "checked_at": "2026-12-14T00:00:00Z"},
                "/api/v1/trucks/": paged([TRUCK]),
                "/api/v1/branches/": paged([{"id": 1, "code": "SUR", "name": "Sur", "city": "Castro", "is_active": True}]),
                "/api/v1/sensors/": paged([SENSOR]),
                "/api/v1/drivers/": paged([{"id": 1, "name": "Conductor", "username": "chofer", "assignments": [], "is_active": True}]),
                "/api/v1/routes/": paged([{"id": 1, "code": "R-01", "truck": 1, "truck_code": "CAM-01", "is_active": True}]),
                "/api/v1/assignments/": paged([{"id": 1, "sensor": 1, "truck": 1, "sensor_code": "S-01", "truck_code": "CAM-01", "ended_at": None}]),
                "/api/v1/orders/": dict(paged([]), catalog=[{"code": "P1", "name": "Producto"}]),
                "/api/v1/orders/routes/": [{"id": 1, "code": "R-01", "truck_code": "CAM-01"}],
                "/api/v1/incidents/": paged([{"id": 1, "route_code": "R-01", "status": "PENDIENTE", "severity": "CRITICA"}]),
                "/api/v1/incidents/1/": {"id": 1, "route_code": "R-01", "status": "PENDIENTE", "severity": "CRITICA"},
                "/api/auth/roles/": paged([ROLE]),
                "/api/auth/permissions/": [{"codename": "view_fleet", "name": "Ver flota", "delegable": True}],
                "/api/auth/users/": paged([dict(USER, editable=True, is_active=True)]),
                "/api/auth/users/1/": dict(USER, editable=True, is_active=True, role_ids=[1]),
            }
            data = responses.get(path, paged([]))
        route.fulfill(status=status, json=data)

    page.route("**/api/**", mock)
    page.goto(BASE + "/#trucks")
    expect(page.get_by_role("heading", name="Camiones", exact=True)).to_be_visible()

    def navigate(section):
        page.evaluate("(value) => location.hash = value", section)

    def open_modal(button, title, link=False):
        trigger = page.get_by_role("link" if link else "button", name=button, exact=True)
        trigger.click()
        modal = page.get_by_role("dialog", name=title)
        expect(modal).to_be_visible()
        expect(modal.get_by_role("button", name="Volver")).to_be_focused()
        box = modal.bounding_box()
        view = page.viewport_size
        assert abs(box["x"] + box["width"] / 2 - view["width"] / 2) < 3, box
        assert abs(box["y"] + box["height"] / 2 - view["height"] / 2) < 3, box
        assert box["height"] <= view["height"], box
        return modal, trigger

    for section, title in [("trucks", "Camiones"), ("sensors", "Sensores"), ("branches", "Sedes"),
                           ("routes", "Rutas"), ("assignments", "Asignaciones")]:
        navigate(section)
        expect(page.get_by_role("heading", name=title, exact=True)).to_be_visible()
        modal, trigger = open_modal("+ Nuevo registro", "Nuevo registro · " + title)
        expect(page.locator("main").locator("table")).to_be_attached()
        before = len(writes)
        modal.get_by_role("button", name="Volver").click()
        expect(modal).to_have_count(0)
        expect(trigger).to_be_focused()
        assert len(writes) == before

    navigate("trucks")
    expect(page.get_by_role("heading", name="Camiones", exact=True)).to_be_visible()
    modal, _ = open_modal("+ Nuevo registro", "Nuevo registro · Camiones")
    modal.get_by_label("Código", exact=True).fill("CAM-02")
    modal.get_by_label("Patente").fill("FA-0002")
    modal.get_by_label("Ciudad actual").fill("Castro")
    modal.get_by_label("Sede").select_option("1")
    reject = True
    modal.get_by_role("button", name="Guardar cambios").click()
    expect(modal.get_by_role("alert")).to_contain_text("Validación de prueba")
    expect(modal.get_by_label("Código", exact=True)).to_have_value("CAM-02")
    reject = False
    modal.get_by_role("button", name="Guardar cambios").click()
    expect(modal).to_have_count(0)
    expect(page.locator("main .notice.success")).to_contain_text("Cambios guardados correctamente")

    modal, _ = open_modal("Gestionar sensores", "Gestionar sensores · CAM-01")
    page.keyboard.press("Escape")
    expect(modal).to_have_count(0)

    navigate("pedidos")
    modal, _ = open_modal("Registrar pedido", "Registrar pedido")
    modal.get_by_role("button", name="Volver").click()
    expect(modal).to_have_count(0)

    navigate("readings")
    modal, _ = open_modal("Registrar mediciones", "Registrar mediciones simuladas")
    modal.get_by_role("button", name="Volver").click()
    expect(modal).to_have_count(0)

    navigate("incidents")
    modal, _ = open_modal("Gestionar", "Incidencia #1")
    expect(modal.get_by_role("button", name="Registrar acción")).to_be_visible()
    modal.get_by_role("button", name="Volver").click()
    expect(modal).to_have_count(0)

    for section, button, title in [("users", "+ Nuevo usuario", "Crear usuario"),
                                  ("roles", "+ Nuevo rol", "Crear rol")]:
        navigate(section)
        modal, _ = open_modal(button, title, link=True)
        modal.get_by_role("button", name="Volver").click()
        expect(modal).to_have_count(0)
        expect(page).to_have_url(BASE + "/#" + section)

    page.set_viewport_size({"width": 390, "height": 500})
    navigate("trucks")
    modal, _ = open_modal("+ Nuevo registro", "Nuevo registro · Camiones")
    body = modal.locator(".form-modal-body")
    assert body.evaluate("(el) => el.scrollHeight > el.clientHeight")
    modal.get_by_role("button", name="Volver").click()
    expect(modal).to_have_count(0)
    page.close()


if __name__ == "__main__":
    wait_server()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            run(browser)
        finally:
            browser.close()
    print("OK: modales de registro, cierre, error, guardado y ventana pequeña.")
