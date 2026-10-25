import io
import json
import tempfile
from pathlib import Path
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from rest_framework.test import APIClient
from PIL import Image

class FrontendBoundaryTests(TestCase):
    def setUp(self):
        self.root = tempfile.TemporaryDirectory()
        self.addCleanup(self.root.cleanup)
        root = Path(self.root.name)
        self.public = root / 'frontend/dist'
        self.public.mkdir(parents=True)
        (self.public/'index.html').write_text('<html>Application</html>')
        (root/'canary.txt').write_text('PRIVATE_CANARY')
        self.override = override_settings(BASE_DIR=root)
        self.override.enable()
        self.addCleanup(self.override.disable)

    def test_spa_navigation_works_and_api_typo_remains_404(self):
        response = self.client.get('/studies/example')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Application', b''.join(response.streaming_content))
        self.assertEqual(self.client.get('/api/does-not-exist').status_code, 404)

    def test_encoded_traversal_and_symlink_do_not_expose_private_files(self):
        for path in ['/%2e%2e/%2e%2e/canary.txt', '/media/canary.txt', '/var/canary.txt']:
            response = self.client.get(path)
            self.assertEqual(response.status_code, 404)
        (self.public/'link.txt').symlink_to(Path(self.root.name)/'canary.txt')
        self.assertEqual(self.client.get('/link.txt').status_code, 404)

class CompatibilitySecurityTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = get_user_model().objects.create_user(username='compat-test', password='Synthetic-Test-Pass-391!')

    def test_legacy_generation_requires_authentication(self):
        response = self.client.post('/api/generate/course-spec', {'payload':'{}'}, format='multipart')
        self.assertEqual(response.status_code,403)

    def test_invalid_course_shape_is_422(self):
        self.client.force_authenticate(self.user)
        response = self.client.post('/api/generate/course-spec', {'payload':'[]'}, format='multipart')
        self.assertEqual(response.status_code,422)

    def test_invalid_logo_rejected_before_generation(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        from backend.compat import validated_logo
        from rest_framework.exceptions import ValidationError
        with self.assertRaises(ValidationError):
            validated_logo(SimpleUploadedFile('fake.png',b'not an image'))
        output=io.BytesIO();Image.new('RGB',(20,20)).save(output,format='PNG')
        result=validated_logo(SimpleUploadedFile('image.png',output.getvalue()))
        with Image.open(io.BytesIO(result)) as image:
            self.assertEqual(image.format,'JPEG')
