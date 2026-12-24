from datetime import datetime, timezone

from extensions import db


class TrailCrossing(db.Model):

    __tablename__ = "trail_crossings"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    trail_id = db.Column(
        db.Integer,
        db.ForeignKey("trails.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    crossing_date = db.Column(
        db.Date,
        nullable=False
    )

    duration_minutes = db.Column(
        db.Integer,
        nullable=False
    )

    distance_km = db.Column(
        db.Float,
        nullable=False
    )

    weather = db.Column(
        db.String(20),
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

    __table_args__ = (
        db.CheckConstraint(
            "duration_minutes > 0",
            name="check_crossing_duration"
        ),
        db.CheckConstraint(
            "distance_km > 0",
            name="check_crossing_distance"
        ),
        db.CheckConstraint(
            "weather IN ('sunny', 'cloudy', 'rain', 'snow', 'fog')",
            name="check_crossing_weather"
        ),
    )

    def to_dict(self):

        return {
            "id": self.id,
            "user_id": self.user_id,
            "trail_id": self.trail_id,
            "crossing_date": self.crossing_date.isoformat(),
            "duration_minutes": self.duration_minutes,
            "distance_km": self.distance_km,
            "weather": self.weather,
            "image": self.image,
            "created_at": self.created_at.isoformat()
        }