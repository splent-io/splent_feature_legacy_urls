"""
CLI commands contributed by splent_feature_legacy_urls.

These commands are auto-discovered by the framework and exposed in the
SPLENT CLI under the ``feature:legacy_urls`` group.

Usage::

    splent feature:legacy_urls hello
"""

import click


@click.command("hello")
def hello():
    """An example command. Replace it with your own."""
    click.echo("  Hello from splent_feature_legacy_urls!")


cli_commands = [hello]
