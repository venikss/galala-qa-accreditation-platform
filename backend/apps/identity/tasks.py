from datetime import timedelta
import uuid
from celery import shared_task
from django.core.mail import send_mail
from django.conf import settings
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from .models import EmailDelivery,NotificationPreference
from .notifications import notification_visible,generate_deadline_reminders,reminder_is_current

@shared_task(name='backend.apps.identity.tasks.deliver_email')
def deliver_email(id):
    now=timezone.now();token=uuid.uuid4()
    with transaction.atomic():
        item=EmailDelivery.objects.select_for_update(of=('self',)).select_related('recipient','notification').get(pk=id)
        if item.status in ('sent','skipped') or (item.status=='sending' and item.lease_expires_at and item.lease_expires_at>now) or (item.next_attempt_at and item.next_attempt_at>now) or item.attempts>=5:return
        allowed=item.recipient.is_active and item.destination.casefold()==item.recipient.email.casefold()
        if item.notification_id:
            pref,_=NotificationPreference.objects.get_or_create(user=item.recipient)
            allowed=allowed and pref.email_enabled and notification_visible(item.notification) and reminder_is_current(item.notification,pref)
        if not allowed:
            item.status='skipped';item.body='';item.save(update_fields=['status','body','updated_at']);return
        item.status='sending';item.lease_token=token;item.lease_expires_at=now+timedelta(minutes=2);item.attempts+=1;item.save()
    try:
        count=send_mail(item.subject,item.body,settings.DEFAULT_FROM_EMAIL,[item.destination],fail_silently=False)
        if count!=1:raise RuntimeError('mail_not_accepted')
    except Exception:
        EmailDelivery.objects.filter(pk=id,lease_token=token).update(status='failed',error_code='mail_delivery_failed',next_attempt_at=timezone.now()+timedelta(minutes=min(60,2**item.attempts)),lease_expires_at=None)
        return
    EmailDelivery.objects.filter(pk=id,lease_token=token).update(status='sent',sent_at=timezone.now(),body='',error_code='',next_attempt_at=None,lease_expires_at=None)

@shared_task(name='backend.apps.identity.tasks.recover_emails')
def recover_emails():
    now=timezone.now()
    EmailDelivery.objects.filter(status='sending',lease_expires_at__lt=now).update(status='queued',lease_token=None,lease_expires_at=None)
    ids=EmailDelivery.objects.filter(status__in=['queued','failed'],attempts__lt=5).filter(Q(next_attempt_at__isnull=True)|Q(next_attempt_at__lte=now)).values_list('pk',flat=True)[:100]
    for id in ids:
        try:deliver_email.apply_async(args=[str(id)],queue='celery',retry=False)
        except Exception:break

@shared_task(name='backend.apps.identity.tasks.deadline_reminders')
def deadline_reminders():return generate_deadline_reminders()
