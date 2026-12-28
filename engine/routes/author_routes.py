from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required

from services.author_service import get_author_profile


author_bp = Blueprint(
    "authors",
    __name__,
    url_prefix="/api"
)


@author_bp.route(
    "/authors/<int:author_id>",
    methods=["GET"]
)
@jwt_required()
def author_profile(author_id):

    profile = get_author_profile(author_id)

    if profile is None:
        return jsonify({
            "message": "Author not found."
        }), 404

    return jsonify(profile), 200