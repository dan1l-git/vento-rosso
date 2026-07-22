import pandas as pd
from database import db
from sqlalchemy import text
import io
import base64
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
import threading

# Глобальний замок для Matplotlib
chart_lock = threading.Lock()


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

    @classmethod
    def _get_monthly_revenue_series(cls):
        """
        Приватний метод (DRY): витягує успішні замовлення з БД,
        індексує за часом і групує виручку по місяцях.
        Повертає Pandas Series або None.
        """
        query = text("""
                     SELECT total_price, created_at
                     FROM orders
                     WHERE status = 'COMPLETED'
                     """)

        df = pd.read_sql_query(query, con=db.engine)

        if df.empty:
            return None

        df['created_at'] = pd.to_datetime(df['created_at'])
        df.set_index('created_at', inplace=True)

        # Групуємо і повертаємо готовий Series
        return df['total_price'].resample('ME').sum()

    @classmethod
    def get_sales_forecast(cls) -> dict:
        """
        Генерує прогноз продажів на основі трендів (Simple Moving Average).
        """
        # Використовуємо наш спільний метод
        monthly_revenue = cls._get_monthly_revenue_series()

        if monthly_revenue is None or len(monthly_revenue) < 3:
            return {"message": "Для прогнозу потрібно мінімум 3 місяці історії продажів"}

        sma_3 = monthly_revenue.rolling(window=3).mean()
        next_month_forecast = float(sma_3.iloc[-1])

        last_month_actual = float(monthly_revenue.iloc[-1])
        previous_month_actual = float(monthly_revenue.iloc[-2])

        growth_rate = ((
                                   last_month_actual - previous_month_actual) / previous_month_actual) * 100 if previous_month_actual > 0 else 0.0

        return {
            "historical_data_months": len(monthly_revenue),
            "last_month_revenue": round(last_month_actual, 2),
            "next_month_forecast": round(next_month_forecast, 2),
            "forecast_method": "Simple Moving Average (3-month window)",
            "mom_growth_percent": round(growth_rate, 2)
        }

    @classmethod
    def generate_sales_trend_chart(cls) -> str:
        """
        Генерує графік тренду продажів за допомогою Seaborn та повертає його як Base64.
        """
        # Використовуємо наш спільний метод
        monthly_revenue = cls._get_monthly_revenue_series()

        if monthly_revenue is None:
            return None

        # Перетворюємо Series назад у DataFrame для зручного малювання в Seaborn
        revenue_df = monthly_revenue.reset_index()

        with chart_lock:
            plt.figure(figsize=(10, 5))
            sns.set_theme(style="whitegrid")

            ax = sns.lineplot(
                data=revenue_df,
                x='created_at',
                y='total_price',
                marker='o',
                color='#dc3545',
                linewidth=2.5
            )

            plt.title('Динаміка доходу по місяцях', fontsize=16, pad=15)
            plt.xlabel('Дата', fontsize=12)
            plt.ylabel('Дохід (USD)', fontsize=12)
            plt.xticks(rotation=45)
            plt.tight_layout()

            buf = io.BytesIO()
            plt.savefig(buf, format='png', dpi=100)
            plt.close()
            buf.seek(0)

        return base64.b64encode(buf.read()).decode('utf-8')

    @staticmethod
    def generate_options_heatmap_chart() -> str:
        """
        Генерує теплову карту (Heatmap) сумісності опцій — як часто клієнти
        обирають певні додаткові опції разом в одному замовленні (Base64/PNG).
        """
        query = text("""
                     SELECT oo.order_id, o.name AS option_name
                     FROM order_options oo
                              JOIN options o ON oo.option_id = o.id
                     """)

        df = pd.read_sql_query(query, con=db.engine)

        if df.empty:
            return None

        # Створюємо матрицю спільного вибору через self-merge по замовленнях
        merged = df.merge(df, on='order_id')

        # Будуємо таблицю спряженості (cross-tabulation/co-occurrence matrix)
        co_occurrence = pd.crosstab(merged['option_name_x'], merged['option_name_y'])

        with chart_lock:
            plt.figure(figsize=(9, 7))
            sns.set_theme(style="white")

            # Малюємо теплову карту за допомогою Seaborn
            sns.heatmap(
                co_occurrence,
                annot=True,
                fmt="d",
                cmap="YlOrRd",
                square=True,
                cbar_kws={'label': 'Кількість спільних замовлень'}
            )

            plt.title('Матриця сумісності та спільного вибору опцій (Co-occurrence)', fontsize=14, pad=15)
            plt.xlabel('Обрана опція', fontsize=11)
            plt.ylabel('Обрана опція', fontsize=11)
            plt.xticks(rotation=45, ha='right')
            plt.tight_layout()

            # Запис у буфер пам'яті
            buf = io.BytesIO()
            plt.savefig(buf, format='png', dpi=100)
            plt.close()
            buf.seek(0)

        return base64.b64encode(buf.read()).decode('utf-8')