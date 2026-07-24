import base64
import io
import threading

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from sqlalchemy import text

from database import db

# Global lock for Matplotlib to prevent thread race conditions
chart_lock = threading.Lock()


class AnalyticsService:
    """Service for data processing and business analytics using Pandas."""

    @staticmethod
    def get_financial_summary() -> dict:
        """
        Calculates key financial metrics based on order history.
        """
        # Using raw SQL for fast retrieval of only required columns
        query = text("""
                     SELECT id, total_price, status, created_at
                     FROM orders
                     """)

        # Load data from PostgreSQL directly into a Pandas DataFrame
        df = pd.read_sql_query(query, con=db.engine)

        if df.empty:
            return {"message": "Немає даних для аналізу"}

        # Filter only successful orders for financial calculations
        completed_orders = df[df['status'] == 'COMPLETED']

        # If there are no successful orders, return zeros
        if completed_orders.empty:
            return {
                "total_revenue": 0,
                "average_check": 0,
                "total_completed_orders": 0
            }

        # Calculate metrics (Pandas does this instantly via vectorization)
        total_revenue = float(completed_orders['total_price'].sum())
        average_check = float(completed_orders['total_price'].mean())
        total_completed = int(completed_orders['id'].count())

        # Calculate the distribution across all statuses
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
        Cohort analysis: average time (in days) from client registration to their first order.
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

        # Ensure that the date columns are of datetime type
        df['registered_at'] = pd.to_datetime(df['registered_at'])
        df['ordered_at'] = pd.to_datetime(df['ordered_at'])

        # Sort by order date and keep only the FIRST order for each client
        first_orders = df.sort_values('ordered_at').drop_duplicates(subset=['user_id'], keep='first').copy()

        # Calculate the difference in days
        first_orders['days_to_convert'] = (first_orders['ordered_at'] - first_orders['registered_at']).dt.days

        # Remove anomalies (e.g., if Faker generated an order date earlier than registration)
        first_orders = first_orders[first_orders['days_to_convert'] >= 0]

        average_conversion_days = float(first_orders['days_to_convert'].mean())

        return {
            "analyzed_users": int(first_orders['user_id'].nunique()),
            "average_days_to_first_order": round(average_conversion_days, 1)
        }

    @classmethod
    def _get_monthly_revenue_series(cls):
        """
        Private method (DRY): retrieves successful orders from the DB,
        indexes by time, and groups revenue by month.
        Returns a Pandas Series or None.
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

        # Group by month and return the prepared Series
        return df['total_price'].resample('ME').sum()

    @classmethod
    def get_sales_forecast(cls) -> dict:
        """
        Generates a sales forecast based on trends (Simple Moving Average).
        """
        # Use our shared method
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
        Generates a sales trend chart using Seaborn and returns it as Base64.
        """
        # Use our shared method
        monthly_revenue = cls._get_monthly_revenue_series()

        if monthly_revenue is None:
            return None

        # Convert Series back to DataFrame for convenient plotting in Seaborn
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
        Generates a compatibility heatmap for options — how often clients
        choose specific additional options together in one order (Base64/PNG).
        """
        query = text("""
                     SELECT oo.order_id, o.name AS option_name
                     FROM order_options oo
                              JOIN options o ON oo.option_id = o.id
                     """)

        df = pd.read_sql_query(query, con=db.engine)

        if df.empty:
            return None

        # Create a co-occurrence matrix via self-merge on orders
        merged = df.merge(df, on='order_id')

        # Build the cross-tabulation matrix
        co_occurrence = pd.crosstab(merged['option_name_x'], merged['option_name_y'])

        with chart_lock:
            plt.figure(figsize=(9, 7))
            sns.set_theme(style="white")

            # Draw the heatmap using Seaborn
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

            # Write to memory buffer
            buf = io.BytesIO()
            plt.savefig(buf, format='png', dpi=100)
            plt.close()
            buf.seek(0)

        return base64.b64encode(buf.read()).decode('utf-8')