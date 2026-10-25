from flask_babel import lazy_gettext as _l
from splent_framework.blueprints.base_blueprint import create_blueprint
from splent_framework.services.service_locator import register_service

from splent_io.splent_feature_legacy_urls.services import LegacyUrlService

legacy_urls_bp = create_blueprint(__name__)


def init_feature(app):
    from splent_io.splent_feature_legacy_urls.redirects import answer_moved

    register_service(app, "LegacyUrlService", LegacyUrlService)
    # Every 404 of the app, whoever made it, is looked up (redirects.py).
    app.after_request(answer_moved)
    _register_menu()


def _register_menu():
    """The screen of the old addresses, in the Administration section.

    No roles: the entry takes the ones role_required asks for on the page,
    so only administrators see it.
    """
    from splent_framework.nav.menu_registry import register_menu_item

    register_menu_item(
        "legacy_urls",
        _l("Old addresses"),
        endpoint="legacy_urls.admin_urls",
        icon="corner-up-right",
        section="admin",
        order=96,
        match="legacy_urls.admin_",
    )


def inject_context_vars(app):
    return {}
