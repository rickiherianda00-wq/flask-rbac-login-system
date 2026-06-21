from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

# Dipisah ke file sendiri (bukan langsung di app.py) supaya routes/*.py
# bisa import db, login_manager, limiter tanpa circular import dengan app.py

db = SQLAlchemy()
login_manager = LoginManager()
limiter = Limiter(key_func=get_remote_address)
