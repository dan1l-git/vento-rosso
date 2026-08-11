from models import Option, OptionCategory, TrimOption, CompatibilityRule, CarImage, OrderOption
from .base_repository import BaseRepository

class OptionRepository(BaseRepository):
    def __init__(self, session):
        super().__init__(Option, session)

    def get_all(self):
        # overrides BaseRepository.get_all() to respect manual admin ordering
        return Option.query.order_by(Option.sort_order, Option.id).all()

    def get_category_by_id(self, category_id):
        """Helper method to handle categories through the same repository."""
        return OptionCategory.query.get(category_id)

    def create_category(self, **kwargs):
        return self.save(OptionCategory(**kwargs))

    def update_category(self, category, **kwargs):
        for key, value in kwargs.items():
            setattr(category, key, value)
        self.session.commit()
        return category

    def delete_category(self, category):
        self.session.delete(category)
        self.session.commit()

    def get_all_categories(self):
        return OptionCategory.query.order_by(OptionCategory.id).all()

    def is_in_orders(self, option_id):
        return OrderOption.query.filter_by(option_id=option_id).first() is not None

    # None of these three commit — they're staged and flushed together by the
    # final self.delete(option) call in OptionService.delete_option, so the
    # whole cleanup + delete is one atomic transaction (rolls back together
    # on failure instead of leaving orphaned partial cleanup).
    def unlink_from_all_trims(self, option_id):
        TrimOption.query.filter_by(option_id=option_id).delete(synchronize_session=False)

    def delete_rules_referencing(self, option_id):
        CompatibilityRule.query.filter(
            (CompatibilityRule.trigger_option_id == option_id) |
            (CompatibilityRule.dependent_option_id == option_id)
        ).delete(synchronize_session=False)

    def clear_from_images(self, option_id):
        CarImage.query.filter_by(option_id=option_id).update({'option_id': None}, synchronize_session=False)

    def reorder(self, ordered_ids):
        options_by_id = {o.id: o for o in Option.query.filter(Option.id.in_(ordered_ids)).all()}
        for index, option_id in enumerate(ordered_ids):
            option = options_by_id.get(option_id)
            if option is not None:
                option.sort_order = index
        self.session.commit()