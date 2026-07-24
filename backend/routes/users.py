from flask import Blueprint, jsonify, request
from flask_jwt_extended import create_access_token, get_jwt_identity, jwt_required
from werkzeug.security import check_password_hash, generate_password_hash

from repositories.user_repository import UserRepository
from repositories.exceptions import RepositoryError
from utils.decorators import admin_required

# New Blueprint for the Users resource
users_bp = Blueprint('users', __name__)
user_repo = UserRepository()


# Public endpoints
@users_bp.route('/check-email', methods=['POST'])
def check_email():
    data = request.get_json()

    if not data or not data.get('email'):
        return jsonify({"error": "Missing email"}), 400

    user = user_repo.get_by_email(data['email'])
    return jsonify({"exists": user is not None}), 200


@users_bp.route('/register', methods=['POST'])
def register():
    data = request.get_json()

    if not data or not data.get('email') or not data.get('password'):
        return jsonify({"error": "Missing email or password"}), 400

    if user_repo.get_by_email(data['email']):
        return jsonify({"error": "User with this email already exists"}), 409

    try:
        user_repo.create(
            email=data['email'],
            password_hash=generate_password_hash(data['password']),
            first_name=data.get('first_name', ''),
            last_name=data.get('last_name', ''),
            phone=data.get('phone', ''),
            role='CLIENT'
        )
        return jsonify({"message": "User registered successfully"}), 201
    except RepositoryError as e:
        return jsonify({"error": "Could not register user", "details": str(e)}), 400


@users_bp.route('/login', methods=['POST'])
def login():
    data = request.get_json()

    if not data or not data.get('email') or not data.get('password'):
        return jsonify({"error": "Missing email or password"}), 400

    user = user_repo.get_by_email(data['email'])

    if not user or not check_password_hash(user.password_hash, data['password']):
        return jsonify({"error": "Invalid email or password"}), 401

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


# Protected endpoints
@users_bp.route('/', methods=['POST'])
@admin_required()
def create_user_direct():
    """Admin endpoint to create users with specific roles"""
    data = request.get_json()

    if not data or not data.get('email') or not data.get('password') or not data.get('role'):
        return jsonify({"error": "Missing required fields: email, password, role"}), 400

    if user_repo.get_by_email(data['email']):
        return jsonify({"error": "User with this email already exists"}), 409

    hashed_password = generate_password_hash(data['password'])

    try:
        new_user = user_repo.create(
            email=data['email'],
            password_hash=hashed_password,
            role=data['role'].upper(),
            first_name=data.get('first_name', ''),
            last_name=data.get('last_name', '')
        )
        return jsonify({
            "message": f"User {new_user.email} created successfully with role {new_user.role}",
            "user_id": new_user.id
        }), 201
    except RepositoryError as e:
        return jsonify({"error": "Could not create user", "details": str(e)}), 400