from datetime import datetime, timezone

from extensions import db


class Rating(db.Model):
    __tablename__ = "ratings"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False
    )

    trail_id = db.Column(
        db.Integer,
        db.ForeignKey("trails.id", ondelete="CASCADE"),
        nullable=False
    )

    value = db.Column(
        db.Integer,
        nullable=False
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )

    __table_args__ = (
        db.UniqueConstraint(
            "user_id",
            "trail_id",
            name="unique_user_trail_rating"
        ),
        db.CheckConstraint(
            "value BETWEEN 1 AND 5",
            name="check_rating_value"
        ),
    )

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "trail_id": self.trail_id,
            "value": self.value,
            "created_at": self.created_at.isoformat()
        }