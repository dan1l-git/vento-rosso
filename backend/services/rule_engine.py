from models import CompatibilityRule, Option


class RuleEngine:
    @staticmethod
    def validate_configuration(selected_option_ids, car_id):
        """
        Checks the array of selected option IDs for conflicts and required dependencies.
        Returns: (is_valid: bool, errors: list)
        """
        errors = []
        selected_set = set(selected_option_ids)

        if not selected_set:
            return True, []

        active_rules = CompatibilityRule.query.filter(
            CompatibilityRule.car_id == car_id,
            CompatibilityRule.trigger_option_id.in_(selected_set),
        ).all()

        for rule in active_rules:
            primary_option = Option.query.get(rule.trigger_option_id)
            target_option = Option.query.get(rule.dependent_option_id)

            if not primary_option or not target_option:
                continue

            rule_type_value = rule.rule_type.name if hasattr(rule.rule_type, 'name') else rule.rule_type

            if rule_type_value == 'EXCLUDES':
                if rule.dependent_option_id in selected_set:
                    errors.append(
                        f"Конфлікт: Опція '{primary_option.name}' несумісна з '{target_option.name}'."
                    )
            elif rule_type_value == 'REQUIRES':
                if rule.dependent_option_id not in selected_set:
                    errors.append(
                        f"Відсутня залежність: '{primary_option.name}' вимагає обов'язкового додавання '{target_option.name}'."
                    )

        is_valid = len(errors) == 0
        return is_valid, errors