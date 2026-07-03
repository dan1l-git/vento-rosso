from functools import wraps
from flask import jsonify
from flask_jwt_extended import get_jwt, verify_jwt_in_request


def admin_required():
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            # Перевіряємо, чи в запиті взагалі є валідний JWT токен
            verify_jwt_in_request()

            # Витягуємо додаткові дані, зашиті в токен при логіні
            claims = get_jwt()

            # Перевіряємо, чи роль розробника є ADMIN
            if claims.get("role") != "ADMIN":
                return jsonify({"error": "Forbidden: Administration rights required"}), 403

            return f(*args, **kwargs)

        return decorated_function

    return decorator