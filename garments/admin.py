from django.contrib import admin
from .models import GarmentImage

@admin.register(GarmentImage)
class GarmentImageAdmin(admin.ModelAdmin):
    list_display = ['id', 'garment_type', 'style', 'uploaded_by', 'city', 'country', 'is_classified', 'uploaded_at']
    list_filter = ['is_classified', 'garment_type', 'style', 'season', 'occasion', 'continent']
    search_fields = ['garment_type', 'style', 'ai_description', 'designer_notes', 'city', 'country']
    readonly_fields = ['uploaded_at', 'is_classified']
