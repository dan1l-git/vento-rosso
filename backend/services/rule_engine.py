from models import CompatibilityRule, Option


class RuleEngine:
    @staticmethod
    def validate_configuration(selected_option_ids):
        """
        Checks the array of selected option IDs for conflicts and required dependencies.
        Returns: (is_valid: bool, errors: list)
        """
        errors = []
        selected_set = set(selected_option_ids)

        if not selected_set:
            return True, []

        # CHANGED: Using trigger_option_id
        active_rules = CompatibilityRule.query.filter(
            CompatibilityRule.trigger_option_id.in_(selected_set)
        ).all()

        for rule in active_rules:
            # CHANGED: Using trigger_option_id and dependent_option_id
            primary_option = Option.query.get(rule.trigger_option_id)
            target_option = Option.query.get(rule.dependent_option_id)

            if not primary_option or not target_option:
                continue

            # Safely handling Enum objects by checking both Enum instances and strings
            rule_type_value = rule.rule_type.name if hasattr(rule.rule_type, 'name') else rule.rule_type

            # Logic 1: EXCLUDES (Incompatibility)
            if rule_type_value == 'EXCLUDES':
                # CHANGED: target_option_id -> dependent_option_id
                if rule.dependent_option_id in selected_set:
                    errors.append(
                        f"Конфлікт: Опція '{primary_option.name}' несумісна з '{target_option.name}'."
                    )

            # Logic 2: REQUIRES (Mandatory dependency)
            elif rule_type_value == 'REQUIRES':
                # CHANGED: target_option_id -> dependent_option_id
                if rule.dependent_option_id not in selected_set:
                    errors.append(
                        f"Відсутня залежність: '{primary_option.name}' вимагає обов'язкового додавання '{target_option.name}'."
                    )

        is_valid = len(errors) == 0
        return is_valid, errors