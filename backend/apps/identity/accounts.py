"""Password lifecycle services; no password or reset token is returned by an API."""
from django.conf import settings
from django.contrib.auth import get_user_model,update_session_auth_hash
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import PasswordResetTokenGenerator
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode,urlsafe_base64_decode
from rest_framework import serializers
from backend.apps.studies.services import audit

class AccountResetTokenGenerator(PasswordResetTokenGenerator):
    key_salt='galala.identity.password_reset'
    def _make_hash_value(self,user,timestamp):
        return super()._make_hash_value(user,timestamp)+str(user.session_version)
reset_tokens=AccountResetTokenGenerator()

def validate_new_password(password,user):
    try:validate_password(password,user=user)
    except DjangoValidationError as exc:raise serializers.ValidationError({'new_password':exc.messages}) from exc

@transaction.atomic
def change_password(request,current_password,new_password):
    user=get_user_model().objects.select_for_update().get(pk=request.user.pk)
    if not user.check_password(current_password):raise serializers.ValidationError({'current_password':'The current password is incorrect.'})
    validate_new_password(new_password,user)
    user.set_password(new_password);user.save(update_fields=['password'])
    update_session_auth_hash(request,user)
    audit(user,'auth.password_changed',user)

@transaction.atomic
def request_password_reset(email):
    # The endpoint response is identical for unknown, inactive and active accounts.
    user=get_user_model().objects.select_for_update().filter(email__iexact=email,is_active=True).first()
    if not user or not user.has_usable_password():return
    uid=urlsafe_base64_encode(force_bytes(user.pk));token=reset_tokens.make_token(user)
    url=settings.PASSWORD_RESET_BASE_URL.rstrip('/')+'/reset-password#uid='+uid+'&token='+token
    from .notifications import queue_email
    from .models import NotificationPreference
    language=NotificationPreference.objects.filter(user=user).values_list('language',flat=True).first()
    if language=='ar':
        subject='إعادة تعيين كلمة مرور منصة الجودة بجامعة الجلالة'
        body='تم طلب إعادة تعيين كلمة المرور لحسابك. تنتهي صلاحية هذا الرابط خلال ساعة.\n\n'+url+'\n\nإذا لم تطلب ذلك، فتجاهل هذه الرسالة. لم تتغير كلمة مرورك.'
    else:
        subject='Reset your Galala QA password'
        body='A password reset was requested for your account. This link expires in one hour.\n\n'+url+'\n\nIf you did not request this, ignore this message. Your password has not changed.'
    queue_email(user,subject,body,purpose='password_reset')
    audit(None,'auth.password_reset_requested',user)

@transaction.atomic
def confirm_password_reset(uid,token,password):
    try:
        id=urlsafe_base64_decode(uid).decode();user=get_user_model().objects.select_for_update().get(pk=id,is_active=True)
    except (ValueError,TypeError,UnicodeError,OverflowError,DjangoValidationError,get_user_model().DoesNotExist):
        raise serializers.ValidationError('This password reset link is invalid or expired.')
    if not reset_tokens.check_token(user,token):raise serializers.ValidationError('This password reset link is invalid or expired.')
    validate_new_password(password,user);user.set_password(password);user.save(update_fields=['password'])
    audit(user,'auth.password_reset_completed',user)
