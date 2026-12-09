"""Primitivas de persistencia compartidas; sin tablas propias."""
from django.core.exceptions import ValidationError
from django.db import models


class AuditedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        if kwargs.get("update_fields") is not None:
            kwargs["update_fields"] = set(kwargs["update_fields"]) | {"updated_at"}
        return super().save(*args, **kwargs)


class ProtectedHistoryQuerySet(models.QuerySet):
    """Impide mutaciones masivas que omiten las reglas del modelo."""

    def update(self, **kwargs):
        raise ValidationError("Utilice el servicio de negocio, no una actualización masiva.")

    def delete(self):
        raise ValidationError("El historial no puede eliminarse.")

    def bulk_update(self, objs, fields, batch_size=None):
        raise ValidationError("Las actualizaciones masivas del historial están prohibidas.")

    def bulk_create(self, objs, **kwargs):
        raise ValidationError("Registre cada objeto histórico mediante su servicio.")


class AppendOnlyModel(models.Model):
    objects = ProtectedHistoryQuerySet.as_manager()

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise ValidationError("El registro histórico es inmutable.")
        self.full_clean(validate_unique=False, validate_constraints=False)
        # INSERT estricto: un UUID repetido nunca puede sobrescribir una fila.
        kwargs["force_insert"] = True
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("El registro histórico no puede eliminarse.")
