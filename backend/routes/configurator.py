from flask import Blueprint, jsonify, request

from services.price_calculator import PriceCalculator
from services.rule_engine import RuleEngine

configurator_bp = Blueprint('configurator', __name__)

@configurator_bp.route('/validate', methods=['POST'])
def validate_and_calculate():
    data = request.get_json()
    car_id = data.get('car_id')
    trim_id = data.get('trim_id')
    selected_options = data.get('selected_options', [])

    if not car_id or not trim_id:
        return jsonify({"error": "Missing required fields: car_id, trim_id"}), 400

    is_valid, errors = RuleEngine.validate_configuration(selected_options)
    if not is_valid:
        return jsonify({"status": "invalid", "errors": errors}), 400

    price_data = PriceCalculator.calculate_price(car_id, trim_id, selected_options)
    if not price_data:
        return jsonify({"error": "Invalid car_id or trim_id combination"}), 404

    return jsonify({
        "status": "valid",
        "message": "Configuration is valid and ready for checkout",
        "pricing": price_data
    }), 200

