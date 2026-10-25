"""Reading and writing the addresses: the lookup of a request, the
screen's search, and the rows an import writes."""

from sqlalchemy import func, or_, select

from splent_framework.repositories.BaseRepository import BaseRepository
from splent_io.splent_feature_legacy_urls.models import LegacyUrl, utcnow


def _like(text: str) -> str:
    """``text`` as a LIKE pattern that finds it anywhere, its own % and _
    taken as they are."""
    escaped = text.replace("\\", "\\\\").replace("%", r"\%").replace("_", r"\_")
    return f"%{escaped}%"


class LegacyUrlRepository(BaseRepository):
    def __init__(self):
        super().__init__(LegacyUrl)

    def by_paths(self, paths) -> dict[str, LegacyUrl]:
        """The rows of ``paths``, by path."""
        paths = list(dict.fromkeys(paths))
        if not paths:
            return {}
        rows = self.session.execute(
            select(LegacyUrl).where(LegacyUrl.path.in_(paths))
        ).scalars()
        return {row.path: row for row in rows}

    def moves(self) -> dict[str, str]:
        """Every redirect, path to target: what an import checks a chain
        against."""
        rows = self.session.execute(
            select(LegacyUrl.path, LegacyUrl.target).where(
                LegacyUrl.target.is_not(None)
            )
        ).all()
        return {path: target for path, target in rows}

    def search(self, text: str = "", status: int | None = None, page=1, per_page=50):
        """One page of the rows whose path or target holds ``text`` and
        that answer ``status``, by path, and how many there are in all."""
        clauses = []
        if text:
            pattern = _like(text)
            clauses.append(
                or_(
                    LegacyUrl.path.like(pattern, escape="\\"),
                    LegacyUrl.target.like(pattern, escape="\\"),
                )
            )
        if status is not None:
            clauses.append(LegacyUrl.status == status)
        total = self.session.execute(
            select(func.count(LegacyUrl.id)).where(*clauses)
        ).scalar()
        rows = (
            self.session.execute(
                select(LegacyUrl)
                .where(*clauses)
                .order_by(LegacyUrl.path)
                .limit(per_page)
                .offset((page - 1) * per_page)
            )
            .scalars()
            .all()
        )
        return rows, total

    def counts(self) -> dict[int, int]:
        """How many rows answer each status."""
        rows = self.session.execute(
            select(LegacyUrl.status, func.count()).group_by(LegacyUrl.status)
        ).all()
        return {status: number for status, number in rows}

    def write(self, added: list[dict], updated: list[tuple[LegacyUrl, dict]]) -> None:
        """Add the rows ``added`` and give the ones of ``updated`` their new
        values, in one transaction."""
        now = utcnow()
        for values in added:
            self.session.add(LegacyUrl(**values, created_at=now, updated_at=now))
        for row, values in updated:
            for key, value in values.items():
                setattr(row, key, value)
            row.updated_at = now
        self.session.commit()
