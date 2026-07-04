from models import Option, CompatibilityRule


class RuleEngine:
    @staticmethod
    def validate_configuration(selected_option_ids):
        """
        Перевіряє масив ID обраних опцій на конфлікти та обов'язкові залежності.
        Повертає: (is_valid: bool, errors: list)
        """
        errors = []
        selected_set = set(selected_option_ids)

        if not selected_set:
            return True, []

        # ЗМІНЕНО: Використовуємо trigger_option_id
        active_rules = CompatibilityRule.query.filter(
            CompatibilityRule.trigger_option_id.in_(selected_set)
        ).all()

        for rule in active_rules:
            # ЗМІНЕНО: Використовуємо trigger_option_id та dependent_option_id
            primary_option = Option.query.get(rule.trigger_option_id)
            target_option = Option.query.get(rule.dependent_option_id)

            if not primary_option or not target_option:
                continue

            # Для безпеки роботи з Enum перевіряємо як об'єкт Enum, так і рядок
            rule_type_value = rule.rule_type.name if hasattr(rule.rule_type, 'name') else rule.rule_type

            # Логіка 1: EXCLUDES (Несумісність)
            if rule_type_value == 'EXCLUDES':
                # ЗМІНЕНО: target_option_id -> dependent_option_id
                if rule.dependent_option_id in selected_set:
                    errors.append(
                        f"Конфлікт: Опція '{primary_option.name}' несумісна з '{target_option.name}'."
                    )

            # Логіка 2: REQUIRES (Обов'язкова залежність)
            elif rule_type_value == 'REQUIRES':
                # ЗМІНЕНО: target_option_id -> dependent_option_id
                if rule.dependent_option_id not in selected_set:
                    errors.append(
                        f"Відсутня залежність: '{primary_option.name}' вимагає обов'язкового додавання '{target_option.name}'."
                    )

        is_valid = len(errors) == 0
        return is_valid, errors