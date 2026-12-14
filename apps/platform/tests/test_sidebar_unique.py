"""Every Dashboard page has one place in the sidebar (the owner: "dublikat bo'lmasin, bitta bo'limga qo'sh")."""
from collections import Counter

from django.conf import settings


def test_each_custom_link_appears_once():
    links = settings.JAZZMIN_SETTINGS["custom_links"]
    urls = Counter(item["url"] for group in links.values() for item in group)
    assert [u for u, n in urls.items() if n > 1] == []


def test_search_analytics_lives_under_analitika():
    links = settings.JAZZMIN_SETTINGS["custom_links"]
    homes = [g for g, items in links.items() if any(i["url"] == "admin:search_searchterm_changelist" for i in items)]
    assert homes == ["Analitika"]
