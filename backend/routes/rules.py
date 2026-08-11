from flask import Blueprint, jsonify

from utils.decorators import admin_required

from services.domain.rule_service import RuleService
from services.domain.car_exceptions import CarNotFoundError
from services.domain.rule_exceptions import InvalidRuleError, DuplicateRuleError, RuleNotFoundError

from flask_pydantic import validate
from schemas.rule_schemas import CreateRuleRequest

from dependency_injector.wiring import inject, Provide
from containers import Container

rules_bp = Blueprint('rules', __name__)

@rules_bp.route('/cars/<int:car_id>/rules', methods=['GET'])
@admin_required()
@inject
def list_rules_for_car(car_id, rule_service: RuleService = Provide[Container.rule_service]):
    return jsonify(rule_service.get_rules_for_car(car_id)), 200

@rules_bp.route('/cars/<int:car_id>/rules', methods=['POST'])
@admin_required()
@validate(body=CreateRuleRequest)
@inject
def create_rule(car_id, body: CreateRuleRequest, rule_service: RuleService = Provide[Container.rule_service]):
    try:
        new_rule = rule_service.create_rule(car_id, body.trigger_option_id, body.dependent_option_id, body.rule_type)
        return jsonify({"message": "Rule created", "rule_id": new_rule.id}), 201
    except CarNotFoundError:
        return jsonify({"error": "Car not found"}), 404
    except InvalidRuleError as e:
        return jsonify({"error": "Invalid rule", "details": str(e)}), 400
    except DuplicateRuleError as e:
        return jsonify({"error": "Rule already exists", "details": str(e)}), 409

@rules_bp.route('/rules/<int:rule_id>', methods=['DELETE'])
@admin_required()
@inject
def delete_rule(rule_id, rule_service: RuleService = Provide[Container.rule_service]):
    try:
        rule_service.delete_rule(rule_id)
        return jsonify({"message": "Rule deleted"}), 200
    except RuleNotFoundError:
        return jsonify({"error": "Rule not found"}), 404