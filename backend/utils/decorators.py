from functools import wraps
from flask import jsonify
from flask_jwt_extended import get_jwt, verify_jwt_in_request


def admin_required():
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            verify_jwt_in_request()

            claims = get_jwt()

            if claims.get("role") != "ADMIN":
                return jsonify({"error": "Forbidden: Administration rights required"}), 403

            return f(*args, **kwargs)

        return decorated_function

    return decorator