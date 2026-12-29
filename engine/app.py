import redis

from flask import Flask, jsonify
from flask_cors import CORS
from sqlalchemy import text

from config import Config
from extensions import db, jwt, sock

from models.user import User
from models.role_request import RoleRequest
from models.trail import Trail
from models.comment import Comment
from models.rating import Rating
from models.favorite import Favorite
from models.trail_crossing import TrailCrossing
from models.notification import Notification
from models.trail_follow import TrailFollow

from routes.auth_routes import auth_bp
from routes.admin_routes import admin_bp
from routes.user_routes import user_bp
from routes.trail_routes import trail_bp
from routes.comment_routes import comment_bp
from routes.interaction_routes import interaction_bp
from routes.crossing_routes import crossing_bp
from routes.notification_routes import notification_bp
from routes.follow_routes import follow_bp
from routes.author_routes import author_bp
from routes.websocket_routes import register_websocket_routes
from routes.image_routes import image_bp
from routes.weather_routes import weather_bp

from services.auth_service import is_token_revoked


def create_app():
    app = Flask(__name__)

    app.config.from_object(Config)

    CORS(app)

    db.init_app(app)
    jwt.init_app(app)
    sock.init_app(app)

    with app.app_context():
        db.create_all()

    redis_client = redis.Redis.from_url(
        app.config["REDIS_URL"],
        decode_responses=True
    )

    app.extensions["redis_client"] = redis_client

    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(user_bp)
    app.register_blueprint(trail_bp)
    app.register_blueprint(comment_bp)
    app.register_blueprint(interaction_bp)
    app.register_blueprint(image_bp)
    app.register_blueprint(crossing_bp)
    app.register_blueprint(weather_bp)
    app.register_blueprint(notification_bp)
    app.register_blueprint(follow_bp)
    app.register_blueprint(author_bp)

    register_websocket_routes(app)

    @jwt.token_in_blocklist_loader
    def check_if_token_revoked(jwt_header, jwt_payload):
        return is_token_revoked(jwt_payload["jti"])

    @jwt.user_lookup_loader
    def load_user(jwt_header, jwt_payload):
        user_id = jwt_payload["sub"]

        return db.session.get(User, int(user_id))

    @jwt.user_lookup_error_loader
    def user_lookup_error(jwt_header, jwt_payload):
        return jsonify({
            "message": "User no longer exists."
        }), 401

    @app.route("/", methods=["GET"])
    def index():
        return jsonify({
            "message": "DRS Engine is running"
        })

    @app.route("/api/health", methods=["GET"])
    def health():
        database_status = False
        redis_status = False

        try:
            db.session.execute(text("SELECT 1"))
            database_status = True
        except Exception:
            db.session.rollback()

        try:
            redis_status = bool(redis_client.ping())
        except redis.exceptions.RedisError:
            pass

        healthy = database_status and redis_status

        return jsonify({
            "engine": True,
            "database": database_status,
            "redis": redis_status
        }), 200 if healthy else 503

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)