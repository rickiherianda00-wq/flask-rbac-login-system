from flask import (
    Blueprint, render_template, request, redirect,
    url_for, flash, current_app
)
from flask_login import current_user

from extensions import db
from models import User, AuditLog, ROLE_CHOICES, log_audit
from utils.decorators import role_required

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


# ==================================
# Daftar & kelola user (search, filter role, pagination)
# ==================================

@admin_bp.route("/")
@role_required("admin")
def admin_home():
    search_query = request.args.get("q", "").strip()
    role_filter = request.args.get("role", "").strip()
    page = request.args.get("page", 1, type=int)

    query = User.query

    if search_query:
        query = query.filter(User.username.ilike(f"%{search_query}%"))

    if role_filter in ROLE_CHOICES:
        query = query.filter_by(role=role_filter)

    query = query.order_by(User.created_at.desc())

    pagination = query.paginate(
        page=page,
        per_page=current_app.config["USERS_PER_PAGE"],
        error_out=False,
    )

    return render_template(
        "admin.html",
        username=current_user.username,
        users=pagination.items,
        pagination=pagination,
        search_query=search_query,
        role_filter=role_filter,
        role_choices=ROLE_CHOICES,
        total_users=User.query.count(),
        total_admins=User.query.filter_by(role="admin").count(),
        total_suspended=User.query.filter_by(is_suspended=True).count(),
    )


# ==================================
# Ubah role user
# ==================================

@admin_bp.route("/user/<int:user_id>/role", methods=["POST"])
@role_required("admin")
def change_role(user_id):
    target = User.query.get_or_404(user_id)
    new_role = request.form.get("role")

    if new_role not in ROLE_CHOICES:
        flash("Role tidak valid.", "error")
        return redirect(url_for("admin.admin_home"))

    if target.username == current_user.username and new_role != "admin":
        flash("Kamu tidak bisa menurunkan role akunmu sendiri.", "error")
        return redirect(url_for("admin.admin_home"))

    if target.role == new_role:
        return redirect(url_for("admin.admin_home"))

    old_role = target.role
    target.role = new_role
    db.session.commit()

    log_audit(
        actor_username=current_user.username,
        action="ROLE_CHANGE",
        target_username=target.username,
        detail=f"Role diubah dari '{old_role}' menjadi '{new_role}'",
    )

    flash(f"Role {target.username} berhasil diubah menjadi {new_role}.", "success")
    return redirect(url_for("admin.admin_home"))


# ==================================
# Suspend / aktifkan kembali user
# ==================================

@admin_bp.route("/user/<int:user_id>/toggle-status", methods=["POST"])
@role_required("admin")
def toggle_status(user_id):
    target = User.query.get_or_404(user_id)

    if target.username == current_user.username:
        flash("Kamu tidak bisa menonaktifkan akunmu sendiri.", "error")
        return redirect(url_for("admin.admin_home"))

    target.is_suspended = not target.is_suspended
    db.session.commit()

    action = "SUSPEND_USER" if target.is_suspended else "ACTIVATE_USER"
    log_audit(actor_username=current_user.username, action=action, target_username=target.username)

    status_text = "dinonaktifkan" if target.is_suspended else "diaktifkan kembali"
    flash(f"Akun {target.username} berhasil {status_text}.", "success")
    return redirect(url_for("admin.admin_home"))


# ==================================
# Audit log (riwayat semua aksi penting di sistem)
# ==================================

@admin_bp.route("/audit-log")
@role_required("admin")
def audit_log():
    page = request.args.get("page", 1, type=int)

    pagination = (
        AuditLog.query
        .order_by(AuditLog.timestamp.desc())
        .paginate(page=page, per_page=current_app.config["AUDIT_LOG_PER_PAGE"], error_out=False)
    )

    return render_template(
        "audit_log.html",
        username=current_user.username,
        logs=pagination.items,
        pagination=pagination,
    )
