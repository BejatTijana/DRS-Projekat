from datetime import datetime, timezone

from extensions import db


class Trail(db.Model):

    __tablename__ = "trails"

    id = db.Column(db.Integer, primary_key=True)

    author_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False
    )

    name = db.Column(db.String(150), nullable=False)

    mountain_massif = db.Column(
        db.String(150),
        nullable=False
    )

    trail_type = db.Column(
        db.String(50),
        nullable=False
    )

    distance_km = db.Column(db.Float, nullable=False)

    elevation_gain_m = db.Column(
        db.Integer,
        nullable=False
    )

    highest_point_m = db.Column(
        db.Integer,
        nullable=False
    )

    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)

    recommended_season = db.Column(
        db.String(100),
        nullable=False
    )

    departure_time = db.Column(
        db.String(20),
        nullable=False
    )

    estimated_duration_minutes = db.Column(
        db.Integer,
        nullable=False
    )

    difficulty = db.Column(
        db.String(20),
        nullable=False
    )

    recommended_group_size = db.Column(
        db.Integer,
        nullable=False
    )

    equipment = db.Column(db.Text, nullable=False)

    route_description = db.Column(
        db.Text,
        nullable=False
    )

    image = db.Column(db.String(255), nullable=True)

    is_marked = db.Column(
        db.Boolean,
        nullable=False,
        default=False
    )

    has_water_source = db.Column(
        db.Boolean,
        nullable=False,
        default=False
    )

    has_mountain_hut = db.Column(
        db.Boolean,
        nullable=False,
        default=False
    )

    child_friendly = db.Column(
        db.Boolean,
        nullable=False,
        default=False
    )

    pets_allowed = db.Column(
        db.Boolean,
        nullable=False,
        default=False
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )

    __table_args__ = (
        db.CheckConstraint(
            "distance_km > 0",
            name="check_trail_distance"
        ),
        db.CheckConstraint(
            "elevation_gain_m >= 0",
            name="check_trail_elevation"
        ),
        db.CheckConstraint(
            "latitude BETWEEN -90 AND 90",
            name="check_trail_latitude"
        ),
        db.CheckConstraint(
            "longitude BETWEEN -180 AND 180",
            name="check_trail_longitude"
        ),
        db.CheckConstraint(
            "estimated_duration_minutes > 0",
            name="check_trail_duration"
        ),
        db.CheckConstraint(
            "recommended_group_size > 0",
            name="check_trail_group_size"
        ),
        db.CheckConstraint(
            "difficulty IN ('easy', 'medium', 'demanding')",
            name="check_trail_difficulty"
        ),
    )

    def to_dict(self):

        return {
            "id": self.id,
            "author_id": self.author_id,
            "name": self.name,
            "mountain_massif": self.mountain_massif,
            "trail_type": self.trail_type,
            "distance_km": self.distance_km,
            "elevation_gain_m": self.elevation_gain_m,
            "highest_point_m": self.highest_point_m,
            "latitude": self.latitude,
            "longitude": self.longitude,
            "recommended_season": self.recommended_season,
            "departure_time": self.departure_time,
            "estimated_duration_minutes":
                self.estimated_duration_minutes,
            "difficulty": self.difficulty,
            "recommended_group_size":
                self.recommended_group_size,
            "equipment": self.equipment,
            "route_description": self.route_description,
            "image": self.image,
            "is_marked": self.is_marked,
            "has_water_source": self.has_water_source,
            "has_mountain_hut": self.has_mountain_hut,
            "child_friendly": self.child_friendly,
            "pets_allowed": self.pets_allowed,
            "created_at": self.created_at.isoformat()
        }