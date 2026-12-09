from django.core.exceptions import ValidationError as ModelValidationError, ObjectDoesNotExist, PermissionDenied as DjangoPermissionDenied
from django.db import IntegrityError
from rest_framework.exceptions import ValidationError, NotFound, APIException, PermissionDenied


class Conflict(APIException):
    status_code = 409
    default_detail = "La operación entra en conflicto con los datos existentes."
    default_code = "conflict"


def domain_call(function, **kwargs):
    try:
        return function(**kwargs)
    except ModelValidationError as exc:
        raise ValidationError(getattr(exc, "message_dict", None) or exc.messages) from exc
    except DjangoPermissionDenied as exc:
        raise PermissionDenied(str(exc)) from exc
    except ObjectDoesNotExist as exc:
        raise NotFound("Recurso no encontrado.") from exc
    except IntegrityError as exc:
        raise Conflict() from exc
