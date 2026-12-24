"""Compute dataset quality statistics and portable figures."""

from collections import Counter
from html import escape
from statistics import mean, median, quantiles


def text_lengths(rows: list[dict]) -> dict:
    lengths = [len(row["text_normalized"].split()) for row in rows]
    return {
        "min": min(lengths),
        "max": max(lengths),
        "mean": round(mean(lengths), 2),
        "median": median(lengths),
        "p95": round(quantiles(lengths, n=100, method="inclusive")[94], 2),
        "histogram": dict(Counter(
            f"{((length - 1) // 5) * 5 + 1:02d}–{((length - 1) // 5 + 1) * 5:02d}"
            for length in lengths
        )),
    }


def recipe_quality(rows: list[dict], raw_count: int, rejections: dict) -> dict:
    ingredients = [item for row in rows for item in row["ingredients"]]
    missing_fields = (
        "cuisine", "meal_type", "servings", "prep_time_minutes", "cook_time_minutes",
        "total_time_minutes", "instructions", "nutrition", "estimated_cost_mad",
    )
    return {
        "raw_count": raw_count,
        "valid_count": len(rows),
        "rejected_count": sum(rejections.values()),
        "duplicate_count": rejections.get("duplicate_recipe", 0),
        "rejections": rejections,
        "missing_values": {key: sum(row[key] is None for row in rows) for key in missing_fields},
        "ingredient_entries": len(ingredients),
        "distinct_ingredients": len({item["normalized_name"] for item in ingredients}),
        "quantity_coverage": sum(item["quantity"] is not None for item in ingredients),
        "unit_coverage": sum(item["unit"] is not None for item in ingredients),
        "meal_types": dict(Counter(row["meal_type"] or "unknown" for row in rows)),
        "dietary_status": dict(Counter(row["dietary_tags_status"] for row in rows)),
        "allergen_status": dict(Counter(row["allergen_status"] for row in rows)),
        "dietary_tags": dict(Counter(tag for row in rows for tag in row["dietary_tags"])),
        "source_distribution": dict(Counter(row["source_id"] for row in rows)),
        "license_distribution": dict(Counter(row["license"] for row in rows)),
        "nutrition_coverage": sum(row["nutrition"] is not None for row in rows),
        "price_coverage": sum(row["estimated_cost_mad"] is not None for row in rows),
    }


def bar_figure(title: str, counts: dict[str, int], maximum: int | None = None) -> bytes:
    """Render an accessible horizontal bar figure with exact counts."""
    scale = maximum if maximum is not None else max(counts.values())
    height = 74 + 32 * len(counts)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="740" height="{height}"'
        f' viewBox="0 0 740 {height}" role="img" aria-labelledby="title desc">',
        f'<title id="title">{escape(title)}</title>',
        f'<desc id="desc">{escape(", ".join(f"{k}: {v}" for k, v in counts.items()))}</desc>',
        f'<rect width="740" height="{height}" fill="#f6f7f2"/>',
        '<g font-family="system-ui, sans-serif" fill="#202b24">',
        f'<text x="22" y="37" font-weight="700" font-size="22">{escape(title)}</text>',
    ]
    for index, (label, count) in enumerate(counts.items()):
        y = 60 + index * 32
        width = 420 * count / scale if scale else 0
        parts.extend([
            f'<text x="22" y="{y + 15}" font-size="15">{escape(label)}</text>',
            f'<rect x="240" y="{y}" width="420" height="20" rx="3" fill="#e3e9e1"/>',
            f'<rect x="240" y="{y}" width="{width:.2f}" height="20" rx="3" fill="#245c3b"/>',
            f'<text x="677" y="{y + 15}" font-size="15">{count}</text>',
        ])
    return ("\n".join(parts + ["</g>", "</svg>"]) + "\n").encode("utf-8")
