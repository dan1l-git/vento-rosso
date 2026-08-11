import os
from flask import Blueprint, jsonify, request
from flask_jwt_extended import create_access_token, get_jwt_identity, jwt_required
from werkzeug.security import generate_password_hash

from repositories.exceptions import RepositoryError
from utils.decorators import admin_required

from services.domain.user_service import UserService, REFRESH_TOKEN_TTL
from services.domain.user_exceptions import (
    EmailAlreadyExistsError, InvalidCredentialsError, InvalidRefreshTokenError,
    UserNotFoundError, CannotDeleteSelfError, LastAdminError,
)

from flask_pydantic import validate
from schemas.user_schemas import CreateUserRequest, UpdateUserRequest, LoginRequest, RegisterRequest, CheckEmailRequest

from dependency_injector.wiring import inject, Provide
from containers import Container

REFRESH_COOKIE_NAME = 'refresh_token'
REFRESH_COOKIE_PATH = '/api/users'
COOKIE_SECURE = os.getenv('FLASK_ENV') == 'production'

# New Blueprint for the Users resource
users_bp = Blueprint('users', __name__)

def _set_refresh_cookie(response, raw_token):
    response.set_cookie(
        REFRESH_COOKIE_NAME, raw_token,
        httponly=True, secure=COOKIE_SECURE, samesite='Strict',
        path=REFRESH_COOKIE_PATH, max_age=int(REFRESH_TOKEN_TTL.total_seconds()),
    )

# Public endpoints
@users_bp.route('/check-email', methods=['POST'])
@validate(body=CheckEmailRequest)
@inject
def check_email(body: CheckEmailRequest, user_service: UserService = Provide[Container.user_service]):
    return jsonify({"exists": user_service.check_email_exists(body.email)}), 200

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
    raw_refresh_token = user_service.create_session(
        user, user_agent=request.headers.get('User-Agent'), ip_address=request.remote_addr
    )

    response = jsonify({
        "message": "Login successful",
        "access_token": access_token,
        "user": {"id": user.id, "email": user.email, "role": user.role}
    })
    _set_refresh_cookie(response, raw_refresh_token)
    return response, 200

@users_bp.route('/refresh', methods=['POST'])
@inject
def refresh(user_service: UserService = Provide[Container.user_service]):
    raw_token = request.cookies.get(REFRESH_COOKIE_NAME)
    if not raw_token:
        return jsonify({"error": "Refresh token missing"}), 401

    try:
        user, new_raw_token = user_service.refresh_session(raw_token)
    except InvalidRefreshTokenError as e:
        return jsonify({"error": str(e)}), 401

    access_token = create_access_token(identity=str(user.id), additional_claims={"role": user.role})
    response = jsonify({"access_token": access_token})
    _set_refresh_cookie(response, new_raw_token)
    return response, 200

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
            body.role,
            body.phone
        )
        return jsonify({
            "message": f"User {new_user.email} created successfully with role {new_user.role}",
            "user_id": new_user.id
        }), 201
    except EmailAlreadyExistsError as e:
        return jsonify({"error": str(e)}), 409
    except RepositoryError as e:
        return jsonify({"error": "Could not create user", "details": str(e)}), 400

@users_bp.route('/logout-all', methods=['POST'])
@jwt_required()
@inject
def logout_all(user_service: UserService = Provide[Container.user_service]):
    current_user_id = get_jwt_identity()
    user_service.revoke_all_sessions(current_user_id)

    response = jsonify({"message": "Logged out from all devices"})
    response.delete_cookie(REFRESH_COOKIE_NAME, path=REFRESH_COOKIE_PATH)
    return response, 200


@users_bp.route('/admins', methods=['GET'])
@admin_required()
@inject
def get_admins(user_service: UserService = Provide[Container.user_service]):
    return jsonify(user_service.get_admins()), 200


@users_bp.route('/admins/<int:user_id>', methods=['GET'])
@admin_required()
@inject
def get_admin_details(user_id, user_service: UserService = Provide[Container.user_service]):
    try:
        return jsonify(user_service.get_admin_details(user_id)), 200
    except UserNotFoundError:
        return jsonify({"error": "Admin not found"}), 404


@users_bp.route('/<int:user_id>', methods=['PATCH'])
@admin_required()
@validate(body=UpdateUserRequest)
@inject
def update_user(user_id, body: UpdateUserRequest, user_service: UserService = Provide[Container.user_service]):
    try:
        user_service.update_user(user_id, **body.model_dump(exclude_none=True))
        return jsonify({"message": "User updated"}), 200
    except UserNotFoundError:
        return jsonify({"error": "User not found"}), 404
    except EmailAlreadyExistsError as e:
        return jsonify({"error": str(e)}), 409
    except RepositoryError as e:
        return jsonify({"error": "Could not update user", "details": str(e)}), 400


@users_bp.route('/<int:user_id>', methods=['DELETE'])
@admin_required()
@jwt_required()
@inject
def delete_user(user_id, user_service: UserService = Provide[Container.user_service]):
    try:
        user_service.delete_user(user_id, get_jwt_identity())
        return jsonify({"message": "User deleted"}), 200
    except CannotDeleteSelfError as e:
        return jsonify({"error": str(e)}), 400
    except LastAdminError as e:
        return jsonify({"error": str(e)}), 400
    except UserNotFoundError:
        return jsonify({"error": "User not found"}), 404
    except RepositoryError as e:
        return jsonify({"error": "Could not delete user — it may have existing orders", "details": str(e)}), 400

@users_bp.route('/me', methods=['GET'])
@jwt_required()
@inject
def get_my_profile(user_service: UserService = Provide[Container.user_service]):
    current_user_id = get_jwt_identity()
    try:
        return jsonify(user_service.get_profile(current_user_id)), 200
    except UserNotFoundError as e:
        return jsonify({"error": str(e)}), 404