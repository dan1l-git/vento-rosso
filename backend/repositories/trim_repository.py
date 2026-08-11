from models import Trim, TrimOption
from .base_repository import BaseRepository

class TrimRepository(BaseRepository):
    def __init__(self, session):
        super().__init__(Trim, session)

    def check_option_linked(self, trim_id, option_id):
        """Check if the option is already linked to the trim."""
        return TrimOption.query.filter_by(trim_id=trim_id, option_id=option_id).first()

    def link_option(self, trim_id, option_id, is_default=False, override_price=None):
        """Create M:N relationship between Trim and Option."""
        new_link = TrimOption(
            trim_id=trim_id,
            option_id=option_id,
            is_default=is_default,
            override_price=override_price
        )
        return self.save(new_link)

    def unlink_option(self, link):
        """Remove an existing Trim<->Option link (delete the join row itself)."""
        self.delete(link)

    def reorder(self, car_id, ordered_ids):
        trims_by_id = {t.id: t for t in Trim.query.filter_by(car_id=car_id).all()}
        for index, trim_id in enumerate(ordered_ids):
            trim = trims_by_id.get(trim_id)
            if trim is not None:
                trim.sort_order = index
        self.session.commit()