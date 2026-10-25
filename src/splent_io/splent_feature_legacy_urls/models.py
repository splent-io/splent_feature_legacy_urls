"""The addresses a hub used to answer, and what they answer now.

``legacy_url`` holds one row per address (``path``, as a route reads it:
percent-decoded, without the query string), what it answers (``status``:
301 or 308, a permanent redirect to ``target``, or 410, gone), and what
the row stands for where it came from (``ref``, as ``doi_mapping:12``).
The path is compared byte for byte (utf8mb4_bin), as a URL is, and is
unique. Rows come in through the import (services.LegacyUrlService), from
a file or a migration.

They answer only an address nothing else answers: a request the hub
would answer 404 (redirects.py). A route of the hub always wins.
"""

from datetime import datetime, timezone

from sqlalchemy.dialects import mysql

from splent_framework.db import db

TABLE = "legacy_url"

#: A permanent redirect that a client may follow with another method.
MOVED_PERMANENTLY = 301
#: A permanent redirect that keeps the method and the body.
PERMANENT_REDIRECT = 308
#: Gone, and not coming back.
GONE = 410
#: What a row may answer.
STATUSES = (MOVED_PERMANENTLY, PERMANENT_REDIRECT, GONE)
REDIRECTS = (MOVED_PERMANENTLY, PERMANENT_REDIRECT)

#: The longest path and target a row holds, and its ref.
PATH_LENGTH = 512
TARGET_LENGTH = 1024
REF_LENGTH = 255

# utf8mb4_bin on MariaDB and MySQL, so the unique key and the lookup
# compare a path byte for byte, whatever collation the table was created
# with. SQLite compares bytes anyway.
PathType = db.String(PATH_LENGTH).with_variant(
    mysql.VARCHAR(PATH_LENGTH, charset="utf8mb4", collation="utf8mb4_bin"),
    "mysql",
    "mariadb",
)


def utcnow() -> datetime:
    """Now, in UTC, without the zone, the way every DateTime column here
    stores it."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class LegacyUrl(db.Model):
    """An address the hub used to answer. See the module."""

    __tablename__ = TABLE
    __table_args__ = (db.UniqueConstraint("path", name="uq_legacy_url_path"),)

    id = db.Column(db.Integer, primary_key=True)
    path = db.Column(PathType, nullable=False)
    # None for a 410.
    target = db.Column(db.String(TARGET_LENGTH), nullable=True)
    status = db.Column(db.SmallInteger, nullable=False)
    ref = db.Column(db.String(REF_LENGTH), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    @property
    def is_gone(self) -> bool:
        return self.status == GONE

    def as_row(self) -> dict:
        """The row as the import reads it."""
        return {
            "path": self.path,
            "target": self.target,
            "status": self.status,
            "ref": self.ref,
        }

    def __repr__(self):
        return f"<LegacyUrl {self.status} {self.path}>"
