import json
import os
from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse
from django.views.decorators.http import require_POST, require_GET
from django.views.decorators.csrf import csrf_exempt
from django.db.models import Q
from django.contrib import messages
from .models import GarmentImage
from .classifier import classify_garment, parse_classification_to_model


def library(request):
    """Main gallery/library view with search and filters."""
    qs = GarmentImage.objects.all()

    # Full-text search
    q = request.GET.get('q', '').strip()
    if q:
        qs = qs.filter(
            Q(ai_description__icontains=q) |
            Q(garment_type__icontains=q) |
            Q(style__icontains=q) |
            Q(material__icontains=q) |
            Q(color_palette__icontains=q) |
            Q(pattern__icontains=q) |
            Q(occasion__icontains=q) |
            Q(trend_notes__icontains=q) |
            Q(designer_notes__icontains=q) |
            Q(designer_tags__icontains=q) |
            Q(city__icontains=q) |
            Q(country__icontains=q) |
            Q(location_context__icontains=q)
        )

    # Attribute filters
    filter_fields = [
        'garment_type', 'style', 'pattern', 'season',
        'occasion', 'continent', 'country', 'city',
        'capture_year', 'uploaded_by'
    ]
    active_filters = {}
    for field in filter_fields:
        val = request.GET.get(field, '').strip()
        if val:
            qs = qs.filter(**{f'{field}__iexact': val})
            active_filters[field] = val

    # Material filter (partial match)
    material_filter = request.GET.get('material', '').strip()
    if material_filter:
        qs = qs.filter(material__icontains=material_filter)
        active_filters['material'] = material_filter

    # Consumer profile filter
    consumer_filter = request.GET.get('consumer_profile', '').strip()
    if consumer_filter:
        qs = qs.filter(consumer_profile__icontains=consumer_filter)
        active_filters['consumer_profile'] = consumer_filter

    # Build dynamic filter options from DB
    all_garments = GarmentImage.objects.filter(is_classified=True)

    def distinct_vals(field):
        return sorted(set(
            v for v in all_garments.values_list(field, flat=True)
            if v and v.strip()
        ))

    filter_options = {
        'garment_type': distinct_vals('garment_type'),
        'style': distinct_vals('style'),
        'pattern': distinct_vals('pattern'),
        'season': distinct_vals('season'),
        'occasion': distinct_vals('occasion'),
        'continent': distinct_vals('continent'),
        'country': distinct_vals('country'),
        'city': distinct_vals('city'),
        'uploaded_by': distinct_vals('uploaded_by'),
    }

    # Stats
    total = GarmentImage.objects.count()
    classified = GarmentImage.objects.filter(is_classified=True).count()

    context = {
        'garments': qs,
        'filter_options': filter_options,
        'active_filters': active_filters,
        'search_query': q,
        'total_count': total,
        'classified_count': classified,
        'result_count': qs.count(),
    }
    return render(request, 'garments/library.html', context)


def upload(request):
    """Upload page."""
    if request.method == 'POST':
        files = request.FILES.getlist('images')
        designer_name = request.POST.get('designer_name', 'Designer').strip() or 'Designer'
        capture_year = request.POST.get('capture_year', '').strip()
        capture_month = request.POST.get('capture_month', '').strip()
        location_hint = request.POST.get('location_hint', '').strip()

        uploaded_ids = []
        for f in files:
            g = GarmentImage(
                image=f,
                original_filename=f.name,
                uploaded_by=designer_name,
            )
            if capture_year:
                try:
                    g.capture_year = int(capture_year)
                except ValueError:
                    pass
            if capture_month:
                try:
                    g.capture_month = int(capture_month)
                except ValueError:
                    pass
            if location_hint:
                g.location_context = location_hint
            g.save()
            uploaded_ids.append(g.id)

        # Classify via OpenAI GPT-4o
        api_key = os.getenv("GROQ_API_KEY", "")
        classified_count = 0
        for gid in uploaded_ids:
            g = GarmentImage.objects.get(id=gid)
            try:
                result = classify_garment(g.image.path, api_key)
                parse_classification_to_model(g, result)
                g.is_classified = True
                g.classification_error = ''
                g.save()
                classified_count += 1
            except Exception as e:
                g.classification_error = str(e)
                g.save()

        messages.success(request, f'Uploaded {len(uploaded_ids)} image(s), classified {classified_count}.')
        return redirect('library')

    return render(request, 'garments/upload.html')


def detail(request, pk):
    """Detail view for a single garment."""
    garment = get_object_or_404(GarmentImage, pk=pk)
    return render(request, 'garments/detail.html', {'garment': garment})


@require_POST
def annotate(request, pk):
    """Add/update designer annotations."""
    garment = get_object_or_404(GarmentImage, pk=pk)
    data = json.loads(request.body)

    notes = data.get('notes', '').strip()
    tags_raw = data.get('tags', '')
    if isinstance(tags_raw, list):
        tags = [t.strip() for t in tags_raw if t.strip()]
    else:
        tags = [t.strip() for t in tags_raw.split(',') if t.strip()]

    garment.designer_notes = notes
    garment.set_designer_tags_list(tags)
    garment.save(update_fields=['designer_notes', 'designer_tags'])

    return JsonResponse({
        'success': True,
        'notes': garment.designer_notes,
        'tags': garment.get_designer_tags_list()
    })


@require_POST
def reclassify(request, pk):
    """Re-run AI classification on a garment."""
    garment = get_object_or_404(GarmentImage, pk=pk)
    api_key = os.getenv("GROQ_API_KEY", "")
    try:
        result = classify_garment(garment.image.path, api_key)
        parse_classification_to_model(garment, result)
        garment.is_classified = True
        garment.classification_error = ''
        garment.save()
        return JsonResponse({'success': True, 'message': 'Classification updated.'})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@require_POST
def delete_garment(request, pk):
    """Delete a garment."""
    garment = get_object_or_404(GarmentImage, pk=pk)
    garment.image.delete(save=False)
    garment.delete()
    return JsonResponse({'success': True})


def api_garments(request):
    """JSON API for garments list (used by JS)."""
    qs = GarmentImage.objects.all().values(
        'id', 'original_filename', 'garment_type', 'style',
        'color_palette', 'season', 'occasion', 'uploaded_at', 'is_classified'
    )
    return JsonResponse({'garments': list(qs)})
