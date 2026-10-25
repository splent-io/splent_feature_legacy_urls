"""The addresses a hub used to answer (CO-2)

``legacy_url`` holds one row per address a hub answered before and
answers otherwise now: its path, percent-decoded and without the query
string, compared byte for byte (utf8mb4_bin) and unique; what it answers,
301 or 308 to its target, or 410; and what the row stands for where it
came from (ref). See models.py. Nothing kept them before, so there is
nothing to carry over.

THE DOWNGRADE drops the table: those addresses answer 404 again.

Revision ID: legacy_urls0001_urls
Revises:
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import mysql

revision = "legacy_urls0001_urls"
down_revision = None
branch_labels = None
depends_on = None

TABLE = "legacy_url"

PATH_TYPE = sa.String(512).with_variant(
    mysql.VARCHAR(512, charset="utf8mb4", collation="utf8mb4_bin"), "mysql", "mariadb"
)


def upgrade():
    op.create_table(
        TABLE,
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("path", PATH_TYPE, nullable=False),
        sa.Column("target", sa.String(1024), nullable=True),
        sa.Column("status", sa.SmallInteger(), nullable=False),
        sa.Column("ref", sa.String(255), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("path", name="uq_legacy_url_path"),
    )


def downgrade():
    op.drop_table(TABLE)
