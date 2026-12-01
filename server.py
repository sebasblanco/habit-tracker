import os
from datetime import timedelta
from functools import wraps

from flask import Flask, jsonify, request, send_from_directory, render_template, redirect, url_for, session
from werkzeug.security import generate_password_hash, check_password_hash

import db

app = Flask(__name__, static_folder="static", static_url_path="")
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-insecure-key-change-in-production")
# Stay logged in across visits instead of the session cookie expiring when
# the browser closes — combined with `session.permanent = True` on login.
app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(days=365)
app.config["SESSION_COOKIE_SECURE"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
db.init_db()


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("user_id"):
            if request.path.startswith("/api/"):
                return jsonify({"error": "not authenticated"}), 401
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper


# ---------- auth ----------

@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        username = request.form.get("username", "").strip().lower()
        password = request.form.get("password", "")
        if not username or not password:
            return render_template("signup.html", error="Username and password are required.")
        if db.get_user_by_username(username):
            return render_template("signup.html", error="That username is already taken.")
        user_id = db.create_user(username, generate_password_hash(password))
        session.permanent = True
        session["user_id"] = user_id
        return redirect(url_for("index"))
    return render_template("signup.html", error=None)


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip().lower()
        password = request.form.get("password", "")
        user = db.get_user_by_username(username)
        if not user or not check_password_hash(user["password_hash"], password):
            return render_template("login.html", error="Incorrect username or password.")
        session.permanent = True
        session["user_id"] = user["id"]
        return redirect(url_for("index"))
    return render_template("login.html", error=None)


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("login"))


# ---------- app ----------

@app.route("/")
@login_required
def index():
    return send_from_directory(app.static_folder, "index.html")


@app.route("/api/me", methods=["GET"])
@login_required
def get_me():
    user = db.get_user_by_id(session["user_id"])
    return jsonify({"username": user["username"] if user else None})


@app.route("/api/items", methods=["GET"])
@login_required
def get_items():
    return jsonify(db.list_items(session["user_id"]))


@app.route("/api/items", methods=["POST"])
@login_required
def post_item():
    name = (request.get_json(silent=True) or {}).get("name", "").strip()
    if not name:
        return jsonify({"error": "name is required"}), 400
    db.create_item(session["user_id"], name)
    return jsonify(db.list_items(session["user_id"])), 201


@app.route("/api/items/<int:item_id>", methods=["DELETE"])
@login_required
def delete_item(item_id):
    db.delete_item(session["user_id"], item_id)
    return jsonify(db.list_items(session["user_id"]))


@app.route("/api/items/<int:item_id>/toggle", methods=["POST"])
@login_required
def toggle_item(item_id):
    db.toggle_today(session["user_id"], item_id)
    return jsonify(db.list_items(session["user_id"]))


@app.route("/api/items/<int:item_id>/history", methods=["GET"])
@login_required
def get_history(item_id):
    return jsonify(sorted(db.item_history(session["user_id"], item_id)))


if __name__ == "__main__":
    app.run(debug=True, port=5000)
