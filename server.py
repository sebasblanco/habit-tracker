from flask import Flask, jsonify, request, send_from_directory

import db

app = Flask(__name__, static_folder="static", static_url_path="")
db.init_db()


@app.route("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


@app.route("/api/items", methods=["GET"])
def get_items():
    return jsonify(db.list_items())


@app.route("/api/items", methods=["POST"])
def post_item():
    name = (request.get_json(silent=True) or {}).get("name", "").strip()
    if not name:
        return jsonify({"error": "name is required"}), 400
    db.create_item(name)
    return jsonify(db.list_items()), 201


@app.route("/api/items/<int:item_id>", methods=["DELETE"])
def delete_item(item_id):
    db.delete_item(item_id)
    return jsonify(db.list_items())


@app.route("/api/items/<int:item_id>/toggle", methods=["POST"])
def toggle_item(item_id):
    db.toggle_today(item_id)
    return jsonify(db.list_items())


@app.route("/api/items/<int:item_id>/history", methods=["GET"])
def get_history(item_id):
    return jsonify(sorted(db.item_history(item_id)))


if __name__ == "__main__":
    app.run(debug=True, port=5000)
