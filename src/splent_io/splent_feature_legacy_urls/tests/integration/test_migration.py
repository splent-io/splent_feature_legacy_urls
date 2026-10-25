"""legacy_urls0001_urls against the test database, down and up again."""

import importlib.util
from pathlib import Path

import pytest
import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations

from splent_framework.db import db
from splent_framework.fixtures.fixtures import _reset_db

VERSIONS = Path(__file__).resolve().parents[2] / "migrations" / "versions"


def _load(filename):
    spec = importlib.util.spec_from_file_location(
        f"{filename[:-3]}_under_test", VERSIONS / filename
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


MIGRATION = _load("legacy_urls0001_urls.py")


def _run(step):
    db.session.remove()
    with db.engine.connect() as connection:
        with Operations.context(MigrationContext.configure(connection)):
            getattr(MIGRATION, step)()
        connection.commit()


def _tables():
    return set(sa.inspect(db.engine).get_table_names())


def _insert(path):
    with db.engine.begin() as connection:
        connection.execute(
            sa.text(
                "INSERT INTO legacy_url (path, target, status, created_at, "
                "updated_at) VALUES (:path, '/new', 308, NOW(), NOW())"
            ),
            {"path": path},
        )


def test_the_addresses_come_and_go(test_app):
    assert len(MIGRATION.revision) <= 32
    assert MIGRATION.down_revision is None
    with test_app.app_context():
        _reset_db()
        try:
            _run("downgrade")
            assert "legacy_url" not in _tables()

            _run("upgrade")
            assert "legacy_url" in _tables()
            # The table the migration makes is the one the model writes.
            model = {c.name for c in db.metadata.tables["legacy_url"].columns}
            made = {c["name"] for c in sa.inspect(db.engine).get_columns("legacy_url")}
            assert made == model
            # Two paths byte for byte, one unique key.
            _insert("/Old")
            _insert("/old")
            with pytest.raises(sa.exc.IntegrityError):
                _insert("/old")

            _run("downgrade")
            assert "legacy_url" not in _tables()
        finally:
            _reset_db()
