from datetime import datetime, timezone

from werkzeug.security import generate_password_hash, check_password_hash

from extensions import db


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)

    first_name = db.Column(db.String(100), nullable=False)
    last_name = db.Column(db.String(100), nullable=False)

    email = db.Column(
        db.String(255),
        unique=True,
        nullable=False
    )

    password_hash = db.Column(db.String(255), nullable=False)

    birth_date = db.Column(db.Date, nullable=False)
    gender = db.Column(db.String(30), nullable=False)

    country = db.Column(db.String(100), nullable=False)
    street = db.Column(db.String(150), nullable=False)
    street_number = db.Column(db.String(20), nullable=False)

    role = db.Column(
        db.String(20),
        nullable=False,
        default="hiker"
    )

    profile_image = db.Column(db.String(255), nullable=True)

    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        return {
            "id": self.id,
            "first_name": self.first_name,
            "last_name": self.last_name,
            "email": self.email,
            "birth_date": self.birth_date.isoformat(),
            "gender": self.gender,
            "country": self.country,
            "street": self.street,
            "street_number": self.street_number,
            "role": self.role,
            "profile_image": self.profile_image,
            "created_at": self.created_at.isoformat()
        }