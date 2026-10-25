"""LegacyUrlService: the address a request asks for, and the import.

The import takes rows of path, target, status and ref, from a file (CSV
or JSON, read_rows) or from a migration, checks each, and writes them all
or none: one row that is refused, with its reason, and nothing changes. A
row of a path already there replaces it.

A row is refused when:

- its path does not start with one "/", holds a query string ("?"), a
  fragment ("#") or a control character, or is longer than 512;
- its status is not 301, 308 or 410;
- a redirect has no target, or one that is neither a path of the hub
  ("/...") nor an http or https address, or one that is its own path; a
  410 has a target;
- the file names its path twice;
- its target leads, through the other redirects, back to its path, or
  into a loop of others.
"""

import csv
import io
import json
from dataclasses import dataclass, field

from splent_framework.services.BaseService import BaseService
from splent_io.splent_feature_legacy_urls.models import (
    GONE,
    PATH_LENGTH,
    REF_LENGTH,
    STATUSES,
    TARGET_LENGTH,
)
from splent_io.splent_feature_legacy_urls.repositories import LegacyUrlRepository

#: The columns of a row, as a file names them.
COLUMNS = ("path", "target", "status", "ref")


@dataclass
class ImportResult:
    """What an import did, or would do: the paths it adds, updates and
    leaves as they were, and the rows it refuses, each as (number, path,
    reason), the number counted from 1 in the order of the rows."""

    added: list[str] = field(default_factory=list)
    updated: list[str] = field(default_factory=list)
    unchanged: list[str] = field(default_factory=list)
    refused: list[tuple[int, str, str]] = field(default_factory=list)
    written: bool = False


def _has_control(text: str) -> bool:
    return any(ord(char) < 32 or ord(char) == 127 for char in text)


def _local(target: str) -> str | None:
    """The path of a target of the hub, without its query string; None for
    an address elsewhere."""
    if target.startswith("/") and not target.startswith("//"):
        return target.split("?", 1)[0].split("#", 1)[0]
    return None


def clean(row) -> tuple[dict | None, str | None]:
    """A row as the table holds it, or None and why it is refused."""
    if not isinstance(row, dict):
        return None, "not a row of path, target, status and ref"
    unknown = sorted(set(row) - set(COLUMNS))
    if unknown:
        return None, f"columns it does not take: {', '.join(unknown)}"
    path = row.get("path")
    path = path if isinstance(path, str) else ""
    if not path.startswith("/") or path.startswith("//"):
        return None, "the path does not start with one /"
    if "?" in path or "#" in path or _has_control(path):
        return None, "the path holds a query string, a fragment or a control character"
    if len(path) > PATH_LENGTH:
        return None, f"the path is longer than {PATH_LENGTH}"
    try:
        status = int(str(row.get("status")).strip())
    except ValueError:
        status = None
    if status not in STATUSES:
        return None, "the status is not 301, 308 or 410"
    target = row.get("target")
    target = target.strip() if isinstance(target, str) else target
    if status == GONE:
        if target not in (None, ""):
            return None, "a 410 has no target"
        target = None
    else:
        if not isinstance(target, str) or not target:
            return None, "a redirect needs a target"
        if not (
            _local(target) is not None or target.startswith(("http://", "https://"))
        ):
            return (
                None,
                "the target is neither a path of the hub nor an http(s) address",
            )
        if _has_control(target) or len(target) > TARGET_LENGTH:
            return (
                None,
                f"the target holds a control character or is longer than {TARGET_LENGTH}",
            )
        if _local(target) == path:
            return None, "the target is its own path"
    ref = row.get("ref")
    ref = str(ref).strip() if ref not in (None, "") else None
    if ref is not None and (len(ref) > REF_LENGTH or _has_control(ref)):
        return None, f"the ref holds a control character or is longer than {REF_LENGTH}"
    return {"path": path, "target": target, "status": status, "ref": ref}, None


def read_rows(text: str, kind: str) -> list[dict]:
    """The rows of a file: ``kind`` "csv", with a header that names the
    columns (path, target, status, ref), or "json", a list of objects with
    those keys. ValueError for a file of neither shape."""
    if kind == "json":
        data = json.loads(text)
        if not isinstance(data, list):
            raise ValueError("A JSON file of addresses is a list of objects.")
        return data
    if kind == "csv":
        reader = csv.DictReader(io.StringIO(text))
        if not reader.fieldnames or "path" not in reader.fieldnames:
            raise ValueError(
                "A CSV file of addresses starts with a header: path,target,status,ref."
            )
        return [
            {key: value for key, value in row.items() if key is not None}
            for row in reader
        ]
    raise ValueError(f"Not a kind of file the import reads: {kind}")


def _loops(rows: list[dict], moves: dict[str, str]) -> dict[str, str]:
    """The paths of ``rows`` whose redirect never ends, through ``moves``
    (every redirect once the rows are in, path to target), and why: it
    leads back to itself, or into a loop of others."""
    found = {}
    for row in rows:
        if row["target"] is None:
            continue
        seen, step = [row["path"]], _local(row["target"])
        while step is not None and step in moves:
            if step == row["path"]:
                found[row["path"]] = "its target leads back to it"
                break
            if step in seen:
                found[row["path"]] = "its target runs into a loop"
                break
            seen.append(step)
            step = _local(moves[step])
    return found


class LegacyUrlService(BaseService):
    def __init__(self):
        super().__init__(LegacyUrlRepository())

    def answering(self, path: str):
        """The row that answers ``path``: its own, else the one of the same
        path with or without its last "/"; None when there is neither."""
        other = path[:-1] if path.endswith("/") and len(path) > 1 else path + "/"
        found = self.repository.by_paths([path, other])
        return found.get(path) or found.get(other)

    def search(self, text="", status=None, page=1, per_page=50):
        return self.repository.search(text, status, page, per_page)

    def counts(self) -> dict[int, int]:
        return self.repository.counts()

    def import_rows(self, rows, dry_run: bool = False) -> ImportResult:
        """Check every row of ``rows`` and write them all, or none when one
        is refused (see the module). ``dry_run`` checks and writes nothing."""
        result = ImportResult()
        cleaned, seen = [], set()
        for number, row in enumerate(rows, 1):
            values, reason = clean(row)
            path = row.get("path") if isinstance(row, dict) else None
            if values is not None and values["path"] in seen:
                values, reason = None, "the path is named twice"
            if values is None:
                result.refused.append((number, str(path or ""), reason))
                continue
            seen.add(values["path"])
            cleaned.append((number, values))

        moves = self.repository.moves()
        for _number, values in cleaned:
            if values["target"] is None:
                moves.pop(values["path"], None)
            else:
                moves[values["path"]] = values["target"]
        looping = _loops([values for _n, values in cleaned], moves)
        for number, values in cleaned:
            if values["path"] in looping:
                result.refused.append((number, values["path"], looping[values["path"]]))
        result.refused.sort()

        existing = self.repository.by_paths(values["path"] for _n, values in cleaned)
        added, updated = [], []
        for _number, values in cleaned:
            if values["path"] in looping:
                continue
            row = existing.get(values["path"])
            if row is None:
                added.append(values)
                result.added.append(values["path"])
            elif row.as_row() == values:
                result.unchanged.append(values["path"])
            else:
                updated.append((row, values))
                result.updated.append(values["path"])
        if result.refused or dry_run:
            self.repository.session.rollback()
            return result
        self.repository.write(added, updated)
        result.written = True
        return result


#: The kinds of file the import reads, by their extension.
IMPORT_KINDS = ("csv", "json")
