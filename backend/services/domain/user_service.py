import hashlib
import secrets
from datetime import datetime, timedelta

from repositories.user_repository import UserRepository
from repositories.session_repository import SessionRepository
from werkzeug.security import generate_password_hash, check_password_hash
from services.domain.user_exceptions import (
    EmailAlreadyExistsError, InvalidCredentialsError, InvalidRefreshTokenError,
    UserNotFoundError, CannotDeleteSelfError, LastAdminError,
)
from enums.role import Role

REFRESH_TOKEN_TTL = timedelta(days=30)

class UserService:
    def __init__(self, user_repository: UserRepository, session_repository: SessionRepository):
        self.user_repository = user_repository
        self.session_repository = session_repository

    def check_email_exists(self, email):
        return self.user_repository.get_by_email(email) is not None

    def register(self, email, password, first_name, last_name, phone):
        if self.user_repository.get_by_email(email):
            raise EmailAlreadyExistsError(f"User with email {email} already exists")

        return self.user_repository.create(
            email=email,
            password_hash=generate_password_hash(password),
            first_name=first_name,
            last_name=last_name,
            phone=phone,
            role='CLIENT'
        )

    def authenticate(self, email, password):
        user = self.user_repository.get_by_email(email)

        if not user or not check_password_hash(user.password_hash, password):
            raise InvalidCredentialsError("Invalid email or password")

        return user

    def create_with_role(self, email, password, first_name, last_name, role: Role, phone=None):
        if self.user_repository.get_by_email(email):
            raise EmailAlreadyExistsError(f"User with email {email} already exists")

        return self.user_repository.create(
            email=email,
            password_hash=generate_password_hash(password),
            first_name=first_name,
            last_name=last_name,
            phone=phone,
            role=role.value
        )

    def get_admins(self):
        admins = self.user_repository.get_all_by_role('ADMIN')
        return [
            {"id": u.id, "email": u.email, "first_name": u.first_name,
             "last_name": u.last_name, "phone": u.phone}
            for u in admins
        ]

    def get_admin_details(self, user_id):
        user = self.user_repository.get_by_id(user_id)
        if user is None or user.role != 'ADMIN':
            raise UserNotFoundError(f"Admin not found: {user_id}")
        return {"id": user.id, "email": user.email, "first_name": user.first_name,
                "last_name": user.last_name, "phone": user.phone}

    def get_profile(self, user_id):
        user = self.user_repository.get_by_id(user_id)
        if user is None:
            raise UserNotFoundError(f"User not found: {user_id}")
        return {"id": user.id, "email": user.email, "first_name": user.first_name,
                "last_name": user.last_name, "phone": user.phone}

    def update_user(self, user_id, **fields):
        user = self.user_repository.get_by_id(user_id)
        if user is None:
            raise UserNotFoundError(f"No such user with id: {user_id}")

        if 'email' in fields:
            existing = self.user_repository.get_by_email(fields['email'])
            if existing and existing.id != user_id:
                raise EmailAlreadyExistsError(f"User with email {fields['email']} already exists")

        if 'password' in fields:
            fields['password_hash'] = generate_password_hash(fields.pop('password'))

        return self.user_repository.update(user, **fields)

    def delete_user(self, user_id, current_user_id):
        if str(user_id) == str(current_user_id):
            raise CannotDeleteSelfError("You cannot delete your own account")

        user = self.user_repository.get_by_id(user_id)
        if user is None:
            raise UserNotFoundError(f"No such user with id: {user_id}")

        if user.role == 'ADMIN' and len(self.user_repository.get_all_by_role('ADMIN')) <= 1:
            raise LastAdminError("Cannot delete the last remaining admin")

        self.user_repository.delete(user)

    def _hash_token(self, raw_token):
        return hashlib.sha256(raw_token.encode()).hexdigest()

    def create_session(self, user, user_agent=None, ip_address=None):
        raw_token = secrets.token_urlsafe(32)
        self.session_repository.create(
            user_id=user.id,
            refresh_token_hash=self._hash_token(raw_token),
            user_agent=user_agent,
            ip_address=ip_address,
            expires_at=datetime.utcnow() + REFRESH_TOKEN_TTL,
        )
        return raw_token

    def refresh_session(self, raw_token):
        user_session = self.session_repository.get_by_token_hash(self._hash_token(raw_token))
        if not user_session or user_session.expires_at < datetime.utcnow():
            raise InvalidRefreshTokenError("Refresh token is invalid or expired")

        new_raw_token = secrets.token_urlsafe(32)
        self.session_repository.update(
            user_session,
            refresh_token_hash=self._hash_token(new_raw_token),
            last_used_at=datetime.utcnow(),
            expires_at=datetime.utcnow() + REFRESH_TOKEN_TTL,
        )
        return user_session.user, new_raw_token

    def revoke_all_sessions(self, user_id):
        self.session_repository.revoke_all_for_user(user_id)