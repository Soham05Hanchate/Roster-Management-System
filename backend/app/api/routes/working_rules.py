from app.api.crud import build_crud_router
from app.schemas.working_rule import WorkingRuleCreate

router = build_crud_router("working-rules", "working-rules", "rule_id", WorkingRuleCreate)
