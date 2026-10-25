"""The screen of the old addresses, for administrators: every row, by
path, narrowed by a text in its path or target and by what it answers.

Read only. Rows come in through the import (splent feature:legacy_urls
import), which checks them all before it writes any.
"""

from flask import current_app, render_template, request, url_for
from splent_framework.decorators.decorators import role_required

from splent_io.splent_feature_legacy_urls import legacy_urls_bp
from splent_io.splent_feature_legacy_urls.forms import LegacyUrlFilterForm
from splent_io.splent_feature_legacy_urls.services import LegacyUrlService

#: Who may read them: the same administrators as the accounts screen.
ADMIN_ROLES = ("admin",)

#: Rows a page shows.
PER_PAGE = 50


def _panel_url():
    return (
        url_for("admin.dashboard")
        if "admin.dashboard" in current_app.view_functions
        else None
    )


@legacy_urls_bp.route("/admin/legacy-urls", methods=["GET"])
@role_required(*ADMIN_ROLES)
def admin_urls():
    form = LegacyUrlFilterForm(request.args)
    text, status = "", None
    if form.validate():
        text = (form.q.data or "").strip()
        status = int(form.status.data) if form.status.data else None
    page = max(request.args.get("page", 1, type=int) or 1, 1)
    service = LegacyUrlService()
    rows, total = service.search(text, status, page, PER_PAGE)
    pages = max((total + PER_PAGE - 1) // PER_PAGE, 1)
    args = {
        key: value for key, value in request.args.items() if key != "page" and value
    }
    return render_template(
        "legacy_urls/admin/urls.html",
        form=form,
        rows=rows,
        total=total,
        counts=service.counts(),
        page=page,
        pages=pages,
        previous_url=(
            url_for("legacy_urls.admin_urls", page=page - 1, **args)
            if page > 1
            else None
        ),
        next_url=(
            url_for("legacy_urls.admin_urls", page=page + 1, **args)
            if page < pages
            else None
        ),
        panel_url=_panel_url(),
    )
