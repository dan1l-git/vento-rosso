from sqlalchemy import and_, or_

from models import CompatibilityRule
from enums.rule_type import RuleType
from .base_repository import BaseRepository

class RuleRepository(BaseRepository):
    def __init__(self, session):
        super().__init__(CompatibilityRule, session)

    def get_by_car(self, car_id):
        return CompatibilityRule.query.filter_by(car_id=car_id).all()

    def find_duplicate(self, car_id, trigger_option_id, dependent_option_id, rule_type):
        if rule_type == RuleType.EXCLUDES:
            # EXCLUDES has no real direction — "A excludes B" already covers
            # "B excludes A", so check both orderings to reject the mirror duplicate.
            return CompatibilityRule.query.filter(
                CompatibilityRule.car_id == car_id,
                CompatibilityRule.rule_type == rule_type,
                or_(
                    and_(
                        CompatibilityRule.trigger_option_id == trigger_option_id,
                        CompatibilityRule.dependent_option_id == dependent_option_id,
                    ),
                    and_(
                        CompatibilityRule.trigger_option_id == dependent_option_id,
                        CompatibilityRule.dependent_option_id == trigger_option_id,
                    ),
                ),
            ).first()

        # REQUIRES is directional — "A requires B" is not the same as "B requires A"
        return CompatibilityRule.query.filter_by(
            car_id=car_id, trigger_option_id=trigger_option_id,
            dependent_option_id=dependent_option_id, rule_type=rule_type,
        ).first()