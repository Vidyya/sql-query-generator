"""
sql_generator.py
~~~~~~~~~~~~~~~~
Natural Language → SQL using Google Gemini (google-genai SDK).
Falls back to keyword logic when no API key is configured,
so the app always works out of the box.

Flow:
  User question
      │
      ▼
  _gemini_generate()  ──(ImportError / API error)──►  _keyword_generate()
      │                                                       │
      ▼                                                       ▼
  validate_sql()                                       validate_sql()
      │                                                       │
      └─────────────────────┬─────────────────────────────────┘
                            ▼
                    {"success": True, "sql": "..."}
"""

import re
import os
import logging

logger = logging.getLogger(__name__)

# ── Blocked DML / DDL keywords ─────────────────────────────────────────────────
_BLOCKED = {
    "drop", "delete", "truncate", "alter", "create",
    "insert", "update", "grant", "revoke", "exec", "execute",
}

# ── Gemini model to use ────────────────────────────────────────────────────────
_GEMINI_MODEL = "gemini-2.0-flash"

# ── Read API key once at import time ───────────────────────────────────────────
_API_KEY: str = os.getenv("GEMINI_API_KEY", "").strip()


# ── Public helpers ─────────────────────────────────────────────────────────────

def is_safe_query(sql: str) -> bool:
    """
    Return True when the SQL contains no destructive / write keywords.
    Uses word-boundary matching so e.g. 'created_at' is not flagged.
    """
    lowered = sql.lower()
    for kw in _BLOCKED:
        if re.search(rf"\b{re.escape(kw)}\b", lowered):
            logger.warning("Blocked keyword detected: %s", kw)
            return False
    return True


def validate_sql(sql: str) -> tuple[bool, str]:
    """
    Return (is_valid, error_message).
    Checks:
      1. Non-empty
      2. Starts with SELECT
      3. No dangerous keywords
    """
    sql = sql.strip()
    if not sql:
        return False, "Generated SQL is empty."
    if not sql.lower().startswith("select"):
        return False, "Only SELECT queries are allowed."
    if not is_safe_query(sql):
        return False, "Query contains unsafe operations (DROP/DELETE/UPDATE etc.)."
    return True, ""


# ── Prompt builder ─────────────────────────────────────────────────────────────

def _build_prompt(question: str, schema: str) -> str:
    return f"""You are an expert SQLite query generator for a live database.

DATABASE SCHEMA:
{schema}

STRICT RULES — follow every one without exception:
1. Return ONLY a single raw SQL query. No explanations, no comments, no markdown.
2. The query MUST start with SELECT.
3. NEVER use: DROP, DELETE, TRUNCATE, ALTER, CREATE, INSERT, UPDATE, GRANT, REVOKE.
4. Use only tables and columns that exist in the schema above.
5. Use proper SQLite syntax: LIMIT (not TOP), strftime for dates, etc.
6. If the question is ambiguous, make a sensible assumption.
7. Do NOT wrap the query in triple-backticks or any code fences.

USER QUESTION: {question}

SQL QUERY:"""


# ── Gemini integration ─────────────────────────────────────────────────────────

def _gemini_generate(question: str) -> dict:
    """
    Call Google Gemini via the `google-genai` SDK and return
    {"success": True, "sql": "..."} or {"success": False, "error": "..."}.
    """
    try:
        from google import genai                      # google-genai package
        from database import get_schema_info

        client = genai.Client(api_key=_API_KEY)
        schema = get_schema_info()
        prompt = _build_prompt(question, schema)

        logger.info("Sending question to Gemini: %s", question)

        response = client.models.generate_content(
            model=_GEMINI_MODEL,
            contents=prompt,
        )

        sql = response.text.strip() if response.text else ""

        # Strip any accidental markdown fences Gemini sometimes adds
        sql = re.sub(r"^```(?:sql)?\s*", "", sql, flags=re.IGNORECASE)
        sql = re.sub(r"\s*```\s*$", "", sql).strip()
        # Remove trailing semicolons (SQLite handles them, but keep output clean)
        sql = sql.rstrip(";").strip()

        logger.info("Gemini raw output: %s", sql)

        valid, err = validate_sql(sql)
        if not valid:
            logger.error("Gemini SQL failed validation: %s | SQL: %s", err, sql)
            return {"success": False, "error": f"Gemini validation failed: {err}"}

        logger.info("Gemini SQL accepted: %s", sql)
        return {"success": True, "sql": sql, "source": "gemini"}

    except ImportError:
        logger.warning("google-genai package not installed — using keyword fallback.")
        return {"success": False, "error": "google-genai not installed."}

    except Exception as exc:
        logger.error("Gemini API error: %s", exc, exc_info=True)
        return {"success": False, "error": f"Gemini API error: {str(exc)}"}


# ── Keyword fallback ───────────────────────────────────────────────────────────

