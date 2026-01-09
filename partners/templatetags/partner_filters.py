from django import template

register = template.Library()

@register.filter
def get_item(dictionary, key):
    """Get an item from a dictionary using the key."""
    if isinstance(dictionary, dict):
        return dictionary.get(key, '-')
    return '-'

@register.filter
def status_color(status):
    """Return the color for a status."""
    colors = {
        'DRAFT': '#6B7280',  # gray
        'SUBMITTED': '#3B82F6',  # blue
        'UNDER_REVIEW': '#8B5CF6',  # purple
        'SHORTLISTED': '#10B981',  # green
        'INTERVIEWED': '#F59E0B',  # yellow
        'OFFERED': '#EC4899',  # pink
        'HIRED': '#059669',  # emerald
        'REJECTED': '#EF4444',  # red
        'WITHDRAWN': '#6B7280',  # gray
    }
    return colors.get(status, '#6B7280')  # default gray 