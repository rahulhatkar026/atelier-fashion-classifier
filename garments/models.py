from django.db import models
import json


class GarmentImage(models.Model):
    image = models.ImageField(upload_to='uploads/%Y/%m/')
    original_filename = models.CharField(max_length=255, blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    uploaded_by = models.CharField(max_length=100, blank=True, default='Designer')

    ai_description = models.TextField(blank=True)
    garment_type = models.CharField(max_length=100, blank=True)
    style = models.CharField(max_length=100, blank=True)
    material = models.CharField(max_length=200, blank=True)
    color_palette = models.CharField(max_length=200, blank=True)
    pattern = models.CharField(max_length=100, blank=True)
    season = models.CharField(max_length=50, blank=True)
    occasion = models.CharField(max_length=100, blank=True)
    consumer_profile = models.CharField(max_length=200, blank=True)
    trend_notes = models.TextField(blank=True)

    continent = models.CharField(max_length=100, blank=True)
    country = models.CharField(max_length=100, blank=True)
    city = models.CharField(max_length=100, blank=True)
    location_context = models.CharField(max_length=200, blank=True)

    capture_year = models.IntegerField(null=True, blank=True)
    capture_month = models.IntegerField(null=True, blank=True)

    is_classified = models.BooleanField(default=False)
    classification_error = models.TextField(blank=True)

    designer_tags = models.TextField(blank=True)
    designer_notes = models.TextField(blank=True)

    class Meta:
        ordering = ['-uploaded_at']

    def __str__(self):
        return f"{self.garment_type or 'Unclassified'} - {self.original_filename}"

    def get_designer_tags_list(self):
        if self.designer_tags:
            try:
                return json.loads(self.designer_tags)
            except Exception:
                return []
        return []

    def set_designer_tags_list(self, tags):
        self.designer_tags = json.dumps(tags)

    def get_color_list(self):
        if self.color_palette:
            return [c.strip() for c in self.color_palette.split(',') if c.strip()]
        return []

    def get_material_list(self):
        if self.material:
            return [m.strip() for m in self.material.split(',') if m.strip()]
        return []
