import logging
import os
from functools import wraps
from flask import Flask, render_template, request, jsonify, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from ai.sentiment import analyze_sentiment
from ai.response import generate_response
from ai.safety import check_safety, get_safety_response
from database.database import init_db, save_chat, get_chat_history
from database.users import init_users_db, create_user, get_user

logging.basicConfig(level=logging.ERROR)

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "mindcare-dev-secret-key-change-in-prod")

MAX_MESSAGE_LENGTH = 1000

init_db()
init_users_db()


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "username" not in session:
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


@app.route("/")
def landing():
    if "username" in session:
        return redirect(url_for("dashboard"))
    return render_template("landing.html")


@app.route("/dashboard")
@login_required
def dashboard():
    return render_template("index.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if "username" in session:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = get_user(username)
        if user and check_password_hash(user["password"], password):
            session["username"] = username
            return redirect(url_for("dashboard"))
        flash("Invalid username or password.", "error")
    return render_template("login.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if "username" in session:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirm  = request.form.get("confirm", "")
        if not username or not password:
            flash("Username and password are required.", "error")
        elif len(username) < 3:
            flash("Username must be at least 3 characters.", "error")
        elif len(password) < 6:
            flash("Password must be at least 6 characters.", "error")
        elif password != confirm:
            flash("Passwords do not match.", "error")
        elif get_user(username):
            flash("Username already taken. Please choose another.", "error")
        else:
            create_user(username, generate_password_hash(password))
            flash("Account created! Please sign in.", "success")
            return redirect(url_for("login"))
    return render_template("register.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/api/chat", methods=["POST"])
@login_required
def chat():
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "Invalid or missing JSON body."}), 400

    message = data.get("message", "").strip()
    if not message:
        return jsonify({"error": "Message cannot be empty."}), 400

    # Reject messages that exceed the length limit
    if len(message) > MAX_MESSAGE_LENGTH:
        return jsonify({
            "error": f"Message is too long. Please keep it under {MAX_MESSAGE_LENGTH} characters."
        }), 400

    safety = check_safety(message)
    if safety["is_crisis"]:
        bot_response = get_safety_response()
        save_chat(message, "Negative", "Sad", 1.0, bot_response)
        return jsonify({
            "status":     "success",
            "message":    message,
            "sentiment":  "Negative",
            "mood":       "Sad",
            "confidence": 1.0,
            "response":   bot_response
        }), 200

    if safety["level"] == "needs_support":
        bot_response = get_safety_response()
        save_chat(message, "Negative", "Sad", 1.0, bot_response)
        return jsonify({
            "status":     "success",
            "message":    message,
            "sentiment":  "Negative",
            "mood":       "Sad",
            "confidence": 1.0,
            "response":   bot_response
        }), 200

    try:
        analysis = analyze_sentiment(message)
        sentiment  = analysis["sentiment"]
        mood       = analysis["mood"]
        confidence = analysis["confidence"]
    except Exception as e:
        # Log the real error server-side; return only a safe message to the user
        logging.error("Sentiment analysis error: %s", e)
        return jsonify({"error": "Sentiment analysis failed. Please try again."}), 500

    try:
        bot_response = generate_response(message, mood, sentiment)
    except Exception as e:
        logging.error("Response generation error: %s", e)
        return jsonify({"error": "Response generation failed. Please try again."}), 500

    row_id = save_chat(message, sentiment, mood, confidence, bot_response)
    if row_id is None:
        return jsonify({"error": "Failed to save chat to the database."}), 500

    return jsonify({
        "status":     "success",
        "message":    message,
        "sentiment":  sentiment,
        "mood":       mood,
        "confidence": confidence,
        "response":   bot_response
    }), 200


@app.route("/api/history", methods=["GET"])
@login_required
def history():
    try:
        records = get_chat_history()
    except Exception as e:
        logging.error("History retrieval error: %s", e)
        return jsonify({"error": "Failed to retrieve chat history. Please try again."}), 500

    return jsonify({
        "status":  "success",
        "history": records
    }), 200


if __name__ == "__main__":
    # debug=True is for local development only.
    # Set debug=False before sharing or deploying.
    app.run(debug=True)
