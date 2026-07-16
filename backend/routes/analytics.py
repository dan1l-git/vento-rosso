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

@analytics_bp.route('/api/analytics/charts/sales-trend', methods=['GET'])
def get_sales_trend_chart():
    """
    Повертає згенерований графік продажів у форматі Base64.
    """
    chart_base64 = AnalyticsService.generate_sales_trend_chart()

    if not chart_base64:
        return jsonify({
            "status": "error",
            "message": "Немає даних для побудови графіка"
        }), 404

    return jsonify({
        "status": "success",
        "data": {
            "chart_type": "sales_trend",
            "image_base64": chart_base64,
            "mime_type": "image/png"
        }
    }), 200

@analytics_bp.route('/api/analytics/charts/options-heatmap', methods=['GET'])
def get_options_heatmap_chart():
    """Повертає згенеровану теплову карту сумісності опцій у форматі Base64."""
    chart_base64 = AnalyticsService.generate_options_heatmap_chart()

    if not chart_base64:
        return jsonify({
            "status": "error",
            "message": "Немає даних для побудови теплової карти"
        }), 404

    return jsonify({
        "status": "success",
        "data": {
            "chart_type": "options_heatmap",
            "image_base64": chart_base64,
            "mime_type": "image/png"
        }
    }), 200