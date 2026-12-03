from django import template

register = template.Library()


@register.filter
def percentage_of(value, total):
    """12.5% helper: ``{{ paid|percentage_of:amount }}`` -> ``45.5%``."""
    try:
        value = float(value or 0)
        total = float(total or 0)
    except (TypeError, ValueError):
        return "-"
    if not total:
        return "0%"
    return f"{(value / total) * 100:.1f}%"


@register.filter
def subtract(value, other):
    """Decimal-friendly subtraction."""
    try:
        return float(value or 0) - float(other or 0)
    except (TypeError, ValueError):
        return 0


@register.filter
def get_item(mapping, key):
    try:
        return mapping.get(key)
    except AttributeError:
        return None
