from datetime import timedelta
import re
from unittest.mock import patch
from urllib.parse import urlsplit

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core import mail
from django.core.cache import cache
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APITestCase

from accounts.mfa import totp_code
from accounts.roles import seed_roles
from accounts.sessions import start_session
from accounts.models import AccessSession, MFADevice
from monitoring.models import Sensor
from monitoring.services import assign_sensor, register_reading
from tracker.models import Truck, Route, Delivery, OrderLine


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend", MFA_REQUIRED_ROLES=[])
class RevisionDocenteTests(APITestCase):
    password = "ClaveDePrueba!Q82"
    @classmethod
    def setUpTestData(cls):
        seed_roles()
        users = get_user_model().objects
        cls.driver = users.create_user("chofer.qa", first_name="Ana", last_name="Soto", email="ana@example.invalid", password=cls.password)
        cls.admin = users.create_user("admin.qa", password=cls.password)
        cls.other = users.create_user("otro.qa")
        for user, group in [(cls.driver,"conductor"),(cls.admin,"administrador"),(cls.other,"conductor")]:
            user.groups.add(Group.objects.get(name=group))
        cls.truck = Truck.objects.create(code="CAM-Q1", plate="QA-011", state="RUTA")
        cls.route = Route.objects.create(code="Ruta-A", truck=cls.truck, driver=cls.driver)
        cls.sensor = Sensor.objects.create(code="TMP-Q1")
        assignment = assign_sensor(sensor_id=cls.sensor.pk, truck_id=cls.truck.pk, started_at=timezone.now()-timedelta(minutes=10))
        register_reading(assignment_id=assignment.pk,route_id=cls.route.pk,recorded_at=timezone.now(),temperature_c=-19)
        delivery = Delivery.objects.create(route=cls.route,client="Destino QA",address="Puerto Montt")
        OrderLine.objects.create(delivery=delivery,product="SAL",kg=50)

    def setUp(self):
        cache.clear()

    def test_sensor_editado_conserva_lecturas(self):
        self.client.force_authenticate(self.admin)
        detail = reverse("sensor-detail",args=[self.sensor.pk])
        self.assertEqual(self.client.patch(detail,{"code":"TMP-NUEVO","description":"Cámara posterior"},format="json").status_code,200)
        data=self.client.get(reverse("reading-list"),{"sensor":self.sensor.pk}).json()
        self.assertEqual(data["count"],1)
        self.assertEqual((data["results"][0]["sensor_code"],data["results"][0]["temperature_c"]),("TMP-NUEVO",-19))
        self.client.force_authenticate(self.driver)
        self.assertEqual(self.client.patch(detail,{"description":"Prueba"},format="json").status_code,403)

    def test_ficha_y_carga_respetan_la_ruta(self):
        self.client.force_authenticate(self.driver)
        cargo=reverse("truck-cargo",args=[self.truck.pk])
        row=self.client.get(cargo).json()["results"][0]
        self.assertEqual(row["lines"],[{"product":"Salmón congelado","kg":50}])
        self.assertEqual(row["client"],"Destino QA")
        detail=self.client.get(reverse("truck-thermal",args=[self.truck.pk])).json()
        self.assertEqual(detail["route_detail"]["driver_name"],"Ana Soto")
        self.assertEqual(detail["sensors"][0]["sensor_id"],self.sensor.pk)
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.get(cargo).status_code,404)

    def test_choferes_contacto_y_alcance(self):
        self.client.force_authenticate(self.admin)
        url=reverse("auth:auth_user_detail",args=[self.driver.pk])
        self.assertEqual(self.client.patch(url,{"last_name":"Parra","email":"ana.p@example.invalid"},format="json").status_code,200)
        self.client.force_authenticate(self.driver)
        records=self.client.get(reverse("drivers")).json()
        self.assertEqual(records["count"],1)
        person=records["results"][0]
        self.assertEqual((person["name"],person["email"],person["assignments"][0]["truck"]),("Ana Parra","ana.p@example.invalid","CAM-Q1"))

    def test_demo_de_otro_dia_conserva_despachos_y_crea_solo_uno_vigente(self):
        from tracker.demo_manifest import ensure_driver_demo_today
        driver=get_user_model().objects.create_user("hernan")
        truck=Truck.objects.create(code="CAM-12",plate="FA-0012")
        yesterday=timezone.localdate()-timedelta(days=1)
        previous=Route.objects.create(code="RUTA-12",truck=truck,driver=driver,date=yesterday)
        ensure_driver_demo_today()
        ensure_driver_demo_today()
        self.assertEqual(truck.routes.count(),2)
        previous.refresh_from_db()
        self.assertEqual(previous.date,yesterday)
        route=truck.routes.get(date=timezone.localdate())
        self.assertEqual(dict(route.deliveries.get().lines.values_list("product","kg")),{"CEN":80,"SAL":120})

    def test_estados_y_paginacion(self):
        for n in range(12):
            Truck.objects.create(code=f"P-{n:02}",plate=f"PP-{n:02}",state="BODEGA")
        self.client.force_authenticate(self.admin)
        url=reverse("truck-list")
        first=self.client.get(url,{"status":"BODEGA"}).json()
        second=self.client.get(url,{"status":"BODEGA","page":2}).json()
        self.assertEqual((first["count"],len(first["results"]),len(second["results"])),(12,10,2))
        self.assertFalse({r["id"] for r in first["results"]} & {r["id"] for r in second["results"]})
        self.assertTrue(all(r["state"]=="BODEGA" for r in second["results"]))
        en_ruta=self.client.get(url,{"status":"RUTA"}).json()["results"][0]
        self.assertEqual(en_ruta["assigned_driver_name"],"Ana Soto")

    def test_mfa_alta_confirmacion_y_nuevo_login(self):
        self.client.force_authenticate(self.driver)
        url=reverse("auth:auth_mfa")
        self.assertFalse(self.client.get(url).json()["enabled"])
        self.assertEqual(self.client.post(url,{"step":"start","password":"incorrecta"},format="json").status_code,400)
        secret=self.client.post(url,{"step":"start","password":self.password},format="json").json()["secret"]
        start_session(self.driver)
        moment=1746000000
        with patch("accounts.mfa.time.time",return_value=moment):
            result=self.client.post(url,{"step":"confirm","password":self.password,"code":totp_code(secret,at=moment)},format="json")
            self.assertTrue(result.json()["enabled"])
        self.assertFalse(AccessSession.objects.filter(user=self.driver,revoked_at__isnull=True).exists())
        self.client.force_authenticate(None)
        creds={"username":self.driver.username,"password":self.password}
        login=reverse("auth:auth_login")
        with patch("accounts.mfa.time.time",return_value=moment+30):
            self.assertTrue(self.client.post(login,creds,format="json").json()["mfa_required"])
            self.assertEqual(self.client.post(login,{**creds,"totp_code":totp_code(secret,at=moment+30)},format="json").status_code,200)

    def test_recuperacion_correo_enlace_unico_y_revocacion(self):
        token=start_session(self.driver)
        mailbox=reverse("recovery_request")
        sent=self.client.post(mailbox,{"email":"nadie@example.invalid"})
        self.assertEqual(len(mail.outbox),0)
        self.assertEqual(self.client.post(mailbox,{"email":self.driver.email}).url,sent.url)
        self.assertEqual(len(mail.outbox),1)
        link=urlsplit(re.search(r"https?://\S+",mail.outbox[0].body).group()).path
        form=self.client.get(link).url
        new_password="OtraClaveDePrueba!Q80"
        self.assertRedirects(self.client.post(form,{"new_password1":new_password,"new_password2":new_password}),reverse("recovery_complete"))
        self.driver.refresh_from_db()
        self.assertTrue(self.driver.check_password(new_password))
        self.assertFalse(AccessSession.objects.filter(pk=token["sid"],revoked_at__isnull=True).exists())
        self.assertContains(self.client.get(link),"Enlace vencido o utilizado")
