"""The storefront's language (X-Client-Locale) becomes the customer's language, so messages arrive in it."""
from __future__ import annotations

import json

import pytest

from apps.identity.infrastructure import models as identity_orm
from apps.identity.infrastructure import site_language
from apps.identity.tests.interfaces.test_profile_avatar_url import _real_authenticated_client

pytestmark = pytest.mark.django_db


def _me(client, auth, **headers):
    response = client.get("/api/v1/identity/users/me", **auth, **headers)
    assert response.status_code == 200
    return json.loads(response.content)["data"]


def test_site_language_header_updates_the_customer_language():
    client, auth = _real_authenticated_client()
    user_id = _me(client, auth)["id"]
    identity_orm.User.objects.filter(id=user_id).update(language="uz")

    _me(client, auth, HTTP_X_CLIENT_LOCALE="ru")
    assert identity_orm.User.objects.get(id=user_id).language == "ru"

    _me(client, auth, HTTP_X_CLIENT_LOCALE="en")
    assert identity_orm.User.objects.get(id=user_id).language == "en"


def test_without_or_with_a_bad_header_the_language_stays():
    client, auth = _real_authenticated_client()
    user_id = _me(client, auth)["id"]
    identity_orm.User.objects.filter(id=user_id).update(language="ru")

    _me(client, auth)
    _me(client, auth, HTTP_X_CLIENT_LOCALE="de")
    _me(client, auth, HTTP_ACCEPT_LANGUAGE="en")  # the browser's language is not the site's language
    assert identity_orm.User.objects.get(id=user_id).language == "ru"


def test_login_code_language_follows_the_login_page():
    client, auth = _real_authenticated_client()
    data = _me(client, auth)
    identity_orm.User.objects.filter(id=data["id"]).update(language="uz")
    assert site_language.remember_for_phone(data["phone_number"], "ru")
    assert identity_orm.User.objects.get(id=data["id"]).language == "ru"
    assert not site_language.remember_for_phone(data["phone_number"], "xx")
