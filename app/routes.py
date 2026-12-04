from flask import Blueprint, jsonify

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def index():
    return jsonify({
        "sistema": "CPM-JIUJITSU",
        "status": "operacional",
        "fase": 1
    }), 200
