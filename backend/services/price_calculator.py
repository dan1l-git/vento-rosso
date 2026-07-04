from models import Car, Trim, Option, TrimOption


class PriceCalculator:
    @staticmethod
    def calculate_price(car_id, trim_id, selected_option_ids):
        """
        Динамічно розраховує повну вартість автомобіля на основі даних з БД.
        Гарантує захист від маніпуляцій з цінами на стороні клієнта.

        Повертає: dict з деталізацією вартості або None, якщо сутності не знайдено.
        """
        # Витягуємо основні сутності з БД
        car = Car.query.get(car_id)
        trim = Trim.query.get(trim_id)

        # Валідація: чи існує машина і комплектація, і чи належать вони одна одній
        if not car or not trim or trim.car_id != car.id:
            return None

        base_price = float(car.base_price)
        trim_cost = float(trim.additional_cost)
        options_total = 0.0
        options_breakdown = []

        # Конвертуємо список ID в set для оптимізації пошуку до O(1)
        selected_set = set(selected_option_ids)

        if selected_set:
            # Витягуємо з БД тільки ті опції, які вибрав користувач
            options = Option.query.filter(Option.id.in_(selected_set)).all()

            for opt in options:
                # Перевіряємо наявність специфічного перевизначення ціни для даної комплектації (M:N)
                trim_link = TrimOption.query.filter_by(trim_id=trim.id, option_id=opt.id).first()

                # Якщо в таблиці зв'язку є override_price — пріоритет у нього
                if trim_link and trim_link.override_price is not None:
                    final_price = float(trim_link.override_price)
                    is_overridden = True
                else:
                    final_price = float(opt.base_price)
                    is_overridden = False

                options_total += final_price
                options_breakdown.append({
                    "id": opt.id,
                    "name": opt.name,
                    "price": final_price,
                    "is_overridden": is_overridden
                })

        # Фінальна збірка вартості
        total_price = base_price + trim_cost + options_total

        return {
            "car_id": car.id,
            "trim_id": trim.id,
            "base_price": base_price,
            "trim_cost": trim_cost,
            "options_total": options_total,
            "options_breakdown": options_breakdown,
            "total_price": total_price
        }