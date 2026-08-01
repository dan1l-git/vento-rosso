from flask import Blueprint, jsonify, request
from flask_jwt_extended import create_access_token, get_jwt_identity, jwt_required
from werkzeug.security import generate_password_hash

from repositories.user_repository import UserRepository
from repositories.exceptions import RepositoryError
from utils.decorators import admin_required

from services.domain.user_service import UserService
from services.domain.user_exceptions import EmailAlreadyExistsError, InvalidCredentialsError

from flask_pydantic import validate
from schemas.user_schemas import CreateUserRequest, LoginRequest, RegisterRequest

from dependency_injector.wiring import inject, Provide
from containers import Container

# New Blueprint for the Users resource
users_bp = Blueprint('users', __name__)

# Public endpoints
@users_bp.route('/check-email', methods=['POST'])
@inject
def check_email(user_repo: UserRepository = Provide[Container.user_repository]):
    data = request.get_json()

    if not data or not data.get('email'):
        return jsonify({"error": "Missing email"}), 400

    user = user_repo.get_by_email(data['email'])
    return jsonify({"exists": user is not None}), 200

@users_bp.route('/register', methods=['POST'])
@validate(body=RegisterRequest)
@inject
def register(body: RegisterRequest, user_service: UserService = Provide[Container.user_service]):
    try:
        user_service.register(
            body.email,
            body.password,
            body.first_name,
            body.last_name,
            body.phone
        )
        return jsonify({"message": "User registered successfully"}), 201
    except EmailAlreadyExistsError as e:
        return jsonify({"error": str(e)}), 409
    except RepositoryError as e:
        return jsonify({"error": "Could not register user", "details": str(e)}), 400

@users_bp.route('/login', methods=['POST'])
@validate(body=LoginRequest)
@inject
def login(body: LoginRequest, user_service: UserService = Provide[Container.user_service]):
    try:
        user = user_service.authenticate(body.email, body.password)
    except InvalidCredentialsError as e:
        return jsonify({"error": str(e)}), 401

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

@users_bp.route('/', methods=['POST'])
@admin_required()
@validate(body=CreateUserRequest)
@inject
def create_user_direct(body: CreateUserRequest, user_service: UserService = Provide[Container.user_service]):
    """Admin endpoint to create users with specific roles"""
    try:
        new_user = user_service.create_with_role(
            body.email,
            body.password,
            body.first_name,
            body.last_name,
            body.role
        )
        return jsonify({
            "message": f"User {new_user.email} created successfully with role {new_user.role}",
            "user_id": new_user.id
        }), 201
    except EmailAlreadyExistsError as e:
        return jsonify({"error": str(e)}), 409
    except RepositoryError as e:
        return jsonify({"error": "Could not create user", "details": str(e)}), 400