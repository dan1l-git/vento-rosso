from models import Option, CompatibilityRule


class RuleEngine:
    @staticmethod
    def validate_configuration(selected_option_ids):
        """
        Перевіряє масив ID обраних опцій на конфлікти та обов'язкові залежності.
        Повертає: (is_valid: bool, errors: list)
        """
        errors = []

        # Перетворюємо список у множину (set) для миттєвого пошуку O(1)
        selected_set = set(selected_option_ids)

        # Якщо нічого не обрано - конфігурація валідна
        if not selected_set:
            return True, []

        # Витягуємо з БД тільки ті правила, де головна опція є в нашому обраному списку
        active_rules = CompatibilityRule.query.filter(
            CompatibilityRule.option_id.in_(selected_set)
        ).all()

        for rule in active_rules:
            # Отримуємо об'єкти опцій для красивого виводу назв у помилці
            primary_option = Option.query.get(rule.option_id)
            target_option = Option.query.get(rule.target_option_id)

            if not primary_option or not target_option:
                continue

            # Логіка 1: EXCLUDES
            # Якщо правило каже, що опції несумісні, і цільова опція ТАКОЖ обрана клієнтом
            if rule.rule_type == 'EXCLUDES':
                if rule.target_option_id in selected_set:
                    errors.append(
                        f"Конфлікт: Опція '{primary_option.name}' несумісна з '{target_option.name}'."
                    )

            # Логіка 2: REQUIRES
            # Якщо правило каже, що потрібна інша деталь, а її НЕМАЄ в обраному списку
            elif rule.rule_type == 'REQUIRES':
                if rule.target_option_id not in selected_set:
                    errors.append(
                        f"Відсутня залежність: '{primary_option.name}' вимагає обов'язкового додавання '{target_option.name}'."
                    )

        # Конфігурація валідна, якщо масив помилок порожній
        is_valid = len(errors) == 0
        return is_valid, errors