from flask_wtf import FlaskForm
from wtforms import SubmitField


class SplentFeatureLegacyUrlsForm(FlaskForm):
    submit = SubmitField("Save splent_feature_legacy_urls")
