from database import db
from models import Car, Option, OptionCategory, Trim, TrimOption
from services.price_calculator import PriceCalculator


def test_price_calculator_standard_and_override(app):
    """Tests the standard price calculation and the override_price logic."""

    # 1. SETUP: Prepare the database
    car = Car(brand="Vento", model_name="Rosso", base_price=20000)
    cat = OptionCategory(name="Engines")
    db.session.add_all([car, cat])
    db.session.commit()

    trim = Trim(car_id=car.id, name="Sport", additional_cost=5000)
    # Option 1: Standard price (2000)
    opt_standard = Option(name="V6", category_id=cat.id, base_price=2000)
    # Option 2: Base price is 5000, but we will apply a discount for it
    opt_override = Option(name="V8", category_id=cat.id, base_price=5000)
    db.session.add_all([trim, opt_standard, opt_override])
    db.session.commit()

    # Create an M:N relationship with a special price for V8 in the Sport trim
    override_link = TrimOption(
        trim_id=trim.id,
        option_id=opt_override.id,
        is_default=False,
        override_price=1000  # <--- Special price instead of 5000
    )
    db.session.add(override_link)
    db.session.commit()

    # 2. ACT & ASSERT

    # Scenario A: Selecting the standard option (V6)
    # Expected: 20000 (Base) + 5000 (Trim) + 2000 (Option) = 27000
    res_standard = PriceCalculator.calculate_price(car.id, trim.id, [opt_standard.id])
    assert res_standard is not None
    assert res_standard["total_price"] == 27000
    assert res_standard["options_breakdown"][0]["is_overridden"] is False

    # Scenario B: Selecting the option with a special price (V8)
    # Expected: 20000 (Base) + 5000 (Trim) + 1000 (Override) = 26000
    res_override = PriceCalculator.calculate_price(car.id, trim.id, [opt_override.id])
    assert res_override is not None
    assert res_override["total_price"] == 26000
    assert res_override["options_breakdown"][0]["is_overridden"] is True
    assert res_override["options_breakdown"][0]["price"] == 1000


def test_price_calculator_invalid_data(app):
    """Tests protection against passing non-existent car or trim IDs."""

    # Pass random IDs that do not exist in the database (999)
    result = PriceCalculator.calculate_price(999, 999, [])

    # Expect the service to return None instead of crashing with an error
    assert result is None