import uuid
from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models,transaction
from django.db.models.functions import Lower
from django.utils.crypto import salted_hmac
from backend.api.models import Record

class User(AbstractUser):
    id=models.UUIDField(primary_key=True,default=uuid.uuid4,editable=False)
    session_version=models.PositiveIntegerField(default=1,editable=False)
    class Meta(AbstractUser.Meta):
        constraints=[models.UniqueConstraint(Lower('email'),condition=~models.Q(email=''),name='account_unique_nonblank_email')]
    def _get_session_auth_hash(self,secret=None):
        return salted_hmac('galala.identity.session',self.password+':'+str(self.session_version),secret=secret,algorithm='sha256').hexdigest()
    def save(self,*args,**kwargs):
        fields=kwargs.get('update_fields')
        if not self._state.adding and (fields is None or 'is_active' in fields):
            with transaction.atomic():
                old=type(self).objects.select_for_update().filter(pk=self.pk).values('is_active','session_version').first()
                if old:
                    self.session_version=old['session_version']+int(old['is_active']!=self.is_active)
                    if fields is not None:kwargs['update_fields']=set(fields)|{'session_version'}
                return super().save(*args,**kwargs)
        return super().save(*args,**kwargs)

class NotificationPreference(models.Model):
    user=models.OneToOneField(settings.AUTH_USER_MODEL,on_delete=models.CASCADE,primary_key=True,related_name='notification_preferences')
    language=models.CharField(max_length=2,default='en',choices=[('en','English'),('ar','Arabic')])
    email_enabled=models.BooleanField(default=True)
    deadline_reminders=models.BooleanField(default=True)
    due_soon_days=models.PositiveSmallIntegerField(default=3)

class Notification(Record):
    recipient=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.CASCADE,related_name='notifications')
    study=models.ForeignKey('studies.Study',null=True,blank=True,on_delete=models.CASCADE)
    workspace=models.ForeignKey('records.RecordWorkspace',null=True,blank=True,on_delete=models.CASCADE)
    event_key=models.CharField(max_length=240)
    kind=models.CharField(max_length=40)
    message=models.CharField(max_length=300)
    params=models.JSONField(default=dict)
    action_url=models.CharField(max_length=300)
    read_at=models.DateTimeField(null=True,blank=True)
    class Meta:
        constraints=[models.UniqueConstraint(fields=['recipient','event_key'],name='notification_recipient_event')]
        indexes=[models.Index(fields=['recipient','read_at','created_at'],name='notification_inbox')]

class EmailDelivery(Record):
    """Private outbox; bodies may contain recovery links and are never an API field."""
    recipient=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    notification=models.OneToOneField(Notification,null=True,blank=True,on_delete=models.CASCADE,related_name='email_delivery')
    destination=models.EmailField()
    purpose=models.CharField(max_length=30,default='notification')
    subject=models.CharField(max_length=240)
    body=models.TextField()
    status=models.CharField(max_length=12,default='queued',choices=[(s,s) for s in ('queued','sending','sent','failed','skipped')])
    attempts=models.PositiveSmallIntegerField(default=0)
    next_attempt_at=models.DateTimeField(null=True,blank=True)
    lease_token=models.UUIDField(null=True,blank=True)
    lease_expires_at=models.DateTimeField(null=True,blank=True)
    sent_at=models.DateTimeField(null=True,blank=True)
    error_code=models.CharField(max_length=60,blank=True)
