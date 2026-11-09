import html as html_lib
import re
from django import template
from django.utils.html import strip_tags
from django.utils.safestring import mark_safe

register = template.Library()

@register.filter
def plain_text(value):
    # For meta descriptions: striptags alone leaves entities like &nbsp;, which would show as literal text.
    return " ".join(html_lib.unescape(strip_tags(str(value))).split())

@register.filter
def optimize_images(html, transform="c_limit,w_900,q_auto,f_auto"):
    pattern = r'(https://res\.cloudinary\.com/[^/]+/image/upload/)(?!c_|w_|q_|f_)'
    # Lesson.save sanitizes (migration 0004 cleaned older rows), so this only adds the image transforms.
    return mark_safe(re.sub(pattern, rf'\1{transform}/', str(html)))