def _keyword_generate(question: str) -> dict:
    """
    Rule-based NL→SQL for the sample tables.
    No external dependencies — always available.
    """
    q = question.lower()

    # ── customers ──
    if "customer" in q:
        for city in ["bangalore", "mumbai", "delhi", "chennai",
                     "hyderabad", "pune", "kochi"]:
            if city in q:
                return {"success": True,
                        "sql": f"SELECT * FROM customers WHERE LOWER(city) = '{city}'",
                        "source": "fallback"}
        if "count" in q or "total" in q:
            return {"success": True,
                    "sql": "SELECT COUNT(*) AS total_customers FROM customers",
                    "source": "fallback"}
        return {"success": True,
                "sql": "SELECT * FROM customers ORDER BY name",
                "source": "fallback"}

    # ── employees / salary ──
    if "employee" in q or "salary" in q or "staff" in q:
        m = re.search(r"(\d+)", q)
        threshold = m.group(1) if m else "50000"
        if any(w in q for w in ["greater", "more", "above", "over", "exceed"]):
            return {"success": True,
                    "sql": f"SELECT * FROM employees WHERE salary > {threshold} ORDER BY salary DESC",
                    "source": "fallback"}
        if any(w in q for w in ["less", "below", "under"]):
            return {"success": True,
                    "sql": f"SELECT * FROM employees WHERE salary < {threshold} ORDER BY salary DESC",
                    "source": "fallback"}
        if "department" in q and any(w in q for w in ["count", "total", "average", "avg"]):
            return {"success": True,
                    "sql": ("SELECT department, COUNT(*) AS headcount, "
                            "ROUND(AVG(salary),2) AS avg_salary "
                            "FROM employees GROUP BY department ORDER BY headcount DESC"),
                    "source": "fallback"}
        for dept in ["engineering", "marketing", "finance", "hr", "sales", "management"]:
            if dept in q:
                return {"success": True,
                        "sql": f"SELECT * FROM employees WHERE LOWER(department) = '{dept}' ORDER BY salary DESC",
                        "source": "fallback"}
        return {"success": True,
                "sql": "SELECT * FROM employees ORDER BY salary DESC",
                "source": "fallback"}

    # ── products ──
    if "product" in q:
        m = re.search(r"top\s*(\d+)", q)
        n = m.group(1) if m else "5"
        if "top" in q or "best" in q or "highest" in q:
            return {"success": True,
                    "sql": f"SELECT * FROM products ORDER BY sales DESC LIMIT {n}",
                    "source": "fallback"}
        if "category" in q:
            return {"success": True,
                    "sql": ("SELECT category, COUNT(*) AS num_products, "
                            "SUM(sales) AS total_sales "
                            "FROM products GROUP BY category ORDER BY total_sales DESC"),
                    "source": "fallback"}
        if "stock" in q or "inventory" in q:
            return {"success": True,
                    "sql": "SELECT * FROM products ORDER BY stock DESC",
                    "source": "fallback"}
        return {"success": True,
                "sql": "SELECT * FROM products ORDER BY sales DESC",
                "source": "fallback"}

    # ── orders ──
    if "order" in q:
        if "pending" in q:
            return {"success": True,
                    "sql": ("SELECT o.*, c.name AS customer_name "
                            "FROM orders o JOIN customers c ON o.customer_id = c.id "
                            "WHERE o.status = 'pending'"),
                    "source": "fallback"}
        if "delivered" in q:
            return {"success": True,
                    "sql": ("SELECT o.*, c.name AS customer_name "
                            "FROM orders o JOIN customers c ON o.customer_id = c.id "
                            "WHERE o.status = 'delivered'"),
                    "source": "fallback"}
        if "revenue" in q or "total" in q:
            return {"success": True,
                    "sql": "SELECT SUM(total_price) AS total_revenue, COUNT(*) AS total_orders FROM orders",
                    "source": "fallback"}
        return {"success": True,
                "sql": "SELECT * FROM orders ORDER BY order_date DESC",
                "source": "fallback"}

    # ── students ──
    if "student" in q:
        if "department" in q and any(w in q for w in ["count", "total", "each"]):
            return {"success": True,
                    "sql": ("SELECT department, COUNT(*) AS total_students "
                            "FROM students GROUP BY department ORDER BY total_students DESC"),
                    "source": "fallback"}
        m = re.search(r"top\s*(\d+)", q)
        n = m.group(1) if m else "5"
        if "gpa" in q or "grade" in q or "top" in q:
            return {"success": True,
                    "sql": f"SELECT * FROM students ORDER BY gpa DESC LIMIT {n}",
                    "source": "fallback"}
        if "computer" in q:
            return {"success": True,
                    "sql": ("SELECT * FROM students "
                            "WHERE LOWER(department) = 'computer science' ORDER BY gpa DESC"),
                    "source": "fallback"}
        return {"success": True,
                "sql": "SELECT * FROM students ORDER BY gpa DESC",
                "source": "fallback"}

    logger.warning("Keyword fallback could not match question: %s", question)
    return {
        "success": False,
        "error": (
            "Could not understand the question. "
            "Try: 'Show all customers from Bangalore' or "
            "'Find employees with salary greater than 50000'."
        ),
    }


# ── Public entry point ─────────────────────────────────────────────────────────

def generate_sql(question: str) -> dict:
    """
    Convert a natural-language question to a safe SELECT query.

    Returns:
        {
            "success": True,
            "sql":     "SELECT ...",
            "source":  "gemini" | "fallback"
        }
        or
        {
            "success": False,
            "error":   "Reason..."
        }
    """
    question = question.strip()
    if not question:
        return {"success": False, "error": "Question cannot be empty."}

    # Try Gemini first when an API key is present
    if _API_KEY and _API_KEY != "your_gemini_api_key_here":
        logger.info("API key found — attempting Gemini generation.")
        result = _gemini_generate(question)
        if result["success"]:
            return result
        logger.warning("Gemini failed (%s) — switching to keyword fallback.", result.get("error"))
    else:
        logger.info("No API key configured — using keyword fallback.")

    return _keyword_generate(question)
