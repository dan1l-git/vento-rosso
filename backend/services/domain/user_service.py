from repositories.user_repository import UserRepository
from werkzeug.security import generate_password_hash, check_password_hash
from services.domain.user_exceptions import EmailAlreadyExistsError, InvalidCredentialsError
from enums.role import Role

class UserService:
    def __init__(self, user_repository: UserRepository):
        self.user_repository = user_repository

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

    def create_with_role(self, email, password, first_name, last_name, role: Role):
        if self.user_repository.get_by_email(email):
            raise EmailAlreadyExistsError(f"User with email {email} already exists")

        return self.user_repository.create(
            email=email,
            password_hash=generate_password_hash(password),
            first_name=first_name,
            last_name=last_name,
            role=role.value
        )