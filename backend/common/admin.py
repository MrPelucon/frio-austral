from django.contrib import admin


class HistoryAdmin(admin.ModelAdmin):
    """Consulta de registros históricos, sin escritura a través de Django Admin."""
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
