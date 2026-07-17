from flask import Blueprint, request, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from flask_jwt_extended import create_access_token
from database import db
from models import User

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/check-email', methods=['POST'])
def check_email():
    data = request.get_json()

    if not data or not data.get('email'):
        return jsonify({"error": "Missing email"}), 400

    # Перевіряємо, чи існує користувач з таким email
    user = User.query.filter_by(email=data['email']).first()

    return jsonify({"exists": user is not None}), 200

@auth_bp.route('/register', methods=['POST'])
def register():
    data = request.get_json()

    # Базова валідація
    if not data or not data.get('email') or not data.get('password'):
        return jsonify({"error": "Missing email or password"}), 400

    # Перевірка чи існує такий користувач
    if User.query.filter_by(email=data['email']).first():
        return jsonify({"error": "User with this email already exists"}), 409

    # Створення нового клієнта
    new_user = User(
        email=data['email'],
        password_hash=generate_password_hash(data['password']),
        first_name=data.get('first_name', ''),
        last_name=data.get('last_name', ''),
        phone=data.get('phone', ''),
        role='CLIENT' # За замовчуванням всі нові користувачі - клієнти
    )

    db.session.add(new_user)
    db.session.commit()

    return jsonify({"message": "User registered successfully"}), 201

@auth_bp.route('/login', methods=['POST'])
def login():
    data = request.get_json()

    if not data or not data.get('email') or not data.get('password'):
        return jsonify({"error": "Missing email or password"}), 400

    user = User.query.filter_by(email=data['email']).first()

    # Перевірка хешу пароля
    if not user or not check_password_hash(user.password_hash, data['password']):
        return jsonify({"error": "Invalid email or password"}), 401

    # Формування JWT токена
    # "Зашиваємо" роль користувача прямо в токен.
    additional_claims = {"role": user.role}
    access_token = create_access_token(identity=str(user.id), additional_claims=additional_claims)

    return jsonify({
        "message": "Login successful",
        "access_token": access_token,
        "user": {
            "id": user.id,
            "email": user.email,
            "role": user.role
        }
    }), 200

from flask_jwt_extended import jwt_required, get_jwt_identity
from utils.decorators import admin_required

@auth_bp.route('/admin-only', methods=['GET'])
@admin_required()
def admin_only_endpoint():
    current_user_id = get_jwt_identity()
    return jsonify({
        "message": "Welcome, Admin!",
        "admin_user_id": current_user_id
    }), 200