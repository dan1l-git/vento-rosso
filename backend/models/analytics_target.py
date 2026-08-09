from datetime import datetime, timezone

from database import db

class AnalyticsTarget(db.Model):
    __tablename__ = 'analytics_targets'
    id = db.Column(db.Integer, primary_key=True)
    monthly_revenue_target = db.Column(db.Numeric(14, 2), nullable=False)
    updated_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )
