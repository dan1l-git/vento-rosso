from database import db
from enums.rule_type import RuleType

class CompatibilityRule(db.Model):
    __tablename__ = 'compatibility_rules'
    id = db.Column(db.Integer, primary_key=True)
    car_id = db.Column(db.Integer, db.ForeignKey('cars.id'), nullable=False)
    trigger_option_id = db.Column(db.Integer, db.ForeignKey('options.id'), nullable=False)
    dependent_option_id = db.Column(db.Integer, db.ForeignKey('options.id'), nullable=False)
    rule_type = db.Column(db.Enum(RuleType), nullable=False)

    trigger_option = db.relationship('Option', foreign_keys=[trigger_option_id])
    dependent_option = db.relationship('Option', foreign_keys=[dependent_option_id])