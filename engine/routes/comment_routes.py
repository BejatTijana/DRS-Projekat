from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, current_user

from extensions import db
from models.trail import Trail
from models.comment import Comment


comment_bp = Blueprint(
    "comments",
    __name__,
    url_prefix="/api/trails"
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

    comment = Comment(
        user_id=current_user.id,
        trail_id=trail_id,
        title=title.strip(),
        text=text.strip()
    )

    db.session.add(comment)
    db.session.commit()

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
        Comment.created_at.desc()
    ).all()

    return jsonify([
        comment.to_dict()
        for comment in comments
    ]), 200