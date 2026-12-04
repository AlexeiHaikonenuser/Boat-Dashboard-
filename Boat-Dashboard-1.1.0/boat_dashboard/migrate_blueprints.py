"""One-off migration for the Blueprints feature.

Adds the tables bp_drawings, bp_points and bp_photos to every boat_N.db.
It only runs CREATE TABLE / CREATE INDEX IF NOT EXISTS: no existing table,
column or row is changed. Safe to run more than once.

    python migrate_blueprints.py
"""
import os
from models import get_main_db, get_boat_db
from blueprints import init_blueprint_tables


def main():
    conn = get_main_db()
    boats = conn.execute("SELECT id FROM boats ORDER BY id").fetchall()
    conn.close()
    for boat in boats:
        bconn = get_boat_db(boat['id'])
        init_blueprint_tables(bconn)
        bconn.commit()
        bconn.close()
        print(f"boat_{boat['id']}: blueprint tables ready")
    os.makedirs("private_uploads", exist_ok=True)


if __name__ == '__main__':
    main()
