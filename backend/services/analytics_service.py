import pandas as pd
from database import db
from sqlalchemy import text


class AnalyticsService:
    """Сервіс для обробки даних та бізнес-аналітики за допомогою Pandas."""

    @staticmethod
    def get_financial_summary() -> dict:
        """
        Розраховує ключові фінансові метрики на основі історії замовлень.
        """
        # Використовуємо raw SQL для швидкої вибірки тільки потрібних колонок
        query = text("""
                     SELECT id, total_price, status, created_at
                     FROM orders
                     """)

        # Завантажуємо дані з PostgreSQL прямо в Pandas DataFrame
        df = pd.read_sql_query(query, con=db.engine)

        if df.empty:
            return {"message": "Немає даних для аналізу"}

        # Фільтруємо тільки успішні замовлення для фінансових розрахунків
        completed_orders = df[df['status'] == 'COMPLETED']

        # Якщо успішних замовлень немає, повертаємо нулі
        if completed_orders.empty:
            return {
                "total_revenue": 0,
                "average_check": 0,
                "total_completed_orders": 0
            }

        # Рахуємо метрики (Pandas робить це миттєво завдяки векторизації)
        total_revenue = float(completed_orders['total_price'].sum())
        average_check = float(completed_orders['total_price'].mean())
        total_completed = int(completed_orders['id'].count())

        # Рахуємо розподіл за всіма статусами
        status_distribution = df['status'].value_counts().to_dict()

        return {
            "total_revenue": round(total_revenue, 2),
            "average_check": round(average_check, 2),
            "total_completed_orders": total_completed,
            "status_distribution": status_distribution
        }

    @staticmethod
    def get_cohort_analysis() -> dict:
        """
        Когортний аналіз: середній час (у днях) від реєстрації клієнта до його першого замовлення.
        """
        query = text("""
                     SELECT u.id as user_id, u.created_at as registered_at, o.created_at as ordered_at
                     FROM users u
                              JOIN orders o ON u.id = o.user_id
                     WHERE o.status != 'CANCELLED'
                     """)

        df = pd.read_sql_query(query, con=db.engine)

        if df.empty:
            return {"message": "Немає даних для когортного аналізу"}

        # Переконуємось, що колонки з датами мають тип datetime
        df['registered_at'] = pd.to_datetime(df['registered_at'])
        df['ordered_at'] = pd.to_datetime(df['ordered_at'])

        # Сортуємо за датою замовлення і залишаємо тільки ПЕРШЕ замовлення для кожного клієнта
        first_orders = df.sort_values('ordered_at').drop_duplicates(subset=['user_id'], keep='first').copy()

        # Вираховуємо різницю в днях
        first_orders['days_to_convert'] = (first_orders['ordered_at'] - first_orders['registered_at']).dt.days

        # Прибираємо аномалії (якщо через генератор Faker дата замовлення вийшла раніше реєстрації)
        first_orders = first_orders[first_orders['days_to_convert'] >= 0]

        average_conversion_days = float(first_orders['days_to_convert'].mean())

        return {
            "analyzed_users": int(first_orders['user_id'].nunique()),
            "average_days_to_first_order": round(average_conversion_days, 1)
        }