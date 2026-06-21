from datetime import datetime, timezone

from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

from extensions import db

ROLE_CHOICES = ("admin", "editor", "user")


def utc_now():
    """Pengganti datetime.utcnow() yang sudah deprecated sejak Python 3.12.
    Tetap mengembalikan datetime naive (tanpa info zona waktu) berbasis UTC,
    supaya konsisten dengan kolom DateTime SQLite yang juga naive — kalau
    dicampur dengan datetime timezone-aware, perbandingan tanggal di
    auth.py (cek lockout) akan error.
    """
    return datetime.now(timezone.utc).replace(tzinfo=None)


# ==================================
# User
# ==================================

class User(db.Model, UserMixin):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="user")
    is_suspended = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=utc_now)
    last_login_at = db.Column(db.DateTime, nullable=True)

    def set_password(self, raw_password):
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password):
        return check_password_hash(self.password_hash, raw_password)

    # Flask-Login otomatis menolak login kalau is_active bernilai False.
    # Dengan override ini, akun yang di-suspend admin tidak bisa login
    # meskipun sesi lama mereka masih ada.
    @property
    def is_active(self):
        return not self.is_suspended

    def __repr__(self):
        return f"<User {self.username} ({self.role})>"


# ==================================
# Riwayat Login (dipakai dashboard user & deteksi brute-force)
# ==================================

class LoginHistory(db.Model):
    __tablename__ = "login_history"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), nullable=False, index=True)
    success = db.Column(db.Boolean, nullable=False)
    ip_address = db.Column(db.String(45), nullable=True)
    timestamp = db.Column(db.DateTime, default=utc_now, index=True)

    def __repr__(self):
        status = "SUCCESS" if self.success else "FAILED"
        return f"<LoginHistory {self.username} {status}>"


# ==================================
# Audit Log (jejak setiap aksi penting di sistem)
# ==================================

class AuditLog(db.Model):
    __tablename__ = "audit_log"

    id = db.Column(db.Integer, primary_key=True)
    actor_username = db.Column(db.String(80), nullable=False)
    action = db.Column(db.String(50), nullable=False)
    target_username = db.Column(db.String(80), nullable=True)
    detail = db.Column(db.String(255), nullable=True)
    timestamp = db.Column(db.DateTime, default=utc_now, index=True)


def log_audit(actor_username, action, target_username=None, detail=None):
    """Helper sederhana supaya pemanggilan logging di routes tinggal satu baris."""
    entry = AuditLog(
        actor_username=actor_username,
        action=action,
        target_username=target_username,
        detail=detail,
    )
    db.session.add(entry)
    db.session.commit()
