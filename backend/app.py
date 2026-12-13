
import hmac
import os
import re
import time
from collections import defaultdict, deque
from datetime import datetime, timezone

from dotenv import load_dotenv
from flask import Flask, jsonify, request
from flask_cors import CORS
from mysql.connector import Error

from database import get_connection, init_db

load_dotenv()

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024
app.config["JSON_SORT_KEYS"] = False

allowed_origins = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://127.0.0.1:5500,http://localhost:5500,"
        "http://127.0.0.1:5000,http://localhost:5000",
    ).split(",")
    if origin.strip()
]

CORS(
    app,
    resources={r"/api/*": {"origins": allowed_origins}},
    methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "X-Admin-API-Key"],
)

# Lightweight per-process rate limiter
request_log = defaultdict(deque)
RATE_LIMIT = int(os.getenv("CONTACT_RATE_LIMIT", "5"))
RATE_WINDOW_SECONDS = 600


def clean_text(value, max_length):
    if not isinstance(value, str):
        return ""
    return value.strip()[:max_length]


def is_valid_email(email):
    return bool(re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email))


def is_rate_limited(ip_address):
    now = time.time()
    events = request_log[ip_address]

    while events and now - events[0] > RATE_WINDOW_SECONDS:
        events.popleft()

    if len(events) >= RATE_LIMIT:
        return True

    events.append(now)
    return False


@app.get("/api/health")
def health():
    connection = None

    try:
        connection = get_connection()
        connection.ping(reconnect=True, attempts=1, delay=0)

        return jsonify(
            status="ok",
            service="Vineet Kumar Portfolio API",
            database="connected",
        ), 200

    except Error:
        app.logger.exception("DATABASE CONNECTION ERROR")

        return jsonify(
            status="degraded",
            service="Vineet Kumar Portfolio API",
            database="unavailable",
        ), 503

    finally:
        if connection:
            try:
                connection.close()
            except Error:
                app.logger.exception("DATABASE CONNECTION CLOSE ERROR")


@app.post("/api/contact")
def create_contact_message():
    payload = request.get_json(silent=True)

    if not isinstance(payload, dict):
        return jsonify(
            error="Please submit the form using valid JSON."
        ), 400

    # Hidden honeypot field
    if clean_text(payload.get("website"), 200):
        return jsonify(
            message="Thank you! Your message has been received."
        ), 201

    name = clean_text(payload.get("name"), 100)
    email = clean_text(payload.get("email"), 254).lower()
    message = clean_text(payload.get("message"), 5000)

    if not name or not email or not message:
        return jsonify(
            error="Name, email and message are required."
        ), 400

    if not is_valid_email(email):
        return jsonify(
            error="Please enter a valid email address."
        ), 400

    if len(message) < 10:
        return jsonify(
            error="Please enter a message with at least 10 characters."
        ), 400

    ip_address = (
        request.headers.get(
            "X-Forwarded-For",
            request.remote_addr or "unknown"
        ).split(",")[0].strip()
    )

    if is_rate_limited(ip_address):
        return jsonify(
            error="Too many messages from this connection. Please try again in a few minutes."
        ), 429

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute(
            """
            INSERT INTO contact_messages (name, email, message)
            VALUES (%s, %s, %s)
            """,
            (name, email, message),
        )

        connection.commit()

        return jsonify(
            message="Thank you! Your message has been received."
        ), 201

    except Error:
        app.logger.exception("Unable to save portfolio contact message")

        return jsonify(
            error="The message could not be saved right now. Please try again later."
        ), 503

    finally:
        if cursor:
            cursor.close()

        if connection:
            try:
                connection.close()
            except Error:
                app.logger.exception("DATABASE CONNECTION CLOSE ERROR")


@app.get("/api/admin/messages")
def list_contact_messages():
    expected_key = os.getenv("ADMIN_API_KEY", "")
    supplied_key = request.headers.get("X-Admin-API-Key", "")

    if (
        not expected_key
        or not supplied_key
        or not hmac.compare_digest(supplied_key, expected_key)
    ):
        return jsonify(error="Unauthorized."), 401

    try:
        limit = min(
            max(int(request.args.get("limit", "50")), 1),
            100,
        )
    except ValueError:
        limit = 50

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT id, name, email, message, created_at
            FROM contact_messages
            ORDER BY created_at DESC
            LIMIT %s
            """,
            (limit,),
        )

        rows = cursor.fetchall()

        for row in rows:
            if isinstance(row.get("created_at"), datetime):
                row["created_at"] = (
                    row["created_at"]
                    .replace(tzinfo=timezone.utc)
                    .isoformat()
                )

        return jsonify(messages=rows), 200

    except Error:
        app.logger.exception("Unable to retrieve portfolio messages")

        return jsonify(
            error="Messages are temporarily unavailable."
        ), 503

    finally:
        if cursor:
            cursor.close()

        if connection:
            try:
                connection.close()
            except Error:
                app.logger.exception("DATABASE CONNECTION CLOSE ERROR")


@app.errorhandler(413)
def request_too_large(_error):
    return jsonify(error="Request is too large."), 413


@app.errorhandler(404)
def not_found(_error):
    return jsonify(error="API route not found."), 404


if __name__ == "__main__":
    try:
        init_db()

        app.run(
            host="0.0.0.0",
            port=int(os.getenv("PORT", "5000")),
            debug=os.getenv("FLASK_DEBUG", "false").lower() == "true",
        )

    except Error as error:
        raise SystemExit(
            f"Could not connect to MySQL. Check backend/.env settings. Details: {error}"
        )
