"""An address the hub used to answer gets its row's answer, and only when
nothing else answers it."""

import pytest


@pytest.fixture
def moved(addresses):
    addresses(
        ("/doi/10.5281/zenodo.1/", "/doi/10.5281/zenodo.2/", 308, "doi_mapping:1"),
        ("/dataset/list", "/datasets/list", 301, None),
        ("/developer/old", "https://example.org/new", 301, None),
        ("/moved/here", "/moved/there", 308, None),
        ("/retired/page", None, 410, None),
        ("/login", "/elsewhere", 308, None),
    )


def test_a_permanent_redirect_keeps_the_method(test_client, moved):
    response = test_client.post("/moved/here", data={"a": "1"})

    assert response.status_code == 308
    assert response.headers["Location"] == "/moved/there"


def test_a_moved_address_keeps_its_query_string(test_client, moved):
    response = test_client.get("/dataset/list?page=3")

    assert response.status_code == 301
    assert response.headers["Location"] == "/datasets/list?page=3"
    assert test_client.get("/developer/old").headers["Location"] == (
        "https://example.org/new"
    )


def test_an_address_without_its_slash_finds_its_row(test_client, moved):
    """Whoever answered it 404: dataset's /doi route, in a product with
    it, finds no dataset of that DOI."""
    response = test_client.get("/doi/10.5281/zenodo.1")
    if response.status_code == 308 and response.headers["Location"].endswith(
        "/doi/10.5281/zenodo.1/"
    ):
        # A product with dataset's /doi/<pid>/ route: the router adds the
        # slash first, and the row answers the address with it.
        response = test_client.get("/doi/10.5281/zenodo.1/")

    assert response.status_code == 308
    assert response.headers["Location"] == "/doi/10.5281/zenodo.2/"


def test_a_gone_address_answers_410(test_client, moved):
    page = test_client.get("/retired/page")
    api = test_client.get("/retired/page", headers={"Accept": "application/json"})

    assert page.status_code == 410
    assert "410" in page.get_data(as_text=True)
    assert (api.status_code, api.get_json()) == (410, {"error": "Gone", "code": "gone"})


def test_an_address_the_hub_answers_is_never_looked_up(test_client, moved):
    """/login is auth's: its row is never used."""
    assert test_client.get("/login").status_code == 200


def test_an_address_without_a_row_is_still_404(test_client, moved):
    assert test_client.get("/doi/10.5281/zenodo.3/").status_code == 404
