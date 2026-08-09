from models import User
from .base_repository import BaseRepository

class UserRepository(BaseRepository):
    def __init__(self, session):
        super().__init__(User, session)

    def get_by_email(self, email):
        return self.model.query.filter_by(email=email).first()

    def get_all_by_role(self, role):
        return self.model.query.filter_by(role=role).all()