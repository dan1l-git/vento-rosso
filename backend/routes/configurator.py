from flask import Blueprint, jsonify

from services.price_calculator import PriceCalculator
from services.rule_engine import RuleEngine

from flask_pydantic import validate
from schemas.configurator_schemas import ValidateConfigurationRequest

configurator_bp = Blueprint('configurator', __name__)

@configurator_bp.route('/validate', methods=['POST'])
@validate(body=ValidateConfigurationRequest)
def validate_and_calculate(body: ValidateConfigurationRequest):
    is_valid, errors = RuleEngine.validate_configuration(body.selected_options, body.car_id)
    if not is_valid:
        return jsonify({"status": "invalid", "errors": errors}), 400

    price_data = PriceCalculator.calculate_price(body.car_id, body.trim_id, body.selected_options)
    if not price_data:
        return jsonify({"error": "Invalid car_id or trim_id combination"}), 404

    return jsonify({
        "status": "valid",
        "message": "Configuration is valid and ready for checkout",
        "pricing": price_data
    }), 200

