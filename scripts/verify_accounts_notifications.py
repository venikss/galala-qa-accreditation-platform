"""Synthetic account/inbox/mail checks, restricted to verify_stack's disposable runtime."""
from pathlib import Path
import json,os,secrets,subprocess,time
from urllib.parse import urlparse,parse_qs
import httpx
from dotenv import dotenv_values
ROOT=Path(__file__).resolve().parents[1];BASE='http://127.0.0.1:18080';container=os.environ.get('GALALA_VERIFY_CONTAINER','')
if not container.startswith('galala-check-') or not container.endswith('-api'):raise SystemExit('Run through scripts/verify_stack.py against its disposable runtime.')
values=dotenv_values(ROOT/'.env');checks=[];tag=secrets.token_hex(5);password=secrets.token_urlsafe(24);new_password=secrets.token_urlsafe(24)
admin=httpx.Client(base_url=BASE,timeout=45);one=httpx.Client(base_url=BASE,timeout=45);two=httpx.Client(base_url=BASE,timeout=45)
def call(client,method,path,data=None,expected=None,revision=None):
    headers={}
    if method!='GET':headers={'X-CSRFToken':client.get('/api/v1/auth/csrf/').json()['csrfToken'],'Origin':BASE}
    if revision is not None:headers['If-Match']=str(revision)
    result=client.request(method,'/api/v1'+path,json=data,headers=headers)
    if expected is not None:assert result.status_code==expected,(path,result.status_code)
    elif result.is_error:raise RuntimeError(f'Account verification failed: {method} {path}: {result.status_code}')
    return result.json() if result.status_code!=204 else None
def login(client,user,secret):return call(client,'POST','/auth/login/',{'username':user,'password':secret})
def private_check(code):
    # Private local operator access to this invocation's isolated container only.
    value=subprocess.run(['docker','exec',container,'python','manage.py','shell','-c',code],cwd=ROOT,check=True,capture_output=True,text=True)
    return json.loads(value.stdout.splitlines()[-1])
login(admin,values['GALALA_ADMIN_USERNAME'],values['GALALA_ADMIN_PASSWORD'])
user=call(admin,'POST','/users/',{'username':'accounts-'+tag,'email':'accounts-'+tag+'@example.invalid','password':password})
faculty=call(admin,'POST','/faculties/',{'name':'SYNTHETIC ACCOUNT TEST ONLY','code':'ACC-'+tag})
member=call(admin,'POST','/memberships/',{'user':user['id'],'faculty':faculty['id'],'program':None,'role':'author'})
framework=next(row for row in call(admin,'GET','/frameworks/') if row['type']=='institutional')
study=call(admin,'POST','/studies/',{'title':'SYNTHETIC ACCOUNT NOTIFICATIONS ONLY','faculty':faculty['id'],'program':None,'academic_year':'SYNTHETIC-2026','cycle':tag,'framework':framework['id'],'profile':'full'})
call(admin,'POST','/assignments/',{'study':study['id'],'user':user['id'],'role':'owner','deadline':time.strftime('%Y-%m-%d')})
login(one,user['username'],password);login(two,user['username'],password)
inbox=call(one,'GET','/notifications/');assert inbox['unread_count']==1
notice=inbox['results'][0];assert 'body' not in notice and 'destination' not in notice
call(two,'POST',f'/notifications/{notice["id"]}/read/',{});assert call(one,'GET','/notifications/')['unread_count']==0
for _ in range(60):
    sent=private_check('from backend.apps.identity.models import EmailDelivery;import json;print(json.dumps(EmailDelivery.objects.filter(recipient_id='+repr(user['id'])+',status="sent").count()))')
    if sent:break
    time.sleep(1)
else:raise RuntimeError('Real notification email worker timed out')
checks.append({'owned_scoped_inbox':True,'mark_read':True,'real_worker_private_file_email':True})
call(one,'PATCH','/notification-preferences/',{'email_enabled':False,'language':'ar','due_soon_days':1})
first=private_check('from backend.apps.identity.notifications import generate_deadline_reminders;import json;print(json.dumps(generate_deadline_reminders()))')
second=private_check('from backend.apps.identity.notifications import generate_deadline_reminders;import json;print(json.dumps(generate_deadline_reminders()))');assert first>=1 and second==0
call(one,'POST','/auth/password/change/',{'current_password':password,'new_password':new_password,'confirm_password':new_password},expected=204)
assert one.get('/api/v1/auth/me/').status_code==200;assert two.get('/api/v1/auth/me/').status_code==403
call(admin,'PATCH',f'/users/{user["id"]}/',{'is_active':False});call(admin,'PATCH',f'/users/{user["id"]}/',{'is_active':True});assert one.get('/api/v1/auth/me/').status_code==403
login(one,user['username'],new_password)
response=call(two,'POST','/auth/password/reset/',{'email':user['email']},expected=202)
unknown=call(two,'POST','/auth/password/reset/',{'email':'unknown-'+tag+'@example.invalid'},expected=202);assert response==unknown
# Read only the synthetic local mailbox through the disposable operator context.
code='from pathlib import Path;from django.conf import settings;import json;prefix='+repr('accounts-'+tag+'@example.invalid')+';messages=[p.read_text() for p in Path(settings.EMAIL_FILE_PATH).glob("*") if prefix in p.read_text()];urls=[line.strip() for message in messages for line in message.splitlines() if "/reset-password#uid=" in line];print(json.dumps(urls[-1:] if urls else []))'
for _ in range(60):
    links=private_check(code)
    if links:break
    time.sleep(1)
else:raise RuntimeError('Real password recovery email worker timed out')
args=parse_qs(urlparse(links[0]).fragment);replacement=secrets.token_urlsafe(24)
body={'uid':args['uid'][0],'token':args['token'][0],'new_password':replacement,'confirm_password':replacement}
call(two,'POST','/auth/password/reset/confirm/',body,expected=204);assert one.get('/api/v1/auth/me/').status_code==403
call(two,'POST','/auth/password/reset/confirm/',body,expected=400);login(one,user['username'],replacement)
checks.append({'password_change_preserves_current_session':True,'other_sessions_end':True,'deactivation_reactivation_does_not_revive_sessions':True,'generic_recovery_response':True,'real_mail_single_use_reset':True,'reminders_deduplicated':True})
call(admin,'DELETE',f'/memberships/{member["id"]}/');assert call(one,'GET','/notifications/')['results']==[]
me=call(admin,'GET','/auth/me/');call(admin,'PATCH',f'/users/{me["id"]}/',{'is_active':False},expected=400)
call(admin,'POST',f'/users/{user["id"]}/administrator/',{'is_staff':True});assert one.get('/api/v1/auth/me/').status_code==403
login(one,user['username'],replacement);assert call(one,'GET','/auth/me/')['is_staff']
call(one,'POST',f'/users/{me["id"]}/administrator/',{'is_staff':False},expected=403)
call(admin,'POST',f'/users/{user["id"]}/administrator/',{'is_staff':False});assert one.get('/api/v1/auth/me/').status_code==403
checks.append({'revoked_scope_hides_notifications':True,'administrator_self_protection':True,'superuser_only_staff_changes':True,'staff_change_ends_target_sessions':True})
(ROOT/'var/verification/accounts-notifications.json').write_text(json.dumps(checks,indent=2)+'\n');print(json.dumps(checks,indent=2))
