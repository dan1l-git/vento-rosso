import pandas as pd
from sqlalchemy import text

from database import db
from models import AnalyticsTarget


class AnalyticsService:
    """Service for data processing and business analytics using Pandas."""

    # Used only if the admin has never set a target yet (analytics_targets
    # is empty) — a sane starting point, not a hardcoded ceiling anymore.
    DEFAULT_MONTHLY_REVENUE_TARGET = 3000000.0

    @staticmethod
    def get_current_target() -> float:
        row = AnalyticsTarget.query.order_by(AnalyticsTarget.id.desc()).first()
        return float(row.monthly_revenue_target) if row else AnalyticsService.DEFAULT_MONTHLY_REVENUE_TARGET

    @staticmethod
    def set_target(new_target: float) -> float:
        row = AnalyticsTarget.query.order_by(AnalyticsTarget.id.desc()).first()
        if row:
            row.monthly_revenue_target = new_target
        else:
            row = AnalyticsTarget(monthly_revenue_target=new_target)
            db.session.add(row)
        db.session.commit()
        return float(row.monthly_revenue_target)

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
        forecast_period = (monthly_revenue.index[-1] + pd.DateOffset(months=1)).strftime('%Y-%m')

        last_month_actual = float(monthly_revenue.iloc[-1])
        previous_month_actual = float(monthly_revenue.iloc[-2])

        growth_rate = ((
                                   last_month_actual - previous_month_actual) / previous_month_actual) * 100 if previous_month_actual > 0 else 0.0

        return {
            "historical_data_months": len(monthly_revenue),
            "last_month_revenue": round(last_month_actual, 2),
            "next_month_forecast": round(next_month_forecast, 2),
            "forecast_period": forecast_period,
            "forecast_method": "Simple Moving Average (3-month window)",
            "mom_growth_percent": round(growth_rate, 2)
        }

    @classmethod
    def get_revenue_timeseries(cls) -> dict:
        """
        Raw monthly revenue points for the frontend's interactive line chart
        (replaces the old server-rendered PNG — same underlying series as
        get_sales_forecast(), just returned as JSON instead of drawn).
        """
        monthly_revenue = cls._get_monthly_revenue_series()

        if monthly_revenue is None:
            return None

        series = [
            {"month": month.strftime('%Y-%m'), "revenue": round(float(revenue), 2)}
            for month, revenue in monthly_revenue.items()
        ]
        return {"series": series}

    @classmethod
    def get_revenue_vs_target(cls) -> dict:
        """
        Current month's revenue against the fixed monthly target — feeds the
        Revenue vs Target gauge (replaces the removed options co-occurrence
        heatmap).
        """
        monthly_revenue = cls._get_monthly_revenue_series()

        if monthly_revenue is None or monthly_revenue.empty:
            return None

        current_period = monthly_revenue.index[-1]
        actual = float(monthly_revenue.iloc[-1])
        target = cls.get_current_target()
        percent_of_target = round((actual / target) * 100, 1) if target > 0 else 0.0

        if percent_of_target >= 70:
            status = "on_track"
        elif percent_of_target >= 40:
            status = "at_risk"
        else:
            status = "off_track"

        return {
            "target": target,
            "actual": round(actual, 2),
            "percent_of_target": percent_of_target,
            "period": current_period.strftime('%Y-%m'),
            "status": status
        }

    @staticmethod
    def get_public_stats() -> dict:
        query = text("""
                     SELECT COUNT(*) AS cars_sold, COUNT(DISTINCT user_id) AS happy_owners
                     FROM orders
                     WHERE status = 'COMPLETED'
                     """)
        row = db.session.execute(query).mappings().first()
        return {"cars_sold": int(row['cars_sold']), "happy_owners": int(row['happy_owners'])}
