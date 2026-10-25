from splent_framework.fixtures.fixtures import *  # noqa: F401,F403
import pytest

from splent_framework.db import db


@pytest.fixture
def addresses(test_client, test_app):
    """An import that fills the table, each in an app context of its own.
    test_client starts every test on an empty database."""
    from splent_io.splent_feature_legacy_urls.services import LegacyUrlService

    def _import(*rows):
        with test_app.app_context():
            result = LegacyUrlService().import_rows(
                [
                    {"path": path, "target": target, "status": status, "ref": ref}
                    for path, target, status, ref in rows
                ]
            )
            assert result.written, result.refused
            return result

    return _import


@pytest.fixture
def in_app(test_client, test_app):
    """A test that reads and writes the table in an app context."""
    with test_app.app_context():
        yield test_app
        db.session.rollback()
