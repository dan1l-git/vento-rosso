from pydantic import BaseModel

from enums.rule_type import RuleType

class CreateRuleRequest(BaseModel):
    trigger_option_id: int
    dependent_option_id: int
    rule_type: RuleType