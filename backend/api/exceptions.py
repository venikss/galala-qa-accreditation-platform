from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError
from django.db.models.deletion import ProtectedError
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler


def exception_handler(exc, context):
    if isinstance(exc, ProtectedError):
        return Response({'detail':'This record is referenced by retained study history.'},status=409)
    if isinstance(exc, IntegrityError):
        return Response({'detail':'The record conflicts with an existing record. Reload and check its scope and identifier.'},status=409)
    if isinstance(exc, DjangoValidationError):
        exc = ValidationError(getattr(exc, 'message_dict', None) or exc.messages)
    return drf_exception_handler(exc, context)
