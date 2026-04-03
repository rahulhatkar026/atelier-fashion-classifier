from groq import Groq
import base64
import json
import re
import os
from pathlib import Path


def _mock_classification() -> dict:
    """
    Return a fully-structured mock classification dict.
    Used when GROQ_API_KEY is not set (local dev / testing).
    """
    return {
        'ai_description': (
            'A versatile midi dress in a warm terracotta hue with delicate floral embroidery '
            'along the neckline. The relaxed silhouette and natural fabric suggest a bohemian '
            'aesthetic suited to warm-weather occasions.'
        ),
        'garment_type': 'Dress',
        'style': 'Bohemian',
        'material': 'Cotton, Linen',
        'color_palette': 'Terracotta, Cream',
        'pattern': 'Floral',
        'season': 'Spring/Summer',
        'occasion': 'Casual',
        'consumer_profile': 'Young Adult Female 20-30',
        'trend_notes': 'Earthy tones and artisan embroidery remain strong in boho-casual segments.',
        'continent': 'Europe',
        'country': 'France',
        'city': 'Paris',
        'location_context': 'Street Fashion',
    }


def classify_garment(image_path: str, api_key: str = None) -> dict:
    """
    Classify a garment image using Groq's llama-4-scout vision model (free tier).
    Returns a dict with structured attributes.

    Falls back to _mock_classification() when no GROQ_API_KEY is configured,
    so the app and all tests work without an API key.
    """
    key = api_key or os.getenv('GROQ_API_KEY', '')
    if not key:
        return _mock_classification()

    client = Groq(api_key=key)

    with open(image_path, 'rb') as f:
        image_data = base64.standard_b64encode(f.read()).decode('utf-8')

    ext = Path(image_path).suffix.lower()
    media_type_map = {
        '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg',
        '.png': 'image/png', '.gif': 'image/gif', '.webp': 'image/webp'
    }
    media_type = media_type_map.get(ext, 'image/jpeg')

    prompt = """Analyze this fashion/garment image and return a JSON object with the following fields.
Be specific and detailed. If a field cannot be determined from the image, use an empty string.

Return ONLY valid JSON, no markdown, no explanation:

{
  "ai_description": "Rich natural language description of the garment, style, and overall aesthetic (2-4 sentences)",
  "garment_type": "e.g. Dress, Jacket, Trousers, Blouse, Coat, Skirt, Jumpsuit, Suit, T-shirt, etc.",
  "style": "e.g. Bohemian, Minimalist, Streetwear, Formal, Casual, Vintage, Avant-garde, Ethnic, etc.",
  "material": "comma-separated list e.g. Cotton, Silk, Denim, Linen, Wool, Polyester, etc.",
  "color_palette": "comma-separated main colors e.g. Navy Blue, Cream White, Burnt Orange",
  "pattern": "e.g. Solid, Stripes, Floral, Geometric, Plaid, Animal Print, Abstract, etc.",
  "season": "Spring/Summer, Autumn/Winter, or All-Season",
  "occasion": "e.g. Casual, Formal, Evening, Office, Beach, Festival, Sportswear, etc.",
  "consumer_profile": "Target demographic e.g. Young Adult Female 20-30, Professional Male 30-45, etc.",
  "trend_notes": "Brief notes on current trend relevance, inspirations, or market positioning",
  "continent": "Continent where this style originates or was captured e.g. Europe, Asia, North America",
  "country": "Country of origin/style e.g. France, Japan, USA",
  "city": "City if identifiable e.g. Paris, Tokyo, New York",
  "location_context": "e.g. Street Fashion, Boutique, Market, Runway, Vintage Store"
}"""

    response = client.chat.completions.create(
        model="meta-llama/llama-4-scout-17b-16e-instruct",
        max_tokens=1000,
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:{media_type};base64,{image_data}",
                        },
                    },
                    {
                        "type": "text",
                        "text": prompt
                    }
                ],
            }
        ],
    )

    raw = response.choices[0].message.content.strip()
    raw = re.sub(r'^```(?:json)?\s*', '', raw)
    raw = re.sub(r'\s*```$', '', raw)
    return json.loads(raw)


def parse_classification_to_model(garment_obj, classification: dict):
    """Apply classification dict to a GarmentImage model instance."""
    fields = [
        'ai_description', 'garment_type', 'style', 'material',
        'color_palette', 'pattern', 'season', 'occasion',
        'consumer_profile', 'trend_notes', 'continent', 'country',
        'city', 'location_context'
    ]
    for field in fields:
        value = classification.get(field, '')
        if value:
            setattr(garment_obj, field, str(value))
    return garment_obj
