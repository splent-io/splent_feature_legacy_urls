"""Alembic migration environment for splent_feature_legacy_urls."""

from splent_io.splent_feature_legacy_urls import models  # noqa: F401
from splent_framework.migrations.feature_env import run_feature_migrations

FEATURE_NAME = "splent_feature_legacy_urls"
FEATURE_TABLES = {"legacy_url"}

run_feature_migrations(FEATURE_NAME, FEATURE_TABLES)
