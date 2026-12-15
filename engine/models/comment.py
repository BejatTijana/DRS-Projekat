from datetime import datetime, timezone

from extensions import db


class Comment(db.Model):
    __tablename__ = "comments"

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

    title = db.Column(
        db.String(150),
        nullable=False
    )

    text = db.Column(
        db.Text,
        nullable=False
    )

    image = db.Column(
        db.String(255),
        nullable=True
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "trail_id": self.trail_id,
            "title": self.title,
            "text": self.text,
            "image": self.image,
            "created_at": self.created_at.isoformat()
        }