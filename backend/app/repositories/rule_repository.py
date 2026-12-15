from app.repositories.base_repository import BaseRepository


class RuleRepository(BaseRepository):
    collection_name, id_field = "brand_process_rules", "rule_id"
