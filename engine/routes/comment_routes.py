from pathlib import Path

from flask import (
    Blueprint,
    request,
    jsonify,
    current_app
)

from flask_jwt_extended import (
    jwt_required,
    current_user
)

from redis.exceptions import RedisError

from extensions import db

from models.trail import Trail
from models.comment import Comment
from models.user import User

from services.image_service import save_image
from services.email_service import notify_new_comment


comment_bp = Blueprint(
    "comments",
    __name__,
    url_prefix="/api/trails"
)


def remove_comment_image(image_path):

    if not image_path:
        return

    try:
        (
            Path(current_app.root_path)
            / "uploads"
            / image_path
        ).unlink(missing_ok=True)

    except OSError:
        current_app.logger.exception(
            "Failed to remove comment image."
        )


@comment_bp.route(
    "/<int:trail_id>/comments",
    methods=["POST"]
)
@jwt_required()
def add_comment(trail_id):

    trail = db.session.get(Trail, trail_id)

    if trail is None:
        return jsonify({
            "message": "Trail not found."
        }), 404

    if current_user.role not in ("hiker", "author"):
        return jsonify({
            "message": "Access denied."
        }), 403

    if trail.author_id == current_user.id:
        return jsonify({
            "message": "You cannot comment on your own trail."
        }), 403

    if request.mimetype == "multipart/form-data":
        data = request.form.to_dict()

    else:
        data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "message": "Invalid request."
        }), 400

    title = data.get("title")
    text = data.get("text")

    if (
        not isinstance(title, str)
        or not title.strip()
        or len(title.strip()) > 150
    ):
        return jsonify({
            "message": "Invalid comment title."
        }), 400

    if (
        not isinstance(text, str)
        or not text.strip()
        or len(text.strip()) > 5000
    ):
        return jsonify({
            "message": "Invalid comment text."
        }), 400

    image_path = None

    try:
        file = request.files.get("image")

        if file and file.filename:
            image_path = save_image(
                file,
                "comments"
            )

        comment = Comment(
            user_id=current_user.id,
            trail_id=trail_id,
            title=title.strip(),
            text=text.strip(),
            image=image_path
        )

        db.session.add(comment)
        db.session.commit()

    except ValueError as error:

        db.session.rollback()

        remove_comment_image(image_path)

        return jsonify({
            "message": str(error)
        }), 400

    except Exception:

        db.session.rollback()

        remove_comment_image(image_path)

        raise

    author = db.session.get(
        User,
        trail.author_id
    )

    if author is not None:

        commenter_name = (
            f"{current_user.first_name} "
            f"{current_user.last_name}"
        )

        try:
            notify_new_comment(
                recipient=author.email,
                commenter_name=commenter_name,
                trail_name=trail.name,
                comment_title=comment.title,
                comment_text=comment.text
            )

        except RedisError:
            current_app.logger.exception(
                "Failed to enqueue comment email."
            )

    return jsonify({
        "message": "Comment added successfully.",
        "comment": comment.to_dict()
    }), 201


@comment_bp.route(
    "/<int:trail_id>/comments",
    methods=["GET"]
)
@jwt_required()
def get_comments(trail_id):

    trail = db.session.get(Trail, trail_id)

    if trail is None:
        return jsonify({
            "message": "Trail not found."
        }), 404

    comments = Comment.query.filter_by(
        trail_id=trail_id
    ).order_by(
        Comment.created_at.desc(),
        Comment.id.desc()
    ).all()

    return jsonify([
        comment.to_dict()
        for comment in comments
    ]), 200