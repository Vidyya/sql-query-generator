# Natural Language to SQL Generator

Convert plain-English questions into valid SQL queries using Google Gemini AI — with a built-in keyword fallback so the app works even without an API key.

---

## Features

- AI-powered NL → SQL via Google Gemini 1.5 Flash
- Keyword-based fallback (works offline / without API key)
- Execute queries directly against a live SQLite database
- Query history with search and delete
- Copy SQL to clipboard / download as `.txt`
- Database schema viewer
- Dark / Light theme toggle
- Blocks dangerous queries (DROP, DELETE, TRUNCATE, etc.)
- Fully responsive UI

---

## Folder Structure

```
project/
├── app.py            # Flask app & REST API routes
├── database.py       # DB init, seeding, schema helper
├── sql_generator.py  # Gemini AI + keyword fallback
├── models.py         # Query history data access layer
├── requirements.txt
├── .env              # API key (not committed)
├── static/
│   ├── style.css
│   └── script.js
├── templates/
│   └── index.html
└── database/
    └── sample.db     # Auto-created on first run
```

---

## Setup

### 1. Clone / download the project

```bash
cd project
```

### 2. Create a virtual environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Add your Gemini API key (optional but recommended)

Edit `.env`:

```
GEMINI_API_KEY=your_key_here
```

Get a free key at <https://aistudio.google.com/app/apikey>

> Without a key the app falls back to built-in keyword logic and still works for the demo queries.

### 5. Run the app

```bash
python app.py
```

Visit <http://localhost:5000>

The SQLite database is created automatically with sample data on first run.

---

## Sample Questions to Try

| Question | Table |
|---|---|
| Show all customers from Bangalore | customers |
| Find employees with salary greater than 50000 | employees |
| Display top 5 products by sales | products |
| Count total students in each department | students |
| Show all pending orders | orders |
| List employees in Engineering department | employees |

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/generate` | Generate SQL from a question |
| POST | `/api/execute` | Execute a SELECT query |
| GET  | `/api/history` | Get query history (`?search=term`) |
| DELETE | `/api/history/<id>` | Delete one history entry |
| DELETE | `/api/history/clear` | Clear all history |
| POST | `/api/download` | Download SQL as `.txt` |
| GET  | `/api/schema` | Get DB schema info |

---

## Tech Stack

- **Backend**: Python 3.10+, Flask 3, SQLite
- **AI**: Google Gemini 1.5 Flash (`google-generativeai`)
- **Frontend**: Vanilla JS, CSS custom properties, Prism.js

---

## Security

- Only `SELECT` queries are executed
- Blocked keywords: `DROP DELETE TRUNCATE ALTER CREATE INSERT UPDATE GRANT REVOKE`
- Input length capped at 500 characters
- Parameterized queries used throughout
