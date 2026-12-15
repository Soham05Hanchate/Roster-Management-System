from app.api.crud import build_crud_router
from app.schemas.roster import RosterRead, RosterEntryRead

router = build_crud_router("rosters", "rosters", "roster_id", RosterRead)
entries_router = build_crud_router("roster-entries", "roster-entries", "roster_entry_id", RosterEntryRead)
