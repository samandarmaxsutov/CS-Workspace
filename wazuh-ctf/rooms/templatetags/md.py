from django import template
from django.utils.safestring import mark_safe
import markdown as md

register = template.Library()

_md = md.Markdown(extensions=["fenced_code", "tables", "nl2br", "sane_lists"])


@register.filter
def markdown(value):
    _md.reset()
    return mark_safe(_md.convert(value or ""))
