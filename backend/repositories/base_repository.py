from sqlalchemy.exc import SQLAlchemyError
from database import db
from repositories.exceptions import RepositoryError

class BaseRepository:
    def __init__(self, model):
        self.model = model

    def get_all(self):
        return self.model.query.all()

    def get_by_id(self, entity_id):
        return self.model.query.get(entity_id)

    def create(self, **kwargs):
        try:
            instance = self.model(**kwargs)
            db.session.add(instance)
            db.session.commit()
            return instance
        except SQLAlchemyError as e:
            db.session.rollback()
            raise RepositoryError(f"Failed to create {self.model.__name__}: {str(e)}")

    def update(self, instance, **kwargs):
        try:
            for key, value in kwargs.items():
                setattr(instance, key, value)
            db.session.commit()
            return instance
        except SQLAlchemyError as e:
            db.session.rollback()
            raise RepositoryError(f"Failed to update {self.model.__name__}: {str(e)}")

    def delete(self, instance):
        try:
            db.session.delete(instance)
            db.session.commit()
        except SQLAlchemyError as e:
            db.session.rollback()
            raise RepositoryError(f"Failed to delete {self.model.__name__}: {str(e)}")

    def save(self, instance):
        """Saves a pre-instantiated model object."""
        try:
            db.session.add(instance)
            db.session.commit()
            return instance
        except SQLAlchemyError as e:
            db.session.rollback()
            raise RepositoryError(f"Failed to save {instance.__class__.__name__}: {str(e)}")