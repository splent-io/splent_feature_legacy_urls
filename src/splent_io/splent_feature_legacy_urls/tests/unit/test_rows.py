"""What a row of the import may say, and the files it comes in."""

import pytest

from splent_io.splent_feature_legacy_urls.services import clean, read_rows


def test_a_redirect_and_a_gone_address():
    assert clean(
        {"path": "/doi/10.1/old/", "target": "/doi/10.1/new/", "status": "308"}
    ) == (
        {
            "path": "/doi/10.1/old/",
            "target": "/doi/10.1/new/",
            "status": 308,
            "ref": None,
        },
        None,
    )
    assert clean({"path": "/old", "target": "", "status": 410, "ref": "x:1"}) == (
        {"path": "/old", "target": None, "status": 410, "ref": "x:1"},
        None,
    )
    # An address elsewhere is a target too.
    assert (
        clean({"path": "/old", "target": "https://example.org/new", "status": 301})[1]
        is None
    )


@pytest.mark.parametrize(
    "row, reason",
    [
        ({"path": "old", "target": "/new", "status": 308}, "start with one /"),
        ({"path": "//old", "target": "/new", "status": 308}, "start with one /"),
        ({"path": "/old?a=1", "target": "/new", "status": 308}, "query string"),
        ({"path": "/old#top", "target": "/new", "status": 308}, "query string"),
        ({"path": "/o\nld", "target": "/new", "status": 308}, "control character"),
        ({"path": "/" + "a" * 512, "target": "/new", "status": 308}, "longer than 512"),
        ({"path": "/old", "target": "/new", "status": 302}, "301, 308 or 410"),
        ({"path": "/old", "target": "/new", "status": "x"}, "301, 308 or 410"),
        ({"path": "/old", "target": "/new"}, "301, 308 or 410"),
        ({"path": "/old", "status": 308}, "needs a target"),
        ({"path": "/old", "target": "new", "status": 308}, "neither a path"),
        ({"path": "/old", "target": "//evil.org/x", "status": 308}, "neither a path"),
        ({"path": "/old", "target": "javascript:x", "status": 301}, "neither a path"),
        ({"path": "/old", "target": "/old?a=1", "status": 308}, "its own path"),
        ({"path": "/old", "target": "/new", "status": 410}, "has no target"),
        ({"path": "/old", "status": 410, "kind": "doi"}, "columns it does not take"),
        ("/old", "not a row"),
    ],
)
def test_a_row_is_refused_with_its_reason(row, reason):
    values, why = clean(row)
    assert values is None
    assert reason in why


def test_a_csv_names_its_columns():
    rows = read_rows(
        "path,target,status,ref\n/old/,/new/,308,doi_mapping:1\n/gone,,410,\n", "csv"
    )
    assert rows == [
        {"path": "/old/", "target": "/new/", "status": "308", "ref": "doi_mapping:1"},
        {"path": "/gone", "target": "", "status": "410", "ref": ""},
    ]
    with pytest.raises(ValueError, match="header"):
        read_rows("/old/,/new/,308\n", "csv")


def test_a_json_file_is_a_list_of_objects():
    assert read_rows('[{"path": "/old", "status": 410}]', "json") == [
        {"path": "/old", "status": 410}
    ]
    with pytest.raises(ValueError, match="list of objects"):
        read_rows('{"path": "/old"}', "json")
