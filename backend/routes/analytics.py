from flask import Blueprint, jsonify
from services.analytics_service import AnalyticsService

analytics_bp = Blueprint('analytics_bp', __name__)


@analytics_bp.route('/api/analytics/summary', methods=['GET'])
def get_analytics_summary():
    """
    Повертає загальне зведення бізнес-метрик.
    """
    financials = AnalyticsService.get_financial_summary()
    cohort = AnalyticsService.get_cohort_analysis()

    return jsonify({
        "status": "success",
        "data": {
            "financials": financials,
            "cohort": cohort
        }
    }), 200


@analytics_bp.route('/api/analytics/forecast', methods=['GET'])
def get_sales_forecast():
    """
    Повертає предиктивний прогноз продажів на наступний місяць.
    """
    forecast_data = AnalyticsService.get_sales_forecast()

    return jsonify({
        "status": "success",
        "data": forecast_data
    }), 200