from rest_framework import generics, serializers
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination
from rest_framework.views import APIView
from accounts.permissions import CanViewRoutes, allowed
from tracker.models import OrderLine
from tracker.orders import OrderForm, order_routes, orders_for


class OrderRoutes(generics.ListAPIView):
    permission_classes = [CanViewRoutes]

    class RouteOption(serializers.Serializer):
        id = serializers.IntegerField()
        code = serializers.CharField()
        truck_code = serializers.CharField(source="truck.code")

    serializer_class = RouteOption

    def get_queryset(self):
        if not allowed(self.request.user, "manage_fleet"):
            raise PermissionDenied()
        return order_routes(self.request.user).filter(is_active=True, truck__is_active=True)


class Orders(APIView):
    permission_classes = [CanViewRoutes]

    def get(self, request):
        paginator = PageNumberPagination()
        rows = paginator.paginate_queryset(orders_for(order_routes(request.user)), request, view=self)
        response = paginator.get_paginated_response([{
            "id": d.pk, "client": d.client, "address": d.address, "route": d.route.code,
            "truck": d.route.truck.code, "state": d.get_state_display(), "description": d.description,
            "products": [{"name": line.get_product_display(), "kg": line.kg} for line in d.lines.all()]
        } for d in rows])
        response.data["catalog"] = [{"code": p.value, "name": p.label} for p in OrderLine.Product]
        return response

    def post(self, request):
        if not allowed(request.user, "manage_fleet"):
            raise PermissionDenied()
        if not isinstance(request.data, dict):
            raise ValidationError("Envíe los campos del pedido.")
        form = OrderForm(request.data, routes=order_routes(request.user))
        delivery = form.create(request.user)
        if not delivery:
            raise ValidationError({field: list(messages) for field, messages in form.errors.items()})
        return Response({"id": delivery.pk}, status=201)
