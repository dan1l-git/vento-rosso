from models import Option, OptionCategory
from .base_repository import BaseRepository

class OptionRepository(BaseRepository):
    def __init__(self, session):
        super().__init__(Option, session)

    def get_category_by_id(self, category_id):
        """Helper method to handle categories through the same repository."""
        return OptionCategory.query.get(category_id)

    def create_category(self, **kwargs):
        return self.save(OptionCategory(**kwargs))

    def get_all_categories(self):
        return OptionCategory.query.all()