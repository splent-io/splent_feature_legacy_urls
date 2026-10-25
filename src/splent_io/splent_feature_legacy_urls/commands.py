"""CLI commands contributed by splent_feature_legacy_urls.

Exposed under the ``feature:legacy_urls`` group::

    splent feature:legacy_urls import addresses.csv
    splent feature:legacy_urls import addresses.json --dry-run

``import`` reads rows of path, target, status and ref from a CSV file with
that header, or a JSON file that is a list of objects with those keys, and
writes them all, or none when one is refused, listing each refused row
with its reason. A row of a path already there replaces it. ``-`` reads a
CSV from the standard input.
"""

import sys
from pathlib import Path

import click

from splent_io.splent_feature_legacy_urls.services import (
    IMPORT_KINDS,
    LegacyUrlService,
    read_rows,
)

#: Refused rows the command lists before it says how many more there are.
SHOWN = 20


@click.command("import")
@click.argument("source")
@click.option(
    "--dry-run", is_flag=True, help="Check the rows and say what would change."
)
def import_urls(source, dry_run):
    """Import the old addresses of a file: path, target, status and ref.

    SOURCE is a .csv file with that header or a .json file that is a list
    of objects with those keys, or - for a CSV on the standard input. The
    status is 301 or 308, a permanent redirect to the target, or 410, gone,
    with no target. Every row is checked before any is written: one that
    is refused and nothing changes.
    """
    if source == "-":
        text, kind = sys.stdin.read(), "csv"
    else:
        path = Path(source)
        kind = path.suffix.lstrip(".").lower()
        if kind not in IMPORT_KINDS:
            raise click.BadParameter(
                "a .csv or a .json file, or - for a CSV on the standard input",
                param_hint="SOURCE",
            )
        try:
            text = path.read_text(encoding="utf-8")
        except OSError as error:
            raise click.ClickException(f"{source} cannot be read: {error}")
    try:
        rows = read_rows(text, kind)
    except ValueError as error:
        raise click.ClickException(str(error))

    result = LegacyUrlService().import_rows(rows, dry_run=dry_run)
    summary = (
        f"{len(result.added)} added, {len(result.updated)} updated, "
        f"{len(result.unchanged)} unchanged"
    )
    if result.refused:
        for number, path, reason in result.refused[:SHOWN]:
            click.echo(f"  row {number} ({path or 'no path'}): {reason}")
        if len(result.refused) > SHOWN:
            click.echo(f"  ... and {len(result.refused) - SHOWN} more")
        raise click.ClickException(
            f"{len(result.refused)} of {len(rows)} row(s) refused, so nothing "
            f"was imported ({summary} otherwise)."
        )
    if dry_run:
        click.echo(f"  {len(rows)} row(s) checked: {summary}. Nothing written.")
        return
    click.secho(f"  {len(rows)} row(s) imported: {summary}.", fg="green")


cli_commands = [import_urls]
