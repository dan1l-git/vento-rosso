from services.price_calculator import PriceCalculator
from models import Car, Trim, Option, TrimOption, OptionCategory
from database import db


def test_price_calculator_standard_and_override(app):
    """Тестує стандартний розрахунок ціни та логіку override_price"""

    # 1. SETUP: Готуємо базу
    car = Car(brand="Vento", model_name="Rosso", base_price=20000)
    cat = OptionCategory(name="Engines")
    db.session.add_all([car, cat])
    db.session.commit()

    trim = Trim(car_id=car.id, name="Sport", additional_cost=5000)
    # Опція 1: Звичайна ціна (2000)
    opt_standard = Option(name="V6", category_id=cat.id, base_price=2000)
    # Опція 2: Базова ціна 5000, але ми зробимо для неї знижку
    opt_override = Option(name="V8", category_id=cat.id, base_price=5000)
    db.session.add_all([trim, opt_standard, opt_override])
    db.session.commit()

    # Створюємо M:N зв'язок зі спеціальною ціною для V8 у комплектації Sport
    override_link = TrimOption(
        trim_id=trim.id,
        option_id=opt_override.id,
        is_default=False,
        override_price=1000  # <--- Спеціальна ціна замість 5000
    )
    db.session.add(override_link)
    db.session.commit()

    # 2. ACT & ASSERT

    # Сценарій А: Вибір звичайної опції (V6)
    # Очікуємо: 20000 (База) + 5000 (Комплектація) + 2000 (Опція) = 27000
    res_standard = PriceCalculator.calculate_price(car.id, trim.id, [opt_standard.id])
    assert res_standard is not None
    assert res_standard["total_price"] == 27000
    assert res_standard["options_breakdown"][0]["is_overridden"] is False

    # Сценарій Б: Вибір опції зі спеціальною ціною (V8)
    # Очікуємо: 20000 (База) + 5000 (Комплектація) + 1000 (Override) = 26000
    res_override = PriceCalculator.calculate_price(car.id, trim.id, [opt_override.id])
    assert res_override is not None
    assert res_override["total_price"] == 26000
    assert res_override["options_breakdown"][0]["is_overridden"] is True
    assert res_override["options_breakdown"][0]["price"] == 1000


def test_price_calculator_invalid_data(app):
    """Тестує захист від передачі неіснуючих ID машин або комплектацій"""

    # Передаємо випадкові ID, яких немає в базі (999)
    result = PriceCalculator.calculate_price(999, 999, [])

    # Очікуємо, що сервіс поверне None замість падіння з помилкою
    assert result is None