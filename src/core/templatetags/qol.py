# from typing import Any
from django import template

register = template.Library()


@register.simple_tag
def join_by_attr(the_list: list, attr_name: str, separator: str = ", "):
    def get_inside_attr(obj, attr_path: str):
        cur_val = obj
        for sub_attr_name in attr_path.split("."):
            cur_val = getattr(cur_val, sub_attr_name)
        return cur_val
    # (getattr(i, sub_attr_name) for sub_attr_name in attr_name.split("."))
    return separator.join(
        get_inside_attr(i, attr_name)
        for i in the_list
    )


@register.filter
def get_verbose_model_name(obj):
    return obj._meta.verbose_name
