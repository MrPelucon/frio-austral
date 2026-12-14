"""Administración delegada sin permitir elevación a superusuario ni permisos administrativos."""
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.pagination import PageNumberPagination
from .permissions import CanManageAccess
from .roles import OPERATIONAL_PERMISSIONS, permission_catalog
from .serializers import user_profile
from tracker.models import AuditEvent

User = get_user_model()


def safe_group(group):
    # Solo grupos con permisos de negocio operacionales. Los privilegios de
    # administración se aprovisionan fuera de esta API.
    codes = set(group.permissions.values_list("content_type__app_label", "content_type__model", "codename"))
    return all(app == "accounts" and model == "accesssession" and code in OPERATIONAL_PERMISSIONS
               for app, model, code in codes)


def safe_user(user):
    return (not user.is_staff and not user.is_superuser
            and not user.user_permissions.exists()
            and all(safe_group(g) for g in user.groups.all()))


def role_data(group):
    return {"id": group.pk, "name": group.name,
            "permissions": sorted(group.permissions.values_list("codename", flat=True)),
            "editable": safe_group(group)}


class RoleSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=150, required=False)
    permissions = serializers.ListField(child=serializers.ChoiceField(choices=sorted(OPERATIONAL_PERMISSIONS)),
                                        required=False, max_length=len(OPERATIONAL_PERMISSIONS))


class UserCreateSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    email = serializers.EmailField(required=False, allow_blank=True)
    first_name = serializers.CharField(max_length=150, required=False, allow_blank=True)
    last_name = serializers.CharField(max_length=150, required=False, allow_blank=True)
    password = serializers.CharField(write_only=True, trim_whitespace=False, max_length=256)
    role_ids = serializers.ListField(child=serializers.IntegerField(min_value=1), max_length=20)


class UserPatchSerializer(serializers.Serializer):
    first_name = serializers.CharField(max_length=150, required=False, allow_blank=True)
    last_name = serializers.CharField(max_length=150, required=False, allow_blank=True)
    email = serializers.EmailField(required=False, allow_blank=True)
    is_active = serializers.BooleanField(required=False)
    role_ids = serializers.ListField(child=serializers.IntegerField(min_value=1), max_length=20, required=False)


def selected_groups(ids):
    groups = list(Group.objects.select_for_update().filter(pk__in=ids).order_by("pk"))
    if len(groups) != len(set(ids)) or not all(safe_group(g) for g in groups):
        raise ValidationError({"role_ids": "Rol inexistente o protegido."})
    return groups


class ManagedView(APIView):
    permission_classes = [CanManageAccess]

    def page(self, request, queryset, transform):
        paginator = PageNumberPagination()
        page = paginator.paginate_queryset(queryset, request, view=self)
        return paginator.get_paginated_response([transform(obj) for obj in page])


class PermissionCatalogView(ManagedView):
    def get(self, request):
        return Response([
            {"codename": p.codename, "name": p.name, "delegable": p.codename in OPERATIONAL_PERMISSIONS}
            for p in permission_catalog().order_by("codename")
        ])


class RoleListView(ManagedView):
    def get(self, request):
        return self.page(request, Group.objects.order_by("pk"), role_data)

    @transaction.atomic
    def post(self, request):
        serializer = RoleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        if not data.get("name"):
            raise ValidationError({"name": "Indique el nombre del rol."})
        try:
            group = Group.objects.create(name=data["name"])
        except IntegrityError as exc:
            raise ValidationError({"name": "El rol ya existe."}) from exc
        group.permissions.set(permission_catalog().filter(codename__in=data.get("permissions", [])))
        AuditEvent.objects.create(actor=request.user, action="ROL_CREADO", detail=f"Rol {group.pk}")
        return Response(role_data(group), status=201)


class RoleDetailView(ManagedView):
    def get(self, request, pk):
        return Response(role_data(get_object_or_404(Group, pk=pk)))

    @transaction.atomic
    def patch(self, request, pk):
        group = get_object_or_404(Group.objects.select_for_update(), pk=pk)
        if not safe_group(group):
            raise PermissionDenied("Rol protegido.")
        serializer = RoleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        if "name" in data:
            group.name = data["name"]
            try:
                group.save(update_fields=["name"])
            except IntegrityError as exc:
                raise ValidationError({"name": "El rol ya existe."}) from exc
        if "permissions" in data:
            group.permissions.set(permission_catalog().filter(codename__in=data["permissions"]))
        AuditEvent.objects.create(actor=request.user, action="ROL_MODIFICADO", detail=f"Rol {group.pk}")
        return Response(role_data(group))


def managed_profile(user):
    result = user_profile(user)
    result.update({"is_active": user.is_active, "role_ids": list(user.groups.values_list("pk", flat=True)),
                   "editable": safe_user(user)})
    return result


class UserListView(ManagedView):
    def get(self, request):
        return self.page(request, User.objects.order_by("pk"), managed_profile)

    @transaction.atomic
    def post(self, request):
        serializer = UserCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        groups = selected_groups(data.pop("role_ids"))
        password = data.pop("password")
        user = User(**data)
        try:
            user.full_clean(exclude=["password"], validate_unique=False)
            validate_password(password, user)
        except DjangoValidationError as exc:
            raise ValidationError(exc.messages) from exc
        user.set_password(password)
        try:
            user.save(force_insert=True)
        except IntegrityError as exc:
            raise ValidationError({"username": "El usuario ya existe."}) from exc
        user.groups.set(groups)
        AuditEvent.objects.create(actor=request.user, action="USUARIO_CREADO", detail=f"Usuario {user.pk}")
        return Response(managed_profile(user), status=201)


class UserDetailView(ManagedView):
    def get(self, request, pk):
        return Response(managed_profile(get_object_or_404(User, pk=pk)))

    @transaction.atomic
    def patch(self, request, pk):
        user = get_object_or_404(User.objects.select_for_update(), pk=pk)
        if not safe_user(user):
            raise PermissionDenied("Usuario protegido.")
        serializer = UserPatchSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        if "role_ids" in data:
            user.groups.set(selected_groups(data["role_ids"]))
        fields = [key for key in ("first_name", "last_name", "email") if key in data]
        for key in fields:
            setattr(user, key, data[key])
        if fields:
            user.save(update_fields=fields)
        if "is_active" in data:
            user.is_active = data["is_active"]
            user.save(update_fields=["is_active"])
            if not user.is_active:
                from django.utils import timezone
                from .models import AccessSession
                AccessSession.objects.filter(user=user, revoked_at__isnull=True).update(revoked_at=timezone.now())
        AuditEvent.objects.create(actor=request.user, action="USUARIO_MODIFICADO", detail=f"Usuario {user.pk}")
        return Response(managed_profile(user))
