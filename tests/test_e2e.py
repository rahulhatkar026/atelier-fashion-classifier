"""End-to-end tests: upload → classify → filter."""
import sys
import os
import io
import json
import django
from PIL import Image as PILImage

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'fashion_app.settings')
django.setup()

from django.test import TestCase, Client, override_settings
from django.urls import reverse
from django.core.files.uploadedfile import SimpleUploadedFile
from garments.models import GarmentImage


def make_test_image(filename='test.jpg', color=(200, 150, 100)):
    """Create a minimal valid JPEG image for testing."""
    img = PILImage.new('RGB', (100, 150), color=color)
    buf = io.BytesIO()
    img.save(buf, format='JPEG')
    return SimpleUploadedFile(filename, buf.getvalue(), content_type='image/jpeg')


@override_settings(GROQ_API_KEY='')  # Empty key → mock classification (no real API calls)
class UploadClassifyFilterE2ETest(TestCase):

    def setUp(self):
        self.client = Client()

    def test_full_workflow(self):
        """Upload → auto-classify (mock) → appears in library → filterable."""
        # 1. Upload
        img = make_test_image('garment_test.jpg')
        resp = self.client.post(reverse('upload'), {
            'images': img,
            'designer_name': 'TestDesigner',
            'capture_year': '2024',
            'capture_month': '6',
            'location_hint': 'Street Fashion',
        }, follow=True)
        self.assertEqual(resp.status_code, 200)

        # 2. Garment exists and is classified (mock)
        g = GarmentImage.objects.last()
        self.assertIsNotNone(g)
        self.assertTrue(g.is_classified)
        self.assertEqual(g.uploaded_by, 'TestDesigner')
        self.assertEqual(g.capture_year, 2024)
        self.assertEqual(g.capture_month, 6)

        # 3. Appears in library
        resp = self.client.get(reverse('library'))
        self.assertEqual(resp.status_code, 200)
        self.assertGreater(resp.context['total_count'], 0)

        # 4. Detail page loads
        resp = self.client.get(reverse('detail', args=[g.pk]))
        self.assertEqual(resp.status_code, 200)

        # 5. Filter by garment type returns it
        if g.garment_type:
            resp = self.client.get(reverse('library'), {'garment_type': g.garment_type})
            self.assertEqual(resp.status_code, 200)
            ids = [x.pk for x in resp.context['garments']]
            self.assertIn(g.pk, ids)

        # 6. Designer filter
        resp = self.client.get(reverse('library'), {'uploaded_by': 'TestDesigner'})
        ids = [x.pk for x in resp.context['garments']]
        self.assertIn(g.pk, ids)

    def test_annotate_and_search(self):
        """Upload → annotate → search by annotation tag."""
        img = make_test_image('annotate_test.jpg')
        self.client.post(reverse('upload'), {'images': img, 'designer_name': 'QA'}, follow=True)
        g = GarmentImage.objects.last()

        # Annotate
        resp = self.client.post(
            reverse('annotate', args=[g.pk]),
            data=json.dumps({'notes': 'Interesting neckline detail', 'tags': ['neckline', 'detail']}),
            content_type='application/json',
            HTTP_X_CSRFTOKEN=self._get_csrf()
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertTrue(data['success'])

        # Search finds annotation
        g.refresh_from_db()
        self.assertIn('neckline', g.get_designer_tags_list())

        resp = self.client.get(reverse('library'), {'q': 'neckline'})
        ids = [x.pk for x in resp.context['garments']]
        self.assertIn(g.pk, ids)

    def test_delete_garment(self):
        """Upload → delete → gone from library."""
        img = make_test_image('delete_test.jpg')
        self.client.post(reverse('upload'), {'images': img, 'designer_name': 'QA'}, follow=True)
        g = GarmentImage.objects.last()
        pk = g.pk

        resp = self.client.post(
            reverse('delete_garment', args=[pk]),
            HTTP_X_CSRFTOKEN=self._get_csrf()
        )
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(GarmentImage.objects.filter(pk=pk).exists())

    def _get_csrf(self):
        resp = self.client.get(reverse('library'))
        return resp.cookies.get('csrftoken', type('', (object,), {'value': ''})()).value or ''
