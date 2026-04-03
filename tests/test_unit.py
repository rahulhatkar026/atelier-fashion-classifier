"""Unit tests for classifier output parsing."""
import json
import sys
import os
import django

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'fashion_app.settings')
django.setup()

from django.test import TestCase
from garments.models import GarmentImage
from garments.classifier import parse_classification_to_model, _mock_classification


class ClassifierParsingTest(TestCase):
    """Test parsing of model output into structured attributes."""

    def setUp(self):
        self.garment = GarmentImage(original_filename='test.jpg')

    def test_parse_basic_fields(self):
        data = {
            'garment_type': 'Dress',
            'style': 'Bohemian',
            'material': 'Cotton, Linen',
            'color_palette': 'Terracotta, Cream',
            'pattern': 'Floral',
            'season': 'Spring/Summer',
            'occasion': 'Casual',
            'consumer_profile': 'Young Adult Female 20-30',
            'trend_notes': 'Earthy tones trending',
            'continent': 'Europe',
            'country': 'France',
            'city': 'Paris',
            'location_context': 'Street Fashion',
            'ai_description': 'A lovely dress.'
        }
        parse_classification_to_model(self.garment, data)
        self.assertEqual(self.garment.garment_type, 'Dress')
        self.assertEqual(self.garment.style, 'Bohemian')
        self.assertEqual(self.garment.country, 'France')
        self.assertEqual(self.garment.city, 'Paris')

    def test_parse_handles_missing_fields(self):
        data = {'garment_type': 'Jacket'}
        parse_classification_to_model(self.garment, data)
        self.assertEqual(self.garment.garment_type, 'Jacket')
        self.assertEqual(self.garment.style, '')  # default blank

    def test_parse_empty_dict(self):
        parse_classification_to_model(self.garment, {})
        self.assertEqual(self.garment.garment_type, '')

    def test_mock_classification_structure(self):
        mock = _mock_classification()
        required_keys = ['garment_type', 'style', 'material', 'color_palette',
                         'pattern', 'season', 'occasion', 'consumer_profile',
                         'trend_notes', 'continent', 'country', 'city', 'location_context']
        for key in required_keys:
            self.assertIn(key, mock)

    def test_color_list_parsing(self):
        self.garment.color_palette = 'Navy Blue, Cream White, Burnt Orange'
        colors = self.garment.get_color_list()
        self.assertEqual(len(colors), 3)
        self.assertIn('Navy Blue', colors)

    def test_designer_tags_json(self):
        tags = ['vintage', 'floral', 'summer']
        self.garment.set_designer_tags_list(tags)
        self.assertEqual(self.garment.get_designer_tags_list(), tags)

    def test_designer_tags_empty(self):
        self.garment.designer_tags = ''
        self.assertEqual(self.garment.get_designer_tags_list(), [])

    def test_material_list(self):
        self.garment.material = 'Silk, Cotton, Polyester'
        mats = self.garment.get_material_list()
        self.assertEqual(len(mats), 3)
        self.assertIn('Silk', mats)
