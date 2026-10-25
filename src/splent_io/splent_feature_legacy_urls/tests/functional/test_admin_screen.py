"""/admin/legacy-urls: the old addresses, for administrators only."""

import pytest

from splent_framework.db import db
from splent_io.splent_feature_auth.models import User

URL = "/admin/legacy-urls"


def _sign_in(client, email, password):
    client.post("/login", data={"email": email, "password": password})


@pytest.fixture
def accounts(test_client, test_app):
    with test_app.app_context():
        db.session.add(
            User(email="boss@example.com", password="boss12345", role="admin")
        )
        db.session.add(User(email="reader@example.com", password="reader123"))
        db.session.commit()
    return test_client


@pytest.fixture
def in_english(test_client, test_app, monkeypatch):
    supported = list(test_app.config.get("BABEL_SUPPORTED_LOCALES") or ["en"])
    if "en" not in supported:
        monkeypatch.setitem(
            test_app.config, "BABEL_SUPPORTED_LOCALES", [*supported, "en"]
        )
    with test_client.session_transaction() as session:
        session["locale"] = "en"
    return test_client


@pytest.fixture
def boss(accounts, in_english):
    _sign_in(accounts, "boss@example.com", "boss12345")
    return accounts


def test_the_screen_is_for_administrators_only(accounts):
    assert accounts.get(URL).status_code in (302, 401)
    _sign_in(accounts, "reader@example.com", "reader123")
    assert accounts.get(URL).status_code == 403


def test_it_lists_and_narrows_the_addresses(boss, addresses):
    addresses(
        ("/doi/10.1/a/", "/doi/10.1/b/", 308, "doi_mapping:1"),
        ("/old", None, 410, None),
    )

    page = boss.get(URL).get_data(as_text=True)
    narrowed = boss.get(f"{URL}?q=doi").get_data(as_text=True)
    gone = boss.get(f"{URL}?status=410").get_data(as_text=True)

    assert "Redirected: 1. Gone: 1." in page
    assert '<code class="text-break">/doi/10.1/a/</code>' in page
    assert "doi_mapping:1" in page
    assert "/doi/10.1/a/" in narrowed and ">/old<" not in narrowed
    assert ">/old<" in gone and "/doi/10.1/a/" not in gone


def test_an_empty_table_says_so(boss):
    assert "No address matches." in boss.get(URL).get_data(as_text=True)
