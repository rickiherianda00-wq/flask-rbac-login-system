from flask import Blueprint, render_template
from flask_login import login_required, current_user

from models import LoginHistory

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/dashboard")
@login_required
def dashboard():
    recent_logins = (
        LoginHistory.query
        .filter_by(username=current_user.username, success=True)
        .order_by(LoginHistory.timestamp.desc())
        .limit(5)
        .all()
    )

    return render_template(
        "dashboard.html",
        username=current_user.username,
        role=current_user.role,
        last_login_at=current_user.last_login_at,
        member_since=current_user.created_at,
        recent_logins=recent_logins,
    )
