from flask import Blueprint, render_template
from flask_login import current_user

from utils.decorators import role_required

content_bp = Blueprint("content", __name__)


@content_bp.route("/editor")
@role_required("admin", "editor")
def editor():
    return render_template("editor.html", username=current_user.username, role=current_user.role)
