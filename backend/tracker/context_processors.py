from django.conf import settings
from .security import is_manager

def user_flags(request):
    return {"panel_url": settings.PANEL_URL, "is_manager_user": is_manager(request.user)}
