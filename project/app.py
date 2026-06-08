"""
app.py
~~~~~~
Flask application entry point — Natural Language to SQL Generator.

Request flow:
  POST /api/generate  →  sql_generator.generate_sql()  →  Gemini / fallback
  POST /api/execute   →  validate  →  SQLite  →  JSON results
"""

import os
import io
import logging
from dotenv import load_dotenv

# Load .env before any other import so GEMINI_API_KEY is available everywhere
load_dotenv()

from flask import Flask, request, jsonify, render_template, send_file
from database import init_db, get_connection, get_schema_info
from sql_generator import generate_sql, validate_sql, is_safe_query
from models import save_query, mark_executed, get_history, delete_history_item, clear_history

# ── Logging ────────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)

# ── App ────────────────────────────────────────────────────────────────────────
app = Flask(__name__)
app.config["JSON_SORT_KEYS"] = False

# Initialise and seed the database on startup
with app.app_context():
    init_db()
    logger.info("Database ready.")

# Log whether Gemini is active
_api_key = os.getenv("GEMINI_API_KEY", "").strip()
if _api_key and _api_key != "your_gemini_api_key_here":
    logger.info("Gemini API key detected — AI mode active.")
else:
    logger.info("No Gemini API key — keyword fallback mode active.")


# ── Input validation helper ────────────────────────────────────────────────────

def _validate_question(question: str):
    """Return an error string, or None when the question is acceptable."""
    if not question or not question.strip():
        return "Question cannot be empty."
    if len(question.strip()) > 500:
        return "Question is too long (max 500 characters)."
    return None


# ── Routes ─────────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/generate", methods=["POST"])
def api_generate():
    """
    POST /api/generate
    Body: { "question": "Show all customers from Bangalore" }
    Returns: { "success": true, "sql": "SELECT ...", "source": "gemini"|"fallback", "query_id": 1 }
    """
    data     = request.get_json(silent=True) or {}
    question = data.get("question", "").strip()

    err = _validate_question(question)
    if err:
        logger.warning("Invalid question: %s", err)
        return jsonify({"success": False, "error": err}), 400

    logger.info("Generate request: %s", question)
    result = generate_sql(question)

    if result["success"]:
        query_id        = save_query(question, result["sql"])
        result["query_id"] = query_id
        logger.info("SQL generated via %s: %s", result.get("source"), result["sql"])
    else:
        logger.warning("SQL generation failed: %s", result.get("error"))

    return jsonify(result)


@app.route("/api/execute", methods=["POST"])
def api_execute():
    """
    POST /api/execute
    Body: { "sql": "SELECT ...", "query_id": 1 }
    Returns: { "success": true, "columns": [...], "rows": [...], "count": N }
    """
    data     = request.get_json(silent=True) or {}
    sql      = data.get("sql", "").strip()
    query_id = data.get("query_id")

    # ── Validate before touching the database ──
    valid, err = validate_sql(sql)
    if not valid:
        logger.warning("Execution blocked — validation failed: %s", err)
        return jsonify({"success": False, "error": err}), 400

    try:
        logger.info("Executing SQL: %s", sql)
        conn    = get_connection()
        cur     = conn.execute(sql)
        columns = [desc[0] for desc in cur.description] if cur.description else []
        rows    = [dict(r) for r in cur.fetchall()]
        conn.close()

        if query_id:
            mark_executed(int(query_id))

        logger.info("Query returned %d rows.", len(rows))
        return jsonify({
            "success": True,
            "columns": columns,
            "rows":    rows,
            "count":   len(rows),
        })

    except Exception as exc:
        logger.error("SQL execution error: %s", exc, exc_info=True)
        return jsonify({"success": False, "error": f"SQL Error: {str(exc)}"}), 400


@app.route("/api/history", methods=["GET"])
def api_history():
    """GET /api/history?search=term&limit=50"""
    search = request.args.get("search", "")
    limit  = min(int(request.args.get("limit", 50)), 200)
    return jsonify({"success": True, "history": get_history(limit, search)})


@app.route("/api/history/<int:query_id>", methods=["DELETE"])
def api_delete_history(query_id):
    """DELETE /api/history/<id>"""
    delete_history_item(query_id)
    return jsonify({"success": True})


@app.route("/api/history/clear", methods=["DELETE"])
def api_clear_history():
    """DELETE /api/history/clear"""
    clear_history()
    logger.info("Query history cleared.")
    return jsonify({"success": True})


@app.route("/api/download", methods=["POST"])
def api_download():
    """
    POST /api/download
    Body: { "sql": "SELECT ...", "question": "..." }
    Returns: query.txt file attachment
    """
    data     = request.get_json(silent=True) or {}
    sql      = data.get("sql", "").strip()
    question = data.get("question", "")

    if not sql:
        return jsonify({"success": False, "error": "No SQL to download."}), 400

    content = (
        f"-- Question : {question}\n"
        f"-- Generated by Natural Language to SQL Generator\n\n"
        f"{sql}\n"
    )
    buf = io.BytesIO(content.encode("utf-8"))
    buf.seek(0)
    return send_file(buf, mimetype="text/plain", as_attachment=True, download_name="query.txt")


@app.route("/api/schema", methods=["GET"])
def api_schema():
    """GET /api/schema — returns table/column info for the schema panel."""
    return jsonify({"success": True, "schema": get_schema_info()})


@app.route("/api/status", methods=["GET"])
def api_status():
    """GET /api/status — tells the frontend whether Gemini is active."""
    active = bool(_api_key and _api_key != "your_gemini_api_key_here")
    return jsonify({"success": True, "gemini_active": active})


# ── Entry point ────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    app.run(debug=True, port=5000)
