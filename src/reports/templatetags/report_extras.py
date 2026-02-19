from typing import Any
from django import template

register = template.Library()


@register.filter
def get_by_idx(obj, id: int):
    return obj[id]


@register.filter
def is_str(obj) -> bool:
    return isinstance(obj, str)


@register.filter
def is_none(obj) -> bool:
    return obj is None


@register.filter
def get_item(dictionary, key):
    return dictionary.get(key)


@register.filter
def get_tuple(item1, item2):
    return (item1, item2)


@register.filter
def get_triple_tuple(item1, tuple1: tuple[Any, Any]) -> tuple[Any, Any, Any]:
    return (item1, *tuple1)


@register.filter
def get_verbose_model_name(obj):
    return obj._meta.verbose_name
