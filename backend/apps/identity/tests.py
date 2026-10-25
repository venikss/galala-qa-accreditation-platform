from datetime import timedelta,datetime
from unittest.mock import patch
from urllib.parse import urlparse,parse_qs
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import Client,override_settings
from django.utils import timezone
from rest_framework.test import APITestCase
from backend.apps.identity.models import Notification,NotificationPreference,EmailDelivery
from backend.apps.identity.notifications import generate_deadline_reminders,notify,notify_for_event
from backend.apps.identity.tasks import deliver_email
from backend.apps.identity.accounts import request_password_reset,reset_tokens
from backend.apps.records.test_collection import WorkflowFixture
from backend.apps.studies.services import audit
from backend.apps.studies.models import StudyAssignment
from backend.apps.improvement.models import ImprovementAction
from backend.apps.organizations.models import Membership
User=get_user_model()
OLD='OriginalSecret-Example-753'
NEW='ChangedSecret-Example-864'

@override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
class AccountLifecycleTests(APITestCase):
    def setUp(self):
        cache.clear();self.admin=User.objects.create_superuser(username='admin',email='admin@example.invalid',password=OLD)
        self.user=User.objects.create_user(username='author',email='author@example.invalid',password=OLD)
        self.staff=User.objects.create_user(username='staff',email='staff@example.invalid',password=OLD,is_staff=True)
    def admin_login(self):self.client.force_authenticate(self.admin)
    def reset_request(self,email):return self.client.post('/api/v1/auth/password/reset/',{'email':email},format='json')
    def reset_link(self):
        item=EmailDelivery.objects.get(purpose='password_reset');url=next(line for line in item.body.splitlines() if '/reset-password#' in line)
        value=parse_qs(urlparse(url).fragment);return {'uid':value['uid'][0],'token':value['token'][0]}
    def confirm(self,link,**extra):return self.client.post('/api/v1/auth/password/reset/confirm/',{**link,'new_password':NEW,'confirm_password':NEW,**extra},format='json')
    def test_edit_account_email_uniqueness_and_deactivation_guards(self):
        self.admin_login();result=self.client.patch(f'/api/v1/users/{self.user.pk}/',{'first_name':'Changed','email':'UNIQUE@example.invalid'},format='json')
        self.assertEqual(result.status_code,200,result.data);self.assertEqual(result.data['email'],'unique@example.invalid')
        duplicate=self.client.patch(f'/api/v1/users/{self.staff.pk}/',{'email':'UNIQUE@EXAMPLE.INVALID'},format='json');self.assertEqual(duplicate.status_code,400)
        self.assertEqual(self.client.patch(f'/api/v1/users/{self.admin.pk}/',{'is_active':False},format='json').status_code,400)
        self.assertEqual(self.client.patch(f'/api/v1/users/{self.admin.pk}/',{'password':NEW},format='json').status_code,400)
        self.client.force_authenticate(self.staff);self.assertEqual(self.client.patch(f'/api/v1/users/{self.admin.pk}/',{'first_name':'Escalation'},format='json').status_code,403)
        self.client.force_authenticate(self.user);self.assertEqual(self.client.patch(f'/api/v1/users/{self.staff.pk}/',{'is_active':False},format='json').status_code,403)
    def test_no_staff_privilege_escalation_and_nonstaff_user_directory_hides_email(self):
        self.admin_login();response=self.client.post('/api/v1/users/',{'username':'new','password':NEW,'is_staff':True,'is_superuser':True},format='json')
        self.assertEqual(response.status_code,201,response.data);new=User.objects.get(pk=response.data['id']);self.assertFalse(new.is_staff);self.assertFalse(new.is_superuser)
        self.client.force_authenticate(self.user);response=self.client.get('/api/v1/users/');self.assertEqual(response.status_code,200);self.assertNotIn('email',response.data[0])
    def test_only_superuser_can_grant_or_revoke_administrators_and_sessions_end(self):
        session=Client();session.force_login(self.user)
        path=f'/api/v1/users/{self.user.pk}/administrator/'
        self.client.force_authenticate(self.staff)
        self.assertEqual(self.client.post(path,{'is_staff':True},format='json').status_code,403)
        self.admin_login()
        self.assertEqual(self.client.post(path,{'is_staff':True},format='json').status_code,200)
        self.user.refresh_from_db();self.assertTrue(self.user.is_staff)
        self.assertEqual(session.get('/api/v1/auth/me/').status_code,403)
        self.assertEqual(self.client.post(path,{'is_staff':False},format='json').status_code,200)
        self.user.refresh_from_db();self.assertFalse(self.user.is_staff)
        self.assertEqual(self.client.post(f'/api/v1/users/{self.admin.pk}/administrator/',{'is_staff':False},format='json').status_code,400)
    def test_recovery_email_uses_account_language(self):
        NotificationPreference.objects.create(user=self.user,language='ar')
        self.reset_request(self.user.email)
        self.assertIn('إعادة تعيين',EmailDelivery.objects.get(recipient=self.user).subject)
    def test_profile_only_updates_own_names(self):
        self.client.force_authenticate(self.user)
        response=self.client.patch('/api/v1/auth/profile/',{'first_name':'Name','last_name':'Family'},format='json');self.assertEqual(response.status_code,200,response.data)
        self.assertEqual(response.data['first_name'],'Name')
        for field in ('email','is_staff','username'):
            self.assertEqual(self.client.patch('/api/v1/auth/profile/',{field:'forged'},format='json').status_code,400)
    def test_password_change_preserves_current_session_and_invalidates_other_sessions(self):
        one=Client();two=Client();one.force_login(self.user);two.force_login(self.user)
        bad=one.post('/api/v1/auth/password/change/',{'current_password':'wrong','new_password':NEW,'confirm_password':NEW},content_type='application/json');self.assertEqual(bad.status_code,400)
        result=one.post('/api/v1/auth/password/change/',{'current_password':OLD,'new_password':NEW,'confirm_password':NEW},content_type='application/json');self.assertEqual(result.status_code,204,result.content)
        self.assertEqual(one.get('/api/v1/auth/me/').status_code,200);self.assertEqual(two.get('/api/v1/auth/me/').status_code,403)
        self.user.refresh_from_db();self.assertTrue(self.user.check_password(NEW))
    def test_deactivate_reactivate_does_not_resurrect_sessions_or_recovery_links(self):
        client=Client();client.force_login(self.user);request_password_reset(self.user.email);link=self.reset_link()
        self.user.is_active=False;self.user.save(update_fields=['is_active']);self.user.is_active=True;self.user.save(update_fields=['is_active'])
        self.assertEqual(client.get('/api/v1/auth/me/').status_code,403);self.assertEqual(self.confirm(link).status_code,400)
    def test_reset_response_does_not_disclose_accounts_or_tokens(self):
        active=self.reset_request(self.user.email);unknown=self.reset_request('unknown@example.invalid')
        self.staff.is_active=False;self.staff.save(update_fields=['is_active']);inactive=self.reset_request(self.staff.email)
        self.assertEqual(active.status_code,202);self.assertEqual(active.data,unknown.data);self.assertEqual(active.data,inactive.data);self.assertEqual(EmailDelivery.objects.count(),1)
        self.assertNotIn('token',str(active.data));self.assertNotIn(self.user.email,str(active.data))
    def test_reset_requires_matching_strong_password_and_is_single_use(self):
        self.reset_request(self.user.email);link=self.reset_link()
        self.assertEqual(self.confirm(link,confirm_password='mismatch').status_code,400)
        self.assertEqual(self.confirm(link,new_password='tiny',confirm_password='tiny').status_code,400)
        self.assertEqual(self.confirm(link).status_code,204);self.assertEqual(self.confirm(link).status_code,400)
        self.user.refresh_from_db();self.assertTrue(self.user.check_password(NEW))
    def test_reset_invalid_expired_and_changed_email_links_fail(self):
        self.assertEqual(self.confirm({'uid':'garbage','token':'invalid'}).status_code,400)
        self.reset_request(self.user.email);link=self.reset_link()
        with patch.object(reset_tokens,'_now',return_value=datetime.now()+timedelta(hours=2)):self.assertEqual(self.confirm(link).status_code,400)
        self.user.email='changed@example.invalid';self.user.save(update_fields=['email']);self.assertEqual(self.confirm(link).status_code,400)
    def test_public_password_endpoints_require_csrf_and_are_throttled(self):
        client=Client(enforce_csrf_checks=True)
        self.assertEqual(client.post('/api/v1/auth/password/reset/',{'email':self.user.email},content_type='application/json').status_code,403)
        for _ in range(5):self.assertEqual(self.reset_request('unknown@example.invalid').status_code,202)
        self.assertEqual(self.reset_request('unknown@example.invalid').status_code,429)

