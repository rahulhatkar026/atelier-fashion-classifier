#!/usr/bin/env python3
"""
Model Evaluation Script
-----------------------
Classifies a set of labelled garment images and reports per-attribute accuracy.

Usage:
    python eval/evaluate.py --images_dir eval/images --labels eval/labels.json --api_key gsk_...

Or with env var:
    GROQ_API_KEY=gsk_... python eval/evaluate.py --images_dir eval/images --labels eval/labels.json

Get a free Groq API key at https://console.groq.com

labels.json format:
[
  {
    "filename": "image001.jpg",
    "garment_type": "Dress",
    "style": "Bohemian",
    "material": "Cotton",
    "color_palette": "Red, Blue",
    "pattern": "Floral",
    "season": "Spring/Summer",
    "occasion": "Casual"
  },
  ...
]
"""

import argparse
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'fashion_app.settings')

import django
django.setup()

from garments.classifier import classify_garment

EVAL_FIELDS = [
    'garment_type', 'style', 'material', 'color_palette',
    'pattern', 'season', 'occasion'
]


def normalise(val: str) -> str:
    return (val or '').strip().lower()


def field_match(predicted: str, expected: str) -> bool:
    """Fuzzy match — check if any expected token appears in prediction."""
    p = normalise(predicted)
    e = normalise(expected)
    if p == e:
        return True
    # Partial: expected tokens in predicted
    expected_tokens = [t.strip() for t in e.split(',')]
    for token in expected_tokens:
        if token and token in p:
            return True
    return False


def evaluate(images_dir: str, labels_path: str, api_key: str, delay: float = 1.0):
    with open(labels_path) as f:
        labels = json.load(f)

    results = []
    per_field_correct = {field: 0 for field in EVAL_FIELDS}
    per_field_total = {field: 0 for field in EVAL_FIELDS}

    print(f"\n{'='*60}")
    print(f"  ATELIER — Model Evaluation")
    print(f"  Images: {images_dir}")
    print(f"  Test set size: {len(labels)}")
    print(f"{'='*60}\n")

    for i, label in enumerate(labels):
        filename = label['filename']
        image_path = os.path.join(images_dir, filename)

        if not os.path.exists(image_path):
            print(f"  [{i+1}/{len(labels)}] SKIP {filename} — file not found")
            continue

        print(f"  [{i+1}/{len(labels)}] Classifying {filename}...", end=' ', flush=True)

        try:
            prediction = classify_garment(image_path, api_key)
        except Exception as e:
            print(f"ERROR: {e}")
            results.append({'filename': filename, 'error': str(e)})
            continue

        row = {'filename': filename, 'fields': {}}
        for field in EVAL_FIELDS:
            expected = label.get(field, '')
            predicted = prediction.get(field, '')
            if not expected:
                continue
            match = field_match(predicted, expected)
            per_field_total[field] += 1
            if match:
                per_field_correct[field] += 1
            row['fields'][field] = {
                'expected': expected,
                'predicted': predicted,
                'match': match
            }

        matched = sum(1 for v in row['fields'].values() if v['match'])
        total = len(row['fields'])
        status = '✓' if matched == total else f'{matched}/{total}'
        print(status)
        results.append(row)

        if delay and api_key:
            time.sleep(delay)

    # ── REPORT ──
    print(f"\n{'='*60}")
    print(f"  Per-Attribute Accuracy")
    print(f"{'='*60}")
    overall_correct = 0
    overall_total = 0
    for field in EVAL_FIELDS:
        total = per_field_total[field]
        correct = per_field_correct[field]
        overall_correct += correct
        overall_total += total
        if total > 0:
            acc = correct / total * 100
            bar = '█' * int(acc / 5) + '░' * (20 - int(acc / 5))
            print(f"  {field:<20} {bar} {acc:5.1f}%  ({correct}/{total})")

    if overall_total > 0:
        overall_acc = overall_correct / overall_total * 100
        print(f"\n  {'Overall':<20} {'─'*20} {overall_acc:5.1f}%  ({overall_correct}/{overall_total})")

    print(f"\n{'='*60}\n")

    # Save results
    output_path = os.path.join(os.path.dirname(labels_path), 'eval_results.json')
    with open(output_path, 'w') as f:
        json.dump({
            'per_field_accuracy': {
                field: {
                    'accuracy': per_field_correct[field] / per_field_total[field] if per_field_total[field] else 0,
                    'correct': per_field_correct[field],
                    'total': per_field_total[field]
                }
                for field in EVAL_FIELDS
            },
            'overall_accuracy': overall_correct / overall_total if overall_total else 0,
            'results': results
        }, indent=2)
    print(f"  Results saved to: {output_path}\n")

    return per_field_correct, per_field_total


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Evaluate garment classifier accuracy')
    parser.add_argument('--images_dir', default='eval/images', help='Directory of test images')
    parser.add_argument('--labels', default='eval/labels.json', help='Path to labels JSON file')
    parser.add_argument('--api_key', default=os.getenv('GROQ_API_KEY', ''), help='Groq API key (or set GROQ_API_KEY env var)')
    parser.add_argument('--delay', type=float, default=1.0, help='Delay between API calls (seconds)')
    args = parser.parse_args()

    if not os.path.exists(args.labels):
        print(f"Labels file not found: {args.labels}")
        print("Create eval/labels.json with your test set. See script header for format.")
        sys.exit(1)

    evaluate(args.images_dir, args.labels, args.api_key, args.delay)
