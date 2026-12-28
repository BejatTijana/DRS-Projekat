from pathlib import Path

from flask import (
    Blueprint,
    current_app,
    send_from_directory,
    jsonify
)


image_bp = Blueprint(
    "images",
    __name__,
    url_prefix="/api/images"
)


@image_bp.route(
    "/<category>/<filename>",
    methods=["GET"]
)
def get_image(category, filename):

    allowed_categories = (
        "profiles",
        "trails",
        "comments",
        "crossings"
    )

    if category not in allowed_categories:
        return jsonify({
            "message": "Invalid image category."
        }), 404

    directory = (
        Path(current_app.root_path)
        / "uploads"
        / category
    )

    return send_from_directory(
        directory,
        filename
    )