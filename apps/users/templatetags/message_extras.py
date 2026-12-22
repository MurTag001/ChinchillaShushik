import re
from django import template
from django.utils.html import urlize
from django.utils.safestring import mark_safe

register = template.Library()
LINK_TAG_RE = re.compile(r'<a\s+', re.IGNORECASE)


@register.filter(needs_autoescape=True)
def message_links(value, autoescape=True):
    html = urlize(value, nofollow=True, autoescape=autoescape)
    html = LINK_TAG_RE.sub(
        '<a target="_blank" rel="noopener noreferrer nofollow" ', html
    )
    return mark_safe(html)