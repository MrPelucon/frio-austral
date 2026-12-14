from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.urls import reverse
from rest_framework.test import APITestCase
from accounts.roles import seed_roles
from accounts.sessions import start_session
from tracker.models import AuditEvent, Delivery, Route, Truck


class PanelOrderTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        seed_roles()
        users = get_user_model().objects
        cls.admin = users.create_user("admin-pedidos")
        cls.driver = users.create_user("chofer-pedidos")
        cls.other = users.create_user("otro-chofer")
        cls.admin.groups.add(Group.objects.get(name="administrador"))
        cls.driver.groups.add(Group.objects.get(name="conductor"))
        truck = Truck.objects.create(code="FR-Q1", plate="Q-001")
        cls.route = Route.objects.create(code="Ruta Propia", truck=truck, driver=cls.driver)
        other_route = Route.objects.create(code="Ruta Ajena", truck=truck, driver=cls.other)
        Delivery.objects.create(route=other_route,client="Otro destinatario",address="Otra sede")

    def panel_login(self,user):
        self.client.credentials(HTTP_AUTHORIZATION="Bearer "+str(start_session(user).access_token))

    def test_admin_con_session_del_panel_consulta_y_crea(self):
        self.panel_login(self.admin)
        url = reverse("api_orders")
        first = self.client.get(url)
        self.assertEqual(first.status_code,200)
        self.assertEqual(len(first.json()["catalog"]),3)
        self.assertEqual(self.client.get(reverse("api_order_routes")).json()["count"],2)
        created = self.client.post(url,{"client":"Hotel Austral","address":"Puerto Montt","route":self.route.pk,
                                       "kg_SAL":12,"kg_CEN":4},format="json")
        self.assertEqual(created.status_code,201,created.content)
        row = self.client.get(url).json()["results"][0]
        self.assertEqual((row["client"],row["id"]),("Hotel Austral",created.json()["id"]))
        self.assertEqual({l["kg"] for l in row["products"]},{12,4})
        self.assertTrue(AuditEvent.objects.filter(actor=self.admin,action="PEDIDO_CREADO").exists())

    def test_chofer_solo_consulta_su_ruta(self):
        Delivery.objects.create(route=self.route,client="Mi pedido",address="Hotel",description="Pedido anterior")
        self.panel_login(self.driver)
        url = reverse("api_orders")
        rows=self.client.get(url).json()["results"]
        self.assertEqual([(r["client"],r["description"]) for r in rows],[("Mi pedido","Pedido anterior")])
        self.assertEqual(self.client.post(url,{},format="json").status_code,403)
        self.assertEqual(self.client.get(reverse("api_order_routes")).status_code,403)

    def test_pedido_invalido_no_crea_entregas(self):
        self.panel_login(self.admin)
        before=Delivery.objects.count()
        response=self.client.post(reverse("api_orders"),{"route":self.route.pk,"client":"Hotel","address":"Castro","kg_SAL":0},format="json")
        self.assertEqual(response.status_code,400)
        self.assertEqual(Delivery.objects.count(),before)

    def test_pedidos_requiere_autenticacion_y_permiso(self):
        self.assertEqual(self.client.get(reverse("api_orders")).status_code,401)
        self.panel_login(self.other)
        self.assertEqual(self.client.get(reverse("api_orders")).status_code,403)
