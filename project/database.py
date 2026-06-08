"""
database.py - Database initialization and sample data seeding
"""

import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "database", "sample.db")


def get_connection():
    """Return a SQLite connection with row factory enabled."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create tables and seed sample data if the database is fresh."""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = get_connection()
    cur = conn.cursor()

    # ── Schema ────────────────────────────────────────────────────────────────

    cur.executescript("""
        CREATE TABLE IF NOT EXISTS customers (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT    NOT NULL,
            email       TEXT    UNIQUE,
            city        TEXT,
            country     TEXT,
            phone       TEXT,
            created_at  TEXT    DEFAULT (date('now'))
        );

        CREATE TABLE IF NOT EXISTS employees (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT    NOT NULL,
            department  TEXT,
            salary      REAL,
            position    TEXT,
            hire_date   TEXT,
            city        TEXT
        );

        CREATE TABLE IF NOT EXISTS products (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT    NOT NULL,
            category    TEXT,
            price       REAL,
            stock       INTEGER,
            sales       INTEGER DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS orders (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER REFERENCES customers(id),
            product_id  INTEGER REFERENCES products(id),
            quantity    INTEGER,
            total_price REAL,
            order_date  TEXT    DEFAULT (date('now')),
            status      TEXT    DEFAULT 'pending'
        );

        CREATE TABLE IF NOT EXISTS students (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT    NOT NULL,
            department  TEXT,
            year        INTEGER,
            gpa         REAL,
            city        TEXT
        );

        CREATE TABLE IF NOT EXISTS query_history (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            question      TEXT    NOT NULL,
            sql_query     TEXT    NOT NULL,
            executed      INTEGER DEFAULT 0,
            created_at    TEXT    DEFAULT (datetime('now'))
        );
    """)

    # ── Seed only when tables are empty ───────────────────────────────────────

    if cur.execute("SELECT COUNT(*) FROM customers").fetchone()[0] == 0:
        cur.executemany(
            "INSERT INTO customers (name, email, city, country, phone) VALUES (?,?,?,?,?)",
            [
                ("Aarav Sharma",    "aarav@example.com",   "Bangalore", "India", "9876543210"),
                ("Priya Patel",     "priya@example.com",   "Mumbai",    "India", "9123456780"),
                ("Ravi Kumar",      "ravi@example.com",    "Bangalore", "India", "9234567891"),
                ("Sunita Verma",    "sunita@example.com",  "Delhi",     "India", "9345678902"),
                ("Amit Singh",      "amit@example.com",    "Chennai",   "India", "9456789013"),
                ("Neha Gupta",      "neha@example.com",    "Hyderabad", "India", "9567890124"),
                ("Vikram Rao",      "vikram@example.com",  "Bangalore", "India", "9678901235"),
                ("Kavya Nair",      "kavya@example.com",   "Kochi",     "India", "9789012346"),
                ("Deepak Joshi",    "deepak@example.com",  "Pune",      "India", "9890123457"),
                ("Meera Reddy",     "meera@example.com",   "Bangalore", "India", "9901234568"),
            ],
        )

    if cur.execute("SELECT COUNT(*) FROM employees").fetchone()[0] == 0:
        cur.executemany(
            "INSERT INTO employees (name, department, salary, position, hire_date, city) VALUES (?,?,?,?,?,?)",
            [
                ("Arjun Mehta",    "Engineering",  75000, "Senior Dev",     "2020-03-15", "Bangalore"),
                ("Divya Pillai",   "Marketing",    45000, "Marketing Exec", "2021-06-01", "Mumbai"),
                ("Karan Malhotra", "Engineering",  90000, "Lead Engineer",  "2019-01-10", "Bangalore"),
                ("Sneha Kapoor",   "HR",           55000, "HR Manager",     "2018-07-22", "Delhi"),
                ("Rohit Desai",    "Finance",      65000, "Finance Analyst","2020-11-05", "Pune"),
                ("Anjali Tiwari",  "Engineering",  80000, "Backend Dev",    "2021-03-18", "Hyderabad"),
                ("Suresh Iyer",    "Sales",        48000, "Sales Rep",      "2022-01-20", "Chennai"),
                ("Pooja Sharma",   "Engineering",  70000, "Frontend Dev",   "2020-08-14", "Bangalore"),
                ("Manish Agarwal", "Management",  110000, "CTO",            "2017-05-30", "Bangalore"),
                ("Radhika Menon",  "Finance",      60000, "Accountant",     "2019-09-12", "Kochi"),
            ],
        )

    if cur.execute("SELECT COUNT(*) FROM products").fetchone()[0] == 0:
        cur.executemany(
            "INSERT INTO products (name, category, price, stock, sales) VALUES (?,?,?,?,?)",
            [
                ("Laptop Pro X",      "Electronics",  85000,  50, 320),
                ("Wireless Headphones","Electronics", 12000, 200, 850),
                ("Office Chair",      "Furniture",    15000,  80, 210),
                ("Standing Desk",     "Furniture",    35000,  30, 145),
                ("Mechanical Keyboard","Electronics",  8000, 150, 560),
                ("Monitor 4K",        "Electronics",  45000,  60, 290),
                ("USB-C Hub",         "Electronics",   3500, 300, 920),
                ("Ergonomic Mouse",   "Electronics",   2500, 250, 780),
                ("Webcam HD",         "Electronics",   6000, 120, 430),
                ("Desk Lamp LED",     "Accessories",   1800, 400, 1100),
            ],
        )

    if cur.execute("SELECT COUNT(*) FROM students").fetchone()[0] == 0:
        cur.executemany(
            "INSERT INTO students (name, department, year, gpa, city) VALUES (?,?,?,?,?)",
            [
                ("Ananya Krishnan",  "Computer Science", 3, 3.9, "Bangalore"),
                ("Bharat Sharma",    "Mechanical",       2, 3.4, "Delhi"),
                ("Chitra Nair",      "Computer Science", 4, 3.7, "Kochi"),
                ("Dhruv Patel",      "Electronics",      1, 3.2, "Mumbai"),
                ("Esha Gupta",       "Computer Science", 3, 3.6, "Pune"),
                ("Farhan Khan",      "Civil",            2, 3.1, "Hyderabad"),
                ("Gayatri Rao",      "Computer Science", 4, 3.8, "Bangalore"),
                ("Harsh Verma",      "Mechanical",       3, 3.3, "Jaipur"),
                ("Ishaan Malhotra",  "Electronics",      2, 3.5, "Chandigarh"),
                ("Jyoti Singh",      "Computer Science", 1, 3.0, "Lucknow"),
                ("Kavita Reddy",     "Civil",            4, 3.6, "Chennai"),
                ("Lakshman Iyer",    "Mechanical",       3, 3.2, "Coimbatore"),
            ],
        )

    if cur.execute("SELECT COUNT(*) FROM orders").fetchone()[0] == 0:
        cur.executemany(
            "INSERT INTO orders (customer_id, product_id, quantity, total_price, order_date, status) VALUES (?,?,?,?,?,?)",
            [
                (1, 1, 1, 85000, "2024-01-10", "delivered"),
                (2, 2, 2, 24000, "2024-01-15", "delivered"),
                (3, 5, 1,  8000, "2024-02-01", "shipped"),
                (4, 3, 1, 15000, "2024-02-10", "delivered"),
                (5, 7, 3, 10500, "2024-02-20", "pending"),
                (1, 8, 1,  2500, "2024-03-01", "delivered"),
                (6, 6, 1, 45000, "2024-03-05", "shipped"),
                (7, 9, 2, 12000, "2024-03-10", "pending"),
                (8, 4, 1, 35000, "2024-03-15", "delivered"),
                (9,10, 4,  7200, "2024-03-20", "delivered"),
            ],
        )

    conn.commit()
    conn.close()
    print("[DB] Database initialized successfully.")


def get_schema_info():
    """Return a compact schema string for the AI prompt."""
    conn = get_connection()
    cur = conn.cursor()
    tables = cur.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'query_%'"
    ).fetchall()

    schema_parts = []
    for (table,) in tables:
        cols = cur.execute(f"PRAGMA table_info({table})").fetchall()
        col_defs = ", ".join(f"{c[1]} ({c[2]})" for c in cols)
        schema_parts.append(f"Table: {table}\nColumns: {col_defs}")

    conn.close()
    return "\n\n".join(schema_parts)
