import os
from datetime import datetime, timedelta

from flask import Flask, session, redirect, url_for, render_template
from flask_login import current_user, logout_user

from config import Config, BASE_DIR
from extensions import db, login_manager, limiter
from models import User, utc_now


# ==================================
# Seed data demo (kompatibilitas dengan kredensial project awal)
# ==================================

def seed_default_users():
    """Membuat 3 akun default (admin/editor/user) hanya jika database masih
    kosong, supaya kredensial demo project awal tetap bisa dipakai langsung
    tanpa perlu register manual dulu.
    """
    if User.query.first() is not None:
        return

    default_users = [
        ("admin", "admin123", "admin"),
        ("editor", "editor123", "editor"),
        ("user", "user123", "user"),
    ]

    for username, password, role in default_users:
        new_user = User(username=username, role=role)
        new_user.set_password(password)
        db.session.add(new_user)

    db.session.commit()
    print(">> Database kosong terdeteksi, 3 akun demo berhasil dibuat "
          "(admin/admin123, editor/editor123, user/user123)")


# ==================================
# Application Factory
# ==================================

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    os.makedirs(os.path.join(BASE_DIR, "instance"), exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message = "Silakan login terlebih dahulu untuk mengakses halaman ini."
    login_manager.login_message_category = "error"
    limiter.init_app(app)

    from routes.auth import auth_bp
    from routes.dashboard import dashboard_bp
    from routes.admin import admin_bp
    from routes.content import content_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(content_bp)

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    @app.errorhandler(403)
    def forbidden_page(error):
        return render_template("403.html"), 403

    @app.errorhandler(404)
    def not_found_page(error):
        return render_template("404.html"), 404

    # ==================================
    # Session Idle Timeout
    # ==================================
    # Sistem nyata tidak membiarkan sesi login menggantung selamanya.
    # Setiap request dari user yang sedang login akan memperbarui waktu
    # aktivitas terakhirnya; kalau idle melebihi batas, sesi dipaksa keluar.
    @app.before_request
    def enforce_idle_timeout():
        if current_user.is_authenticated:
            last_activity_str = session.get("last_activity")
            timeout = timedelta(minutes=app.config["SESSION_IDLE_TIMEOUT_MINUTES"])

            if last_activity_str:
                last_activity = datetime.fromisoformat(last_activity_str)
                if utc_now() - last_activity > timeout:
                    logout_user()
                    session.clear()
                    return redirect(url_for("auth.login"))

            session["last_activity"] = utc_now().isoformat()

    with app.app_context():
        db.create_all()
        seed_default_users()

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
