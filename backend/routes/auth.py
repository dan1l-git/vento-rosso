from flask import Blueprint, jsonify, request
from flask_jwt_extended import create_access_token, get_jwt_identity, jwt_required
from werkzeug.security import check_password_hash, generate_password_hash

from database import db
from models import User
from utils.decorators import admin_required

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/check-email', methods=['POST'])
def check_email():
    data = request.get_json()

    if not data or not data.get('email'):
        return jsonify({"error": "Missing email"}), 400

    # Check if a user with this email exists
    user = User.query.filter_by(email=data['email']).first()

    return jsonify({"exists": user is not None}), 200


@auth_bp.route('/register', methods=['POST'])
def register():
    data = request.get_json()

    # Basic validation
    if not data or not data.get('email') or not data.get('password'):
        return jsonify({"error": "Missing email or password"}), 400

    # Check if such user exists
    if User.query.filter_by(email=data['email']).first():
        return jsonify({"error": "User with this email already exists"}), 409

    # Create a new client
    new_user = User(
        email=data['email'],
        password_hash=generate_password_hash(data['password']),
        first_name=data.get('first_name', ''),
        last_name=data.get('last_name', ''),
        phone=data.get('phone', ''),
        role='CLIENT'  # By default, all new users are clients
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

    # Check password hash
    if not user or not check_password_hash(user.password_hash, data['password']):
        return jsonify({"error": "Invalid email or password"}), 401

    # Generate JWT token
    # Embed the user's role directly into the token.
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


@auth_bp.route('/admin-only', methods=['GET'])
@admin_required()
def admin_only_endpoint():
    current_user_id = get_jwt_identity()
    return jsonify({
        "message": "Welcome, Admin!",
        "admin_user_id": current_user_id
    }), 200