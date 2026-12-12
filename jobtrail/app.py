"""JobTrail - hiring links for students + application tracker.
Flask REST API + SQLite. Run: python app.py"""
import sqlite3
from urllib.parse import urlparse
from flask import Flask, g, jsonify, render_template, request

STATUSES = ("saved", "applied", "interview", "offer", "rejected")
TYPES = ("internship", "full-time", "part-time", "remote")
PAGE_SIZE = 6

SEED = [
    ("Python Developer Intern", "Zoho", "internship", "https://www.zoho.com/careers/"),
    ("Software Engineer I", "Microsoft", "full-time", "https://careers.microsoft.com/"),
    ("Frontend Intern", "Razorpay", "internship", "https://razorpay.com/jobs/"),
    ("Data Analyst (Remote)", "Swiggy", "remote", "https://careers.swiggy.com/"),
    ("Backend Engineer", "Freshworks", "full-time", "https://www.freshworks.com/company/careers/"),
    ("Support Engineer", "Postman", "part-time", "https://www.postman.com/company/careers/"),
    ("ML Intern", "Google", "internship", "https://careers.google.com/"),
]


def create_app(db_path="jobtrail.db"):
    app = Flask(__name__)
    app.config["DB_PATH"] = db_path

    def db():
        if "db" not in g:
            g.db = sqlite3.connect(app.config["DB_PATH"])
            g.db.row_factory = sqlite3.Row
        return g.db

    @app.teardown_appcontext
    def close_db(_):
        conn = g.pop("db", None)
        if conn:
            conn.close()

    def init_db():
        conn = sqlite3.connect(app.config["DB_PATH"])
        conn.execute("""CREATE TABLE IF NOT EXISTS jobs(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL, company TEXT NOT NULL,
            type TEXT NOT NULL, url TEXT NOT NULL UNIQUE,
            status TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP)""")
        if conn.execute("SELECT COUNT(*) FROM jobs").fetchone()[0] == 0:
            conn.executemany(
                "INSERT INTO jobs(title, company, type, url) VALUES (?,?,?,?)", SEED)
        conn.commit()
        conn.close()

    init_db()

    def error(msg, code=400):
        return jsonify(error=msg), code

    @app.get("/")
    def index():
        return render_template("index.html", statuses=STATUSES, types=TYPES)

    @app.get("/api/jobs")
    def list_jobs():
        q = request.args.get("q", "").strip()
        jtype = request.args.get("type", "")
        page = max(int(request.args.get("page", 1) or 1), 1)
        where, params = ["1=1"], []
        if q:
            where.append("(title LIKE ? OR company LIKE ?)")
            params += [f"%{q}%", f"%{q}%"]
        if jtype in TYPES:
            where.append("type = ?")
            params.append(jtype)
        clause = " AND ".join(where)
        total = db().execute(f"SELECT COUNT(*) FROM jobs WHERE {clause}", params).fetchone()[0]
        rows = db().execute(
            f"SELECT * FROM jobs WHERE {clause} ORDER BY id DESC LIMIT ? OFFSET ?",
            params + [PAGE_SIZE, (page - 1) * PAGE_SIZE]).fetchall()
        return jsonify(jobs=[dict(r) for r in rows], total=total,
                       page=page, pages=-(-total // PAGE_SIZE))

    @app.post("/api/jobs")
    def add_job():
        data = request.get_json(silent=True) or {}
        title, company = data.get("title", "").strip(), data.get("company", "").strip()
        jtype, url = data.get("type", ""), data.get("url", "").strip()
        if not title or not company:
            return error("Title and company are required.")
        if jtype not in TYPES:
            return error(f"Type must be one of {', '.join(TYPES)}.")
        u = urlparse(url)
        if u.scheme not in ("http", "https") or not u.netloc:
            return error("Enter a valid http(s) link.")
        try:
            cur = db().execute(
                "INSERT INTO jobs(title, company, type, url) VALUES (?,?,?,?)",
                (title, company, jtype, url))
            db().commit()
        except sqlite3.IntegrityError:
            return error("This link has already been shared.", 409)
        row = db().execute("SELECT * FROM jobs WHERE id=?", (cur.lastrowid,)).fetchone()
        return jsonify(dict(row)), 201

    @app.patch("/api/jobs/<int:job_id>/status")
    def set_status(job_id):
        status = (request.get_json(silent=True) or {}).get("status")
        if status is not None and status not in STATUSES:
            return error("Invalid status.")
        cur = db().execute("UPDATE jobs SET status=? WHERE id=?", (status, job_id))
        db().commit()
        if cur.rowcount == 0:
            return error("Job not found.", 404)
        return jsonify(id=job_id, status=status)

    @app.get("/api/tracker")
    def tracker():
        rows = db().execute("SELECT * FROM jobs WHERE status IS NOT NULL").fetchall()
        board = {s: [] for s in STATUSES}
        for r in rows:
            board[r["status"]].append(dict(r))
        return jsonify(board)

    @app.get("/api/stats")
    def stats():
        rows = db().execute(
            "SELECT status, COUNT(*) c FROM jobs WHERE status IS NOT NULL GROUP BY status").fetchall()
        counts = {s: 0 for s in STATUSES}
        counts.update({r["status"]: r["c"] for r in rows})
        applied = sum(counts[s] for s in ("applied", "interview", "offer", "rejected"))
        rate = round((counts["interview"] + counts["offer"]) / applied * 100) if applied else 0
        return jsonify(counts=counts, applied=applied, interview_rate=rate)

    return app


if __name__ == "__main__":
    create_app().run(debug=True)
