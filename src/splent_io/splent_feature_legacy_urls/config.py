"""legacy_urls feature configuration.

The feature reads no setting: what each old address answers is its row's.

To regenerate from source code: splent feature:inject-config splent_feature_legacy_urls
"""


def inject_config(app):
    """Nothing to read."""
