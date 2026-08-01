from sqlalchemy.exc import SQLAlchemyError
from repositories.exceptions import RepositoryError

class BaseRepository:
    def __init__(self, model, session):
        self.model = model
        self.session = session

    def get_all(self):
        return self.model.query.all()

    def get_by_id(self, entity_id):
        return self.model.query.get(entity_id)

    def create(self, **kwargs):
        try:
            instance = self.model(**kwargs)
            self.session.add(instance)
            self.session.commit()
            return instance
        except SQLAlchemyError as e:
            self.session.rollback()
            raise RepositoryError(f"Failed to create {self.model.__name__}: {str(e)}")

    def update(self, instance, **kwargs):
        try:
            for key, value in kwargs.items():
                setattr(instance, key, value)
            self.session.commit()
            return instance
        except SQLAlchemyError as e:
            self.session.rollback()
            raise RepositoryError(f"Failed to update {self.model.__name__}: {str(e)}")

    def delete(self, instance):
        try:
            self.session.delete(instance)
            self.session.commit()
        except SQLAlchemyError as e:
            self.session.rollback()
            raise RepositoryError(f"Failed to delete {self.model.__name__}: {str(e)}")

    def save(self, instance):
        """Saves a pre-instantiated model object."""
        try:
            self.session.add(instance)
            self.session.commit()
            return instance
        except SQLAlchemyError as e:
            self.session.rollback()
            raise RepositoryError(f"Failed to save {instance.__class__.__name__}: {str(e)}")