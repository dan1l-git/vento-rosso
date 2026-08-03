from datetime import datetime

from models import UserSession
from .base_repository import BaseRepository

class SessionRepository(BaseRepository):
    def __init__(self, session):
        super().__init__(UserSession, session)

    def get_by_token_hash(self, token_hash):
        return self.model.query.filter_by(refresh_token_hash=token_hash, revoked_at=None).first()

    def revoke_all_for_user(self, user_id):
        self.model.query.filter_by(user_id=user_id, revoked_at=None).update(
            {self.model.revoked_at: datetime.utcnow()}
        )
        self.session.commit()