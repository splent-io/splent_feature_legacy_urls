"""The import writes every row or none, and the lookup finds an address
byte for byte, with or without its last /."""

from flask import Response

from splent_framework.db import db
from splent_io.splent_feature_legacy_urls.models import LegacyUrl
from splent_io.splent_feature_legacy_urls.redirects import answer_moved
from splent_io.splent_feature_legacy_urls.services import LegacyUrlService


def _rows():
    db.session.rollback()
    return {row.path: (row.target, row.status, row.ref) for row in LegacyUrl.query}


def test_an_import_adds_updates_and_leaves_alone(in_app, addresses):
    addresses(
        ("/doi/10.1/a/", "/doi/10.1/b/", 308, "doi_mapping:1"),
        ("/old", None, 410, None),
    )

    result = LegacyUrlService().import_rows(
        [
            {
                "path": "/doi/10.1/a/",
                "target": "/doi/10.1/b/",
                "status": 308,
                "ref": "doi_mapping:1",
            },
            {"path": "/old", "target": "/new", "status": 301},
            {
                "path": "/hubfiles/raw/7/a.uvl",
                "target": "/hubfiles/raw/7/a~7.uvl",
                "status": 308,
                "ref": "hubfiles:7",
            },
        ]
    )

    assert result.written and result.refused == []
    assert (result.added, result.updated, result.unchanged) == (
        ["/hubfiles/raw/7/a.uvl"],
        ["/old"],
        ["/doi/10.1/a/"],
    )
    assert _rows() == {
        "/doi/10.1/a/": ("/doi/10.1/b/", 308, "doi_mapping:1"),
        "/old": ("/new", 301, None),
        "/hubfiles/raw/7/a.uvl": ("/hubfiles/raw/7/a~7.uvl", 308, "hubfiles:7"),
    }


def test_one_refused_row_and_nothing_is_written(in_app, addresses):
    result = LegacyUrlService().import_rows(
        [
            {"path": "/a", "target": "/b", "status": 308},
            {"path": "/c", "target": "/d", "status": 302},
            {"path": "/a", "target": "/e", "status": 308},
        ]
    )

    assert not result.written
    assert result.refused == [
        (2, "/c", "the status is not 301, 308 or 410"),
        (3, "/a", "the path is named twice"),
    ]
    assert _rows() == {}


def test_a_chain_that_leads_back_is_refused(in_app, addresses):
    addresses(("/b", "/c", 308, None))

    result = LegacyUrlService().import_rows(
        [
            {"path": "/a", "target": "/b", "status": 308},
            {"path": "/c", "target": "/a?x=1", "status": 308},
            {"path": "/d", "target": "/b", "status": 308},
        ]
    )

    assert {path: reason for _number, path, reason in result.refused} == {
        "/a": "its target leads back to it",
        "/c": "its target leads back to it",
        "/d": "its target runs into a loop",
    }
    assert not result.written and set(_rows()) == {"/b"}
    # A chain that ends somewhere is no cycle.
    assert (
        LegacyUrlService()
        .import_rows([{"path": "/d", "target": "/b", "status": 308}])
        .written
    )


def test_a_dry_run_writes_nothing(in_app, addresses):
    result = LegacyUrlService().import_rows(
        [{"path": "/a", "target": "/b", "status": 308}], dry_run=True
    )

    assert result.added == ["/a"] and not result.written
    assert _rows() == {}


def test_an_address_is_found_exactly_with_or_without_its_slash(in_app, addresses):
    addresses(("/doi/10.1/A/", "/doi/10.1/b/", 308, None), ("/x", "/y", 301, None))
    service = LegacyUrlService()

    assert service.answering("/doi/10.1/A/").target == "/doi/10.1/b/"
    assert service.answering("/doi/10.1/A").target == "/doi/10.1/b/"
    assert service.answering("/x/").target == "/y"
    # Byte for byte (utf8mb4_bin): another case is another address.
    assert service.answering("/doi/10.1/a/") is None
    assert service.answering("/") is None


def test_any_404_of_an_address_with_a_row_gets_its_answer(in_app, addresses):
    """Whoever made the 404, a route that matched nothing, one that found
    nothing, a handler: the lookup runs on the response."""
    addresses(("/old", "/new", 308, None))

    with in_app.test_request_context("/old?page=2"):
        moved = answer_moved(Response("not here", status=404))
        found = answer_moved(Response("here", status=200))
    with in_app.test_request_context("/other"):
        missing = answer_moved(Response("not here", status=404))

    assert (moved.status_code, moved.headers["Location"]) == (308, "/new?page=2")
    assert found.status_code == 200
    assert missing.status_code == 404
