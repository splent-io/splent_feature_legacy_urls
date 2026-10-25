from flask_babel import lazy_gettext as _l
from flask_wtf import FlaskForm
from wtforms import SelectField, StringField
from wtforms.validators import Optional


class LegacyUrlFilterForm(FlaskForm):
    """What the screen narrows the addresses to, from the query string. A
    GET that changes nothing, so it needs no CSRF token."""

    class Meta:
        csrf = False

    q = StringField(_l("Path or target"), validators=[Optional()])
    status = SelectField(
        _l("Answer"),
        choices=[
            ("", _l("Any")),
            ("301", "301"),
            ("308", "308"),
            ("410", "410"),
        ],
        default="",
        validators=[Optional()],
    )
