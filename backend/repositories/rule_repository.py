from models import CompatibilityRule
from .base_repository import BaseRepository

class RuleRepository(BaseRepository):
    def __init__(self, session):
        super().__init__(CompatibilityRule, session)

    def get_by_car(self, car_id):
        return CompatibilityRule.query.filter_by(car_id=car_id).all()

    def find_duplicate(self, car_id, trigger_option_id, dependent_option_id, rule_type):
        return CompatibilityRule.query.filter_by(
            car_id=car_id, trigger_option_id=trigger_option_id,
            dependent_option_id=dependent_option_id, rule_type=rule_type,
        ).first()