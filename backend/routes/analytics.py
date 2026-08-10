from flask import Blueprint, jsonify

from services.analytics_service import AnalyticsService
from utils.decorators import admin_required

from flask_pydantic import validate
from schemas.analytics_schemas import UpdateTargetRequest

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

@analytics_bp.route('/api/analytics/revenue-timeseries', methods=['GET'])
def get_revenue_timeseries():
    """
    Returns raw monthly revenue points for the frontend's interactive line chart.
    """
    data = AnalyticsService.get_revenue_timeseries()

    if not data:
        return jsonify({
            "status": "error",
            "message": "Немає даних для побудови графіка"
        }), 404

    return jsonify({
        "status": "success",
        "data": data
    }), 200

@analytics_bp.route('/api/analytics/target', methods=['PATCH'])
@admin_required()
@validate(body=UpdateTargetRequest)
def update_target(body: UpdateTargetRequest):
    """Admin-editable monthly revenue target — persisted in analytics_targets."""
    AnalyticsService.set_target(body.monthly_target)
    data = AnalyticsService.get_revenue_vs_target()

    return jsonify({
        "status": "success",
        "data": data
    }), 200

@analytics_bp.route('/api/analytics/revenue-vs-target', methods=['GET'])
def get_revenue_vs_target():
    """
    Returns current month's revenue against the fixed monthly target.
    """
    data = AnalyticsService.get_revenue_vs_target()

    if not data:
        return jsonify({
            "status": "error",
            "message": "Немає даних для розрахунку прогресу цілі"
        }), 404

    return jsonify({
        "status": "success",
        "data": data
    }), 200

@analytics_bp.route('/api/analytics/public-stats', methods=['GET'])
def get_public_stats():
    return jsonify({"status": "success", "data": AnalyticsService.get_public_stats()}), 200