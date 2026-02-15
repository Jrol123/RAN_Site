from django import template

register = template.Library()


@register.filter
def get_item(dictionary, key):
    return dictionary.get(key)


@register.filter
def get_tuple(item1, item2):
    return (item1, item2)


@register.filter
def get_verbose_model_name(obj):
    return obj._meta.verbose_name
