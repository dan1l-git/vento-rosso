from repositories.rule_repository import RuleRepository
from repositories.car_repository import CarRepository
from services.domain.car_exceptions import CarNotFoundError
from services.domain.rule_exceptions import InvalidRuleError, DuplicateRuleError, RuleNotFoundError

class RuleService:
    def __init__(self, rule_repository: RuleRepository, car_repository: CarRepository):
        self.rule_repository = rule_repository
        self.car_repository = car_repository

    def get_rules_for_car(self, car_id):
        rules = self.rule_repository.get_by_car(car_id)
        return [
            {
                "id": r.id, "rule_type": r.rule_type.value,
                "trigger_option": {"id": r.trigger_option.id, "name": r.trigger_option.name},
                "dependent_option": {"id": r.dependent_option.id, "name": r.dependent_option.name},
            }
            for r in rules
        ]

    def create_rule(self, car_id, trigger_option_id, dependent_option_id, rule_type):
        car = self.car_repository.get_by_id(car_id)
        if car is None:
            raise CarNotFoundError(f"No such car with id: {car_id}")

        if trigger_option_id == dependent_option_id:
            raise InvalidRuleError("An option cannot require or exclude itself")

        car_option_ids = {link.option_id for trim in car.trims for link in trim.options}
        if trigger_option_id not in car_option_ids or dependent_option_id not in car_option_ids:
            raise InvalidRuleError("Both options must be linked to at least one trim of this car")

        if self.rule_repository.find_duplicate(car_id, trigger_option_id, dependent_option_id, rule_type):
            raise DuplicateRuleError("This rule already exists")

        return self.rule_repository.create(
            car_id=car_id, trigger_option_id=trigger_option_id,
            dependent_option_id=dependent_option_id, rule_type=rule_type,
        )

    def delete_rule(self, rule_id):
        rule = self.rule_repository.get_by_id(rule_id)
        if rule is None:
            raise RuleNotFoundError(f"No such rule with id: {rule_id}")
        self.rule_repository.delete(rule)