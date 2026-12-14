"""SQLite helpers: create database.db and read scheme records."""
import json
import os
import sqlite3

import seed_data

BASE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("PAATRA_DB", os.path.join(BASE, "database.db"))


def connect(path=None):
    con = sqlite3.connect(path or DB_PATH)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    return con


def init_db(path=None):
    """(Re)build the database from schema.sql and seed_data.py."""
    con = connect(path)
    with open(os.path.join(BASE, "schema.sql"), encoding="utf-8") as f:
        con.executescript(f.read())
    con.executemany("INSERT INTO documents VALUES (?, ?)", seed_data.DOCUMENTS.items())
    for s in seed_data.SCHEMES:
        con.execute(
            """INSERT INTO schemes (id, name, ministry, tags, who, benefit, deadline_note,
               renewal_note, apply_url, source_url, last_verified)
               VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
            (s["id"], s["name"], s["ministry"], s["tags"], s["who"], s["benefit"],
             s["deadline_note"], s["renewal_note"], s["apply_url"], s["source_url"],
             seed_data.LAST_VERIFIED),
        )
        con.executemany(
            "INSERT INTO criteria (scheme_id, field, op, value, message, label, kind) VALUES (?,?,?,?,?,?,?)",
            [(s["id"], f, op, json.dumps(v), msg, lab, kind) for f, op, v, msg, lab, kind in s["criteria"]],
        )
        con.executemany("INSERT INTO scheme_documents VALUES (?, ?)", [(s["id"], d) for d in s["docs"]])
        con.execute(
            "INSERT INTO rule_audit (scheme_id, version, changed_on, change, source_url) VALUES (?,?,?,?,?)",
            (s["id"], 1, seed_data.LAST_VERIFIED, "Initial rules entered from official guidelines", s["source_url"]),
        )
    con.commit()
    con.close()


def load_schemes(con, include_samples=False):
    """Return every scheme as a dict with its criteria and documents."""
    q = "SELECT * FROM schemes" + ("" if include_samples else " WHERE is_sample = 0") + " ORDER BY rowid"
    out = []
    for row in con.execute(q).fetchall():
        s = dict(row)
        s["tags"] = [t.strip() for t in s["tags"].split(",") if t.strip()]
        s["criteria"] = [
            {**dict(c), "value": json.loads(c["value"])}
            for c in con.execute("SELECT * FROM criteria WHERE scheme_id = ? ORDER BY id", (s["id"],))
        ]
        s["documents"] = [
            dict(d) for d in con.execute(
                """SELECT d.id, d.name FROM scheme_documents sd JOIN documents d ON d.id = sd.document_id
                   WHERE sd.scheme_id = ?""", (s["id"],))
        ]
        out.append(s)
    return out


def load_audit(con):
    return [dict(r) for r in con.execute(
        """SELECT a.*, s.name FROM rule_audit a JOIN schemes s ON s.id = a.scheme_id
           ORDER BY a.changed_on DESC, a.id DESC""")]
