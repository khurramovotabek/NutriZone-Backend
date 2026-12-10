"""FastSelect must emit exactly what Django's own Select template emits."""
from __future__ import annotations

from django import forms

from apps.products.infrastructure.admin import FastSelect, _fast_select


CHOICES = [("", "Ta'msiz"), ("a1", 'Shokolad & "Karamel" <b>'), ("Mevalar", [("b2", "Olma"), ("b3", "Nok")]), (7, "Yetti")]


def _pair(value, attrs=None):
    slow = forms.Select(attrs={"class": "x", "data-n": 0, "data-off": False, "data-on": True, **(attrs or {})}, choices=CHOICES)
    fast = FastSelect(attrs={"class": "x", "data-n": 0, "data-off": False, "data-on": True, **(attrs or {})}, choices=CHOICES)
    return slow.render("flavour", value, {"id": "id_flavour", "required": True}), fast.render("flavour", value, {"id": "id_flavour", "required": True})


def test_fast_select_matches_django_markup():
    for value in (None, "", "a1", "b3", 7):
        slow, fast = _pair(value)
        assert fast == slow, (value, slow, fast)


def test_fast_select_swap_reaches_into_related_field_wrapper():
    class Wrapper:
        def __init__(self, widget):
            self.widget = widget

    field = forms.ChoiceField(choices=CHOICES)
    field.widget = Wrapper(forms.Select(choices=CHOICES))
    _fast_select(field)
    assert type(field.widget.widget) is FastSelect
