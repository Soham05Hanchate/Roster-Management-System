from app.repositories.base_repository import BaseRepository


class HolidayRepository(BaseRepository):
    collection_name, id_field = "public_holidays", "holiday_id"
