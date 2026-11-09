"""Portable role-demo startup uses only synthetic data and temporary storage."""
import importlib.util
import io
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.core.management import call_command, CommandError
from django.test import SimpleTestCase, TestCase, override_settings
from backend.apps.frameworks.models import FrameworkVersion
from backend.apps.organizations.models import Faculty
from backend.apps.academics.models import CourseRecord

ROOT=Path(__file__).resolve().parents[3]

@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class RoleDemoBootstrapTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        get_user_model().objects.create_user(username='synthetic-bootstrap-admin',is_staff=True)
        Faculty.objects.create(code='KEEP',name='Existing synthetic college')
        FrameworkVersion.objects.create(key='bootstrap-test',type='institutional',version='test',title='Synthetic framework',source_hash='e'*64,catalog={'standards':[{'id':'S1','indicators':[{'id':'I1','requirements':[]}]},{'id':'S2','indicators':[{'id':'I2','requirements':[]}]}]})
    @override_settings(DEBUG=True)
    def test_first_start_seeds_and_restart_preserves_passwords_and_edits(self):
        with tempfile.TemporaryDirectory() as directory:
            credentials=Path(directory)/'accounts.json'
            call_command('seed_role_demo',credentials=str(credentials),if_missing=True,stdout=io.StringIO())
            original=credentials.read_bytes();data=json.loads(original)
            self.assertEqual(len(data['accounts']),7)
            self.assertEqual(CourseRecord.objects.count(),3)
            person=get_user_model().objects.get(username='demo.doctor.a');person.set_password('Changed-synthetic-password');person.save()
            course=CourseRecord.objects.get(course_code='DEMO101');course.title='Preserve this edited draft';course.save()
            call_command('seed_role_demo',credentials=str(credentials),if_missing=True,stdout=io.StringIO())
            person.refresh_from_db();course.refresh_from_db()
            self.assertTrue(person.check_password('Changed-synthetic-password'))
            self.assertEqual(course.title,'Preserve this edited draft')
            self.assertEqual(credentials.read_bytes(),original)
            self.assertEqual(credentials.stat().st_mode & 0o777,0o600)
            self.assertEqual(Faculty.objects.count(),3)
    @override_settings(DEBUG=False)
    def test_automatic_seeding_is_blocked_outside_development(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'accounts.json'
            with self.assertRaisesMessage(CommandError,'DJANGO_DEBUG=1'):
                call_command('seed_role_demo',credentials=str(path),if_missing=True,stdout=io.StringIO())
            self.assertFalse(path.exists());self.assertEqual(get_user_model().objects.count(),1)
    @override_settings(DEBUG=True)
    def test_partial_name_collision_does_not_create_or_reset_accounts(self):
        person=get_user_model().objects.create_user(username='demo.doctor.a',password='Keep-synthetic-password')
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'accounts.json'
            with self.assertRaises(CommandError):call_command('seed_role_demo',credentials=str(path),if_missing=True,stdout=io.StringIO())
            person.refresh_from_db();self.assertTrue(person.check_password('Keep-synthetic-password'));self.assertEqual(get_user_model().objects.count(),2);self.assertFalse(path.exists())

class LocalDemoSetupTests(SimpleTestCase):
    def test_fresh_setup_enables_demo_and_never_replaces_existing_configuration(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);(root/'scripts').mkdir();script=root/'scripts/setup_local.py';shutil.copyfile(ROOT/'scripts/setup_local.py',script)
            result=subprocess.run([sys.executable,str(script),'--admin','synthetic-admin'],capture_output=True,text=True,check=True)
            initial=(root/'.env').read_text();values=dict(line.split('=',1) for line in initial.splitlines())
            self.assertEqual(values['GALALA_SEED_ROLE_DEMO'],'1');self.assertEqual(values['GALALA_ADMIN_USERNAME'],'synthetic-admin');self.assertGreaterEqual(len(values['GALALA_ADMIN_PASSWORD']),12)
            self.assertNotIn(values['GALALA_ADMIN_PASSWORD'],result.stdout)
            again=subprocess.run([sys.executable,str(script),'--no-demo'],capture_output=True,text=True)
            self.assertNotEqual(again.returncode,0);self.assertEqual((root/'.env').read_text(),initial)
    def test_empty_setup_opt_out_does_not_seed_roles_or_implicit_admin(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);(root/'scripts').mkdir();script=root/'scripts/setup_local.py';shutil.copyfile(ROOT/'scripts/setup_local.py',script)
            subprocess.run([sys.executable,str(script),'--no-demo'],capture_output=True,text=True,check=True)
            values=dict(line.split('=',1) for line in (root/'.env').read_text().splitlines())
            self.assertEqual(values['GALALA_SEED_ROLE_DEMO'],'0');self.assertEqual(values['GALALA_ADMIN_USERNAME'],'')
    def test_login_export_writes_private_files_without_printing_passwords(self):
        spec=importlib.util.spec_from_file_location('demo_account_export',ROOT/'scripts/demo_accounts.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        accounts=[{'username':f'demo.synthetic.{i}','password':f'Synthetic-password-{i}','role':'viewer','faculty':'Synthetic faculty','program':'All programs'} for i in range(7)]
        result=subprocess.CompletedProcess([],0,stdout=json.dumps({'accounts':accounts}),stderr='')
        with tempfile.TemporaryDirectory() as directory, patch.object(module.subprocess,'run',return_value=result), patch.object(sys,'argv',['demo_accounts.py','--output-dir',directory]), patch('sys.stdout',new_callable=io.StringIO) as output:
            module.main();path=Path(directory)/'demo-accounts.md';self.assertEqual(path.stat().st_mode & 0o777,0o600);self.assertIn(accounts[0]['username'],path.read_text());self.assertNotIn(accounts[0]['password'],output.getvalue())
