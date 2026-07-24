from flask import Blueprint, jsonify

from services.analytics_service import AnalyticsService

analytics_bp = Blueprint('analytics_bp', __name__)


@analytics_bp.route('/api/analytics/summary', methods=['GET'])
def get_analytics_summary():
    """
    Returns a general summary of business metrics.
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
    Returns a predictive sales forecast for the next month.
    """
    forecast_data = AnalyticsService.get_sales_forecast()

    return jsonify({
        "status": "success",
        "data": forecast_data
    }), 200


@analytics_bp.route('/api/analytics/charts/sales-trend', methods=['GET'])
def get_sales_trend_chart():
    """
    Returns the generated sales trend chart in Base64 format.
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
    """
    Returns the generated option compatibility heatmap in Base64 format.
    """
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