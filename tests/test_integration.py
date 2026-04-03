"""Integration tests for filter and search behavior."""
import sys
import os
import django

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'fashion_app.settings')
django.setup()

from django.test import TestCase, Client
from django.urls import reverse
from garments.models import GarmentImage


class FilterIntegrationTest(TestCase):

    def setUp(self):
        self.client = Client()
        self.g1 = GarmentImage.objects.create(
            original_filename='dress_paris.jpg',
            is_classified=True,
            garment_type='Dress',
            style='Bohemian',
            season='Spring/Summer',
            occasion='Casual',
            pattern='Floral',
            continent='Europe',
            country='France',
            city='Paris',
            uploaded_by='Alice',
            capture_year=2024,
            capture_month=4,
            color_palette='Red, Blue',
            ai_description='A floral bohemian dress from Paris streets.',
        )
        self.g2 = GarmentImage.objects.create(
            original_filename='jacket_tokyo.jpg',
            is_classified=True,
            garment_type='Jacket',
            style='Streetwear',
            season='Autumn/Winter',
            occasion='Casual',
            pattern='Solid',
            continent='Asia',
            country='Japan',
            city='Tokyo',
            uploaded_by='Bob',
            capture_year=2023,
            capture_month=11,
            color_palette='Black, White',
            ai_description='A minimalist streetwear jacket from Tokyo.',
        )
        self.g3 = GarmentImage.objects.create(
            original_filename='coat_nyc.jpg',
            is_classified=True,
            garment_type='Coat',
            style='Formal',
            season='Autumn/Winter',
            occasion='Formal',
            pattern='Plaid',
            continent='North America',
            country='USA',
            city='New York',
            uploaded_by='Alice',
            capture_year=2024,
            capture_month=2,
            color_palette='Beige, Brown',
            ai_description='An elegant plaid coat seen in Manhattan.',
        )

    def _ids(self, resp):
        return [g.pk for g in resp.context['garments']]

    def test_library_loads(self):
        resp = self.client.get(reverse('library'))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.context['total_count'], 3)

    def test_garment_type_filter(self):
        resp = self.client.get(reverse('library'), {'garment_type': 'Dress'})
        self.assertEqual(resp.status_code, 200)
        ids = self._ids(resp)
        self.assertIn(self.g1.pk, ids)
        self.assertNotIn(self.g2.pk, ids)
        self.assertNotIn(self.g3.pk, ids)

    def test_continent_filter(self):
        resp = self.client.get(reverse('library'), {'continent': 'Asia'})
        ids = self._ids(resp)
        self.assertIn(self.g2.pk, ids)
        self.assertNotIn(self.g1.pk, ids)

    def test_country_filter(self):
        resp = self.client.get(reverse('library'), {'country': 'Japan'})
        ids = self._ids(resp)
        self.assertIn(self.g2.pk, ids)
        self.assertNotIn(self.g1.pk, ids)

    def test_city_filter(self):
        resp = self.client.get(reverse('library'), {'city': 'New York'})
        ids = self._ids(resp)
        self.assertIn(self.g3.pk, ids)
        self.assertNotIn(self.g1.pk, ids)

    def test_season_filter(self):
        resp = self.client.get(reverse('library'), {'season': 'Autumn/Winter'})
        self.assertEqual(resp.context['result_count'], 2)

    def test_designer_filter(self):
        resp = self.client.get(reverse('library'), {'uploaded_by': 'Alice'})
        self.assertEqual(resp.context['result_count'], 2)

    def test_full_text_search(self):
        resp = self.client.get(reverse('library'), {'q': 'bohemian'})
        ids = self._ids(resp)
        self.assertIn(self.g1.pk, ids)
        self.assertNotIn(self.g2.pk, ids)

    def test_search_by_description(self):
        resp = self.client.get(reverse('library'), {'q': 'Manhattan'})
        self.assertEqual(resp.context['result_count'], 1)
        self.assertIn(self.g3.pk, self._ids(resp))

    def test_combined_filter_and_search(self):
        resp = self.client.get(reverse('library'), {'continent': 'Europe', 'q': 'floral'})
        self.assertEqual(resp.context['result_count'], 1)
        self.assertIn(self.g1.pk, self._ids(resp))

    def test_no_results(self):
        resp = self.client.get(reverse('library'), {'garment_type': 'Swimsuit'})
        self.assertEqual(resp.context['result_count'], 0)
