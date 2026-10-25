"""What an address the hub used to answer gets: its row's answer, in place
of the 404 the hub would give it.

The framework has no hook that runs before a 404. Its error handler is
the one theme replaces from its own init_feature, so a handler of this
feature would win or lose by the order the features load in; and a
catch-all route would lose to every route with a fixed start (an old DOI
under /doi/<path:doi>/ is dataset's route, which answers it 404) and
would turn the 405 of a known address into this feature's 404. So the
lookup runs after the request instead (answer_moved, an after_request
of the app): only on a response that is a 404, whoever made it, a route
that matched nothing, a route that found nothing, or a handler of the
product's. Any other response goes out as it was, with no query: a route
of the hub always wins, and an address it answers is never looked up.
"""

from flask import current_app, jsonify, redirect, render_template, request
from sqlalchemy.exc import SQLAlchemyError
from werkzeug.exceptions import Gone

from splent_framework.db import db

NOT_FOUND = 404


def _wants_json() -> bool:
    if request.is_json:
        return True
    accept = request.accept_mimetypes
    return accept["application/json"] > accept["text/html"]


def gone_response(row):
    """The 410 of an address that is gone: the product's page for it
    (410.html, or errors/410.html a theme ships), else this feature's, JSON
    for a client that asks for it, and the plain one if no page can be
    drawn."""
    if _wants_json():
        return jsonify({"error": "Gone", "code": "gone"}), Gone.code
    try:
        page = render_template(
            ["410.html", "errors/410.html", "legacy_urls/gone.html"], legacy=row
        )
    except Exception:
        current_app.logger.exception("The page of a gone address could not be drawn")
        return Gone().get_response()
    return page, Gone.code


def moved_response(row):
    """The answer of ``row`` to this request: a redirect to its target, with
    the request's query string when the target has none, or a 410. None
    when the target is this very address, which would never end."""
    if row.is_gone:
        return gone_response(row)
    location = row.target
    if location.split("?", 1)[0] == request.path:
        return None
    if request.query_string and "?" not in location:
        location = f"{location}?{request.query_string.decode('latin-1')}"
    return redirect(location, code=row.status)


def answer_moved(response):
    """after_request: a 404 for an address that has a row gets the row's
    answer instead. Without the table (a database the migration has not
    reached), the 404 stays."""
    if response.status_code != NOT_FOUND:
        return response
    from splent_io.splent_feature_legacy_urls.services import LegacyUrlService

    try:
        row = LegacyUrlService().answering(request.path)
    except SQLAlchemyError:
        db.session.rollback()
        current_app.logger.warning(
            "legacy_urls: the addresses could not be read; run db:upgrade"
        )
        return response
    if row is None:
        return response
    moved = moved_response(row)
    return response if moved is None else current_app.make_response(moved)