@override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
class NotificationsTests(WorkflowFixture):
    def setUp(self):
        super().setUp();cache.clear()
    def test_record_submit_inbox_is_owned_and_revocation_hides_prior_notifications(self):
        row=self.client.post('/api/v1/datasets/',{'workspace':str(self.workspace.pk),'kind':'profile','code':'P','title':'Synthetic profile','period':'2026','payload':{'source':'Synthetic','mission':'Synthetic'}},format='json').json()
        result=self.client.post(f'/api/v1/datasets/{row["id"]}/submit-record/',{},HTTP_IF_MATCH=str(row['revision']),format='json');self.assertEqual(result.status_code,200,result.data)
        notice=Notification.objects.get(recipient=self.reviewer,kind='review_requested')
        self.assertEqual(self.client.post(f'/api/v1/notifications/{notice.pk}/read/',{},format='json').status_code,404)
        self.client.force_authenticate(self.reviewer);self.assertEqual(self.client.get('/api/v1/notifications/').json()['unread_count'],1)
        self.assertEqual(self.client.post(f'/api/v1/notifications/{notice.pk}/read/',{},format='json').status_code,200)
        self.assertEqual(self.client.get('/api/v1/notifications/').json()['unread_count'],0)
        Membership.objects.filter(user=self.reviewer).delete();self.assertEqual(self.client.get('/api/v1/notifications/').json()['results'],[])
        self.assertEqual(self.client.post(f'/api/v1/notifications/{notice.pk}/read/',{},format='json').status_code,404)
    def test_repeated_event_is_idempotent_and_inbox_content_is_read_only(self):
        assignment=StudyAssignment.objects.create(study=self.study,user=self.author,role='owner')
        audit(self.reviewer,'created',assignment,self.study)
        from backend.apps.audit.models import AuditEvent
        event=AuditEvent.objects.filter(object_id=str(assignment.pk)).latest('created_at');notify_for_event(event,assignment,self.reviewer)
        self.assertEqual(Notification.objects.filter(recipient=self.author).count(),1)
        row=Notification.objects.get(recipient=self.author);self.assertEqual(self.client.patch(f'/api/v1/notifications/{row.pk}/',{'message':'forged'},format='json').status_code,405)
        self.assertEqual(self.client.post('/api/v1/notifications/',{},format='json').status_code,405)
    def test_due_soon_and_overdue_reminders_are_deduplicated_and_stop_for_completed_work(self):
        today=timezone.localdate();StudyAssignment.objects.create(study=self.study,user=self.author,role='owner',deadline=today+timedelta(days=2))
        action=ImprovementAction.objects.create(workspace=self.workspace,title='Synthetic overdue',owner=self.author,created_by=self.author,deadline=today-timedelta(days=1))
        self.assertEqual(generate_deadline_reminders(today),2);self.assertEqual(generate_deadline_reminders(today),0)
        action.status='completed';action.save();self.assertEqual(generate_deadline_reminders(today+timedelta(days=1)),0)
        self.study.status='approved';self.study.save();self.assertEqual(generate_deadline_reminders(today+timedelta(days=4)),0)
    def test_preferences_are_private_bounded_and_disable_new_reminders(self):
        result=self.client.patch('/api/v1/notification-preferences/',{'deadline_reminders':False,'due_soon_days':2},format='json');self.assertEqual(result.status_code,200,result.data)
        self.assertEqual(self.client.patch('/api/v1/notification-preferences/',{'due_soon_days':0},format='json').status_code,400)
        StudyAssignment.objects.create(study=self.study,user=self.author,role='owner',deadline=timezone.localdate())
        self.assertEqual(generate_deadline_reminders(),0);self.assertFalse(NotificationPreference.objects.filter(user=self.reviewer).exists())
    def test_delivery_rechecks_access_and_preference_and_never_exposes_body(self):
        self.author.email='author@example.invalid';self.author.save(update_fields=['email'])
        item=notify(self.author,event_key='email-test',kind='assignment',message='Academic work was assigned or updated: {{title}}.',params={'title':'Synthetic'},scope=self.workspace)
        delivery=EmailDelivery.objects.get(notification=item);Membership.objects.filter(user=self.author).delete();deliver_email(str(delivery.pk));delivery.refresh_from_db();self.assertEqual(delivery.status,'skipped');self.assertEqual(delivery.body,'')
        self.assertNotIn('body',self.client.get('/api/v1/notifications/').content.decode())
    def test_email_outbox_retry_is_bounded_and_sent_messages_are_not_resent(self):
        self.author.email='author@example.invalid';self.author.save(update_fields=['email'])
        row=EmailDelivery.objects.create(recipient=self.author,destination=self.author.email,subject='Synthetic',body='Synthetic test only',purpose='password_reset')
        with patch('backend.apps.identity.tasks.send_mail',side_effect=OSError('synthetic failure')):deliver_email(str(row.pk))
        row.refresh_from_db();self.assertEqual(row.status,'failed');self.assertEqual(row.error_code,'mail_delivery_failed');self.assertEqual(row.attempts,1)
        EmailDelivery.objects.filter(pk=row.pk).update(next_attempt_at=timezone.now()-timedelta(seconds=1))
        with patch('backend.apps.identity.tasks.send_mail',return_value=1) as mail:
            deliver_email(str(row.pk));deliver_email(str(row.pk));self.assertEqual(mail.call_count,1)
        row.refresh_from_db();self.assertEqual(row.status,'sent');self.assertEqual(row.body,'')

    def test_queued_reminder_stops_when_completed_or_preferences_disabled(self):
        self.author.email='author@example.invalid';self.author.save(update_fields=['email'])
        action=ImprovementAction.objects.create(workspace=self.workspace,title='Synthetic deadline',owner=self.author,created_by=self.author,deadline=timezone.localdate())
        self.assertEqual(generate_deadline_reminders(),1)
        row=EmailDelivery.objects.get(recipient=self.author)
        action.status='completed';action.save()
        with patch('backend.apps.identity.tasks.send_mail') as mail:
            deliver_email(str(row.pk));mail.assert_not_called()
        row.refresh_from_db();self.assertEqual(row.status,'skipped')
        item=notify(self.author,event_key='disabled-email',kind='assignment',message='Academic work was assigned or updated: {{title}}.',params={'title':'Synthetic'},scope=self.workspace)
        NotificationPreference.objects.filter(user=self.author).update(email_enabled=False)
        row=EmailDelivery.objects.get(notification=item)
        with patch('backend.apps.identity.tasks.send_mail') as mail:
            deliver_email(str(row.pk));mail.assert_not_called()
        row.refresh_from_db();self.assertEqual(row.status,'skipped')
