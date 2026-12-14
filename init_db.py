"""Create (or rebuild) database.db from schema.sql and seed_data.py.

Usage:  python init_db.py
"""
import db

if __name__ == "__main__":
    db.init_db()
    print(f"Database ready: {db.DB_PATH}")
