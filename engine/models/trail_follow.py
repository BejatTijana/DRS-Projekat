from datetime import datetime, timezone

from extensions import db


class TrailFollow(db.Model):
    __tablename__ = "trail_follows"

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
        nullable=False,
        index=True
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
            name="unique_user_trail_follow"
        ),
    )

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "trail_id": self.trail_id,
            "created_at": self.created_at.isoformat()
        }