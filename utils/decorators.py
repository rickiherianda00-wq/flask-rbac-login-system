from functools import wraps

from flask import abort
from flask_login import login_required, current_user


def role_required(*allowed_roles):
    """Decorator generik untuk membatasi akses route berdasarkan role.
    Pemakaian: @role_required("admin") atau @role_required("admin", "editor")
    """
    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def wrapped_view(*args, **kwargs):
            if current_user.role not in allowed_roles:
                abort(403)
            return view_func(*args, **kwargs)
        return wrapped_view
    return decorator
