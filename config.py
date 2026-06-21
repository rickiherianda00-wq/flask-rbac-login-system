import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    # GANTI nilai ini saat deploy ke production (jangan commit secret asli ke git)
    SECRET_KEY = os.environ.get("SECRET_KEY", "ganti-secret-key-ini-saat-production")

    SQLALCHEMY_DATABASE_URI = "sqlite:///" + os.path.join(BASE_DIR, "instance", "app.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Sesi otomatis ter-logout kalau user idle lebih dari sekian menit
    SESSION_IDLE_TIMEOUT_MINUTES = 30

    # Kebijakan anti brute-force: kunci akun sementara setelah gagal login berturut-turut
    MAX_FAILED_LOGIN_ATTEMPTS = 5
    LOCKOUT_WINDOW_MINUTES = 5

    # Pagination di panel admin
    USERS_PER_PAGE = 8
    AUDIT_LOG_PER_PAGE = 15
