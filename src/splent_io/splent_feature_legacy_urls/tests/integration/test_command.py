"""splent feature:legacy_urls import: a CSV or JSON file, every row or none."""

import json

from click.testing import CliRunner

from splent_framework.db import db
from splent_io.splent_feature_legacy_urls import commands
from splent_io.splent_feature_legacy_urls.models import LegacyUrl


def _paths():
    db.session.rollback()
    return sorted(row.path for row in LegacyUrl.query)


def test_a_csv_is_imported(in_app, addresses, tmp_path):
    source = tmp_path / "addresses.csv"
    source.write_text(
        "path,target,status,ref\n/a/,/b/,308,doi_mapping:1\n/gone,,410,\n",
        encoding="utf-8",
    )

    result = CliRunner().invoke(commands.import_urls, [str(source)])

    assert result.exit_code == 0, result.output
    assert "2 row(s) imported: 2 added, 0 updated, 0 unchanged." in result.output
    assert _paths() == ["/a/", "/gone"]


def test_a_json_file_dry_run_writes_nothing(in_app, addresses, tmp_path):
    source = tmp_path / "addresses.json"
    source.write_text(
        json.dumps([{"path": "/a", "target": "/b", "status": 301, "ref": None}])
    )

    result = CliRunner().invoke(commands.import_urls, [str(source), "--dry-run"])

    assert result.exit_code == 0, result.output
    assert "1 row(s) checked: 1 added" in result.output
    assert _paths() == []


def test_a_refused_row_imports_nothing_and_says_why(in_app, addresses, tmp_path):
    source = tmp_path / "addresses.csv"
    source.write_text("path,target,status,ref\n/a,/b,308,\nb,/c,308,\n")

    result = CliRunner().invoke(commands.import_urls, [str(source)])

    assert result.exit_code == 1
    assert "row 2 (b): the path does not start with one /" in result.output
    assert "1 of 2 row(s) refused, so nothing was imported" in result.output
    assert _paths() == []


def test_a_file_of_another_kind_is_refused(in_app, addresses, tmp_path):
    source = tmp_path / "addresses.txt"
    source.write_text("/a /b\n")

    assert CliRunner().invoke(commands.import_urls, [str(source)]).exit_code == 2
