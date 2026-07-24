import sys
import os
import random
from datetime import datetime, timedelta

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from faker import Faker
from app import app
from database import db

from models import (
    User, Car, Trim, OptionCategory, Option, TrimOption,
    CompatibilityRule, Order, OrderOption
)

from enums.order_status import OrderStatus
from enums.rule_type import RuleType

from werkzeug.security import generate_password_hash
from services.price_calculator import PriceCalculator

fake = Faker('uk_UA')


def setup_catalog():
    """Створює базові автомобілі, комплектації та опції (з твого старого seed.py)"""
    print("🚗 Налаштування каталогу авто та опцій...")

    car_vento = Car(brand="Vento", model_name="Rosso V1", base_price=25000.00)
    db.session.add(car_vento)
    db.session.flush()  # flush дозволяє отримати car_vento.id без коміту

    trim_base = Trim(car_id=car_vento.id, name="Base", additional_cost=0.00)
    trim_sport = Trim(car_id=car_vento.id, name="Sport", additional_cost=3500.00)
    db.session.add_all([trim_base, trim_sport])

    cat_color = OptionCategory(name="Paint", ui_type="color_hex")
    cat_engine = OptionCategory(name="Engine", ui_type="hidden")
    db.session.add_all([cat_color, cat_engine])
    db.session.flush()

    opt_red = Option(category_id=cat_color.id, name="Cherry Red", base_price=500.00, hex_code="#FF0000")
    opt_black = Option(category_id=cat_color.id, name="Midnight Black", base_price=300.00, hex_code="#000000")
    opt_v6 = Option(category_id=cat_engine.id, name="3.0L V6", base_price=2000.00)
    opt_v8 = Option(category_id=cat_engine.id, name="5.0L V8", base_price=5000.00)
    db.session.add_all([opt_red, opt_black, opt_v6, opt_v8])
    db.session.flush()

    to_base_v6 = TrimOption(trim_id=trim_base.id, option_id=opt_v6.id, is_default=True)
    to_sport_v8 = TrimOption(trim_id=trim_sport.id, option_id=opt_v8.id, is_default=True)
    db.session.add_all([to_base_v6, to_sport_v8])

    rule1 = CompatibilityRule(
        car_id=car_vento.id,
        trigger_option_id=opt_v8.id,
        dependent_option_id=opt_red.id,
        rule_type=RuleType.REQUIRES
    )
    db.session.add(rule1)

    # Створюємо єдиного адміна
    admin = User(
        email="admin@ventorosso.com",
        password_hash=generate_password_hash("admin123"),
        role="ADMIN",
        first_name="Admin",
        last_name="User"
    )
    db.session.add(admin)

    db.session.commit()
    return car_vento, [trim_base, trim_sport], [opt_red, opt_black, opt_v6, opt_v8]

def generate_historical_data(trims, options, num_users=500, num_orders=2000, days_back=730):
    """Генерує клієнтів та історію їхніх замовлень"""
    print(f"👥 Створення {num_users} фейкових клієнтів...")

    # Генеруємо хеш лише один раз для швидкодії
    dummy_password = generate_password_hash("client123")
    users = []

    end_date = datetime.utcnow()
    start_date = end_date - timedelta(days=days_back)

    for _ in range(num_users):
        user_created_at = fake.date_time_between(start_date=start_date, end_date=end_date)
        user = User(
            email=fake.unique.email(),
            password_hash=dummy_password,
            role="CLIENT",
            first_name=fake.first_name(),
            last_name=fake.last_name(),
            phone=fake.phone_number(),
            created_at=user_created_at
        )
        users.append(user)

    db.session.add_all(users)
    db.session.commit()

    print(f"📦 Генерація {num_orders} замовлень (це може зайняти хвилину)...")

    # Вибираємо тільки що створених користувачів
    all_clients = User.query.filter_by(role="CLIENT").all()

    orders_batch = []
    options_batch = []

    for i in range(num_orders):
        # Випадковий клієнт та комплектація
        client = random.choice(all_clients)
        trim = random.choice(trims)

        # Замовлення не може бути створене раніше, ніж зареєструвався клієнт
        order_date = fake.date_time_between(start_date=client.created_at, end_date=end_date)

        # Логіка статусів
        days_since_order = (end_date - order_date).days
        if days_since_order > 30:
            status = random.choices(
                [OrderStatus.COMPLETED, OrderStatus.CANCELLED],
                weights=[0.85, 0.15]
            )[0]
        else:
            status = random.choices(
                [OrderStatus.PENDING, OrderStatus.IN_PRODUCTION, OrderStatus.READY, OrderStatus.COMPLETED],
                weights=[0.3, 0.4, 0.2, 0.1]
            )[0]

        # --- ДЕЛЕГУВАННЯ ПІДРАХУНКУ СЕРВІСУ ---
        selected_options = random.sample(options, k=random.randint(1, 3))
        selected_option_ids = [opt.id for opt in selected_options]

        price_data = PriceCalculator.calculate_price(
            car_id=trim.car_id,
            trim_id=trim.id,
            selected_option_ids=selected_option_ids
        )

        # Запобіжник на випадок, якщо калькулятор не знайшов зв'язку
        if not price_data:
            continue

        total_price = price_data['total_price']
        # --------------------------------------

        order = Order(
            user_id=client.id,
            trim_id=trim.id,
            total_price=total_price,
            status=status,
            created_at=order_date
        )
        orders_batch.append(order)

        # Додаємо в базу кожні 100 замовлень
        if len(orders_batch) == 100:
            db.session.add_all(orders_batch)
            db.session.flush()  # Отримуємо order.id

            # Прив'язуємо опції до замовлень, використовуючи ціни з калькулятора
            for o in orders_batch:
                # Шукаємо правильну ціну для кожної опції (імітуємо логіку)
                o_options = random.sample(options, k=random.randint(1, 3))
                for opt in o_options:
                    order_opt = OrderOption(
                        order_id=o.id,
                        option_id=opt.id,
                        fixed_price=opt.base_price  # В ідеалі тут має бути override_price, але для seed цього достатньо
                    )
                    options_batch.append(order_opt)

            db.session.add_all(options_batch)
            db.session.commit()

            orders_batch = []
            options_batch = []
            print(f"   ... згенеровано {i + 1} / {num_orders}")

    # Зберігаємо залишки
    if orders_batch:
        db.session.add_all(orders_batch)
        db.session.commit()

    print("✅ Історичні дані успішно згенеровано! База готова до аналітики.")


if __name__ == "__main__":
    with app.app_context():
        print("🧹 Очищення бази даних...")
        db.drop_all()
        db.create_all()

        car, trims, options = setup_catalog()
        generate_historical_data(trims, options)