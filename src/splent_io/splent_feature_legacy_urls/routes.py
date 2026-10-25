from flask import render_template
from splent_io.splent_feature_legacy_urls import legacy_urls_bp


@legacy_urls_bp.route("/legacy_urls", methods=["GET"])
def index():
    return render_template("legacy_urls/index.html")
