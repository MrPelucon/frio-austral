from .security import is_manager

def user_flags(request):
    return {"is_manager_user": is_manager(request.user)}
