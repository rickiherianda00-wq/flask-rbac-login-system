from datetime import timedelta

from flask import (
    Blueprint, render_template, request, redirect,
    url_for, flash, current_app, session
)
from flask_login import login_user, logout_user, login_required, current_user

from extensions import db, limiter
from models import User, LoginHistory, log_audit, utc_now

auth_bp = Blueprint("auth", __name__)


# ==================================
# Helper internal
# ==================================

def _record_login_attempt(username, success, ip_address):
    entry = LoginHistory(username=username, success=success, ip_address=ip_address)
    db.session.add(entry)
    db.session.commit()


def _is_locked_out(username):
    """Cek apakah username sedang terkunci akibat terlalu banyak gagal login
    berturut-turut dalam jendela waktu tertentu (anti brute-force).
    Memanfaatkan tabel LoginHistory yang sama dengan yang dipakai audit trail,
    jadi tidak perlu kolom/tabel tambahan khusus untuk lockout.
    """
    window_start = utc_now() - timedelta(
        minutes=current_app.config["LOCKOUT_WINDOW_MINUTES"]
    )

    recent_attempts = (
        LoginHistory.query
        .filter(LoginHistory.username == username, LoginHistory.timestamp >= window_start)
        .order_by(LoginHistory.timestamp.desc())
        .all()
    )

    consecutive_failed = 0
    for attempt in recent_attempts:
        if not attempt.success:
            consecutive_failed += 1
        else:
            break

    return consecutive_failed >= current_app.config["MAX_FAILED_LOGIN_ATTEMPTS"]


# ==================================
# Home
# ==================================

@auth_bp.route("/")
def home():
    return redirect(url_for("auth.login"))


# ==================================
# Registrasi
# ==================================

@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        error = None

        if not username or not password or not confirm_password:
            error = "Semua kolom wajib diisi."
        elif len(username) < 3:
            error = "Username minimal 3 karakter."
        elif User.query.filter_by(username=username).first() is not None:
            error = "Username sudah digunakan, silakan pilih username lain."
        elif len(password) < 6:
            error = "Password minimal 6 karakter."
        elif password != confirm_password:
            error = "Password dan konfirmasi password tidak sama."

        if error:
            return render_template("register.html", error=error, username=username)

        new_user = User(username=username, role="user")
        new_user.set_password(password)
        db.session.add(new_user)
        db.session.commit()

        log_audit(
            actor_username=username,
            action="REGISTER",
            target_username=username,
            detail="Pendaftaran akun baru dengan role default 'user'",
        )

        flash("Registrasi berhasil! Silakan login dengan akun barumu.", "success")
        return redirect(url_for("auth.login"))

    return render_template("register.html", error=None, username="")


# ==================================
# Login
# ==================================

@auth_bp.route("/login", methods=["GET", "POST"])
@limiter.limit("10 per minute")
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        remember = request.form.get("remember") == "on"
        ip_address = request.remote_addr

        if _is_locked_out(username):
            error = (
                f"Terlalu banyak percobaan gagal untuk akun ini. "
                f"Silakan coba lagi dalam {current_app.config['LOCKOUT_WINDOW_MINUTES']} menit."
            )
            return render_template("login.html", error=error, username=username)

        user = User.query.filter_by(username=username).first()
        error = None

        if user is None:
            error = "Username tidak ditemukan."
        elif user.is_suspended:
            error = "Akun ini telah dinonaktifkan oleh admin."
        elif not user.check_password(password):
            error = "Password yang dimasukkan salah."

        if error:
            _record_login_attempt(username, success=False, ip_address=ip_address)
            log_audit(actor_username=username, action="LOGIN_FAILED", detail=error)
            return render_template("login.html", error=error, username=username)

        user.last_login_at = utc_now()
        db.session.commit()

        _record_login_attempt(username, success=True, ip_address=ip_address)
        log_audit(actor_username=username, action="LOGIN_SUCCESS")

        login_user(user, remember=remember)
        session.permanent = True
        session["last_activity"] = utc_now().isoformat()

        flash(f"Selamat datang kembali, {username}!", "success")
        return redirect(url_for("dashboard.dashboard"))

    return render_template("login.html", error=None, username="")


# ==================================
# Logout
# ==================================

@auth_bp.route("/logout")
@login_required
def logout():
    log_audit(actor_username=current_user.username, action="LOGOUT")
    logout_user()
    session.clear()
    flash("Kamu berhasil logout. Sampai jumpa lagi!", "success")
    return redirect(url_for("auth.login"))
