"""Catálogo de sedes. La ciudad del camión representa su posición, no su sede."""
from django.db import models
from common.models import AuditedModel


class Branch(AuditedModel):
    code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=100)
    city = models.CharField(max_length=80)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["code"]
        verbose_name_plural = "branches"

    def __str__(self):
        return self.name
