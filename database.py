"""
database.py
-----------
Persistence layer for the Advanced BMI Calculator.
"""

import os
import sqlite3
from datetime import datetime
from typing import List, Tuple, Optional


class DatabaseManager:
    """Handles all SQLite database operations."""

    def __init__(self, db_path: Optional[str] = None):
        if db_path is None:
            base_dir = os.path.dirname(os.path.abspath(__file__))
            db_path = os.path.join(base_dir, "database", "bmi_history.db")

        os.makedirs(os.path.dirname(db_path), exist_ok=True)

        self.db_path = db_path
        self._create_tables()

    def _connect(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _create_tables(self):
        with self._connect() as conn:

            conn.execute("""
            CREATE TABLE IF NOT EXISTS bmi_records(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                age INTEGER NOT NULL,
                gender TEXT NOT NULL,
                height_cm REAL NOT NULL,
                weight_kg REAL NOT NULL,
                bmi REAL NOT NULL,
                category TEXT NOT NULL,
                body_fat REAL,
                bmr REAL,
                calories REAL,
                record_date TEXT NOT NULL,
                record_time TEXT
            )
            """)

            conn.commit()

            # Auto migrate older databases
            columns = [
                row[1]
                for row in conn.execute("PRAGMA table_info(bmi_records)")
            ]

            if "record_time" not in columns:
                conn.execute(
                    "ALTER TABLE bmi_records ADD COLUMN record_time TEXT"
                )
                conn.commit()

    # --------------------------------------------------

    def add_record(
        self,
        name,
        age,
        gender,
        height_cm,
        weight_kg,
        bmi,
        category,
        body_fat,
        bmr,
        calories,
        record_date=None,
        record_time=None,
    ):

        now = datetime.now()

        if record_date is None:
            record_date = now.strftime("%d %b %Y")

        if record_time is None:
            record_time = now.strftime("%I:%M %p")

        with self._connect() as conn:

            cursor = conn.execute(
                """
                INSERT INTO bmi_records
                (
                    name,
                    age,
                    gender,
                    height_cm,
                    weight_kg,
                    bmi,
                    category,
                    body_fat,
                    bmr,
                    calories,
                    record_date,
                    record_time
                )

                VALUES
                (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    name,
                    age,
                    gender,
                    height_cm,
                    weight_kg,
                    bmi,
                    category,
                    body_fat,
                    bmr,
                    calories,
                    record_date,
                    record_time,
                ),
            )

            conn.commit()

            return cursor.lastrowid
            # --------------------------------------------------
    # READ OPERATIONS
    # --------------------------------------------------

    def get_all_records(self) -> List[sqlite3.Row]:
        """Returns all records (newest first)."""
        with self._connect() as conn:
            return conn.execute(
                "SELECT * FROM bmi_records ORDER BY id DESC"
            ).fetchall()

    def get_record_by_id(self, record_id: int):
        """Return a single record by ID."""
        with self._connect() as conn:
            return conn.execute(
                "SELECT * FROM bmi_records WHERE id = ?",
                (record_id,),
            ).fetchone()

    def get_records_by_name(self, name: str):
        with self._connect() as conn:
            return conn.execute(
                """
                SELECT *
                FROM bmi_records
                WHERE name LIKE ?
                ORDER BY id DESC
                """,
                (f"%{name}%",),
            ).fetchall()

    def search_records(self, query: str):
        """Search by name, category, date or BMI."""
        like = f"%{query}%"

        with self._connect() as conn:
            return conn.execute(
                """
                SELECT *
                FROM bmi_records
                WHERE
                    name LIKE ?
                    OR category LIKE ?
                    OR record_date LIKE ?
                    OR CAST(bmi AS TEXT) LIKE ?
                ORDER BY id DESC
                """,
                (
                    like,
                    like,
                    like,
                    like,
                ),
            ).fetchall()

    def get_trend_for_name(
        self,
        name: str,
        limit: int = 10,
    ):
        with self._connect() as conn:

            rows = conn.execute(
                """
                SELECT record_date, bmi
                FROM bmi_records
                WHERE name = ?
                ORDER BY id DESC
                LIMIT ?
                """,
                (
                    name,
                    limit,
                ),
            ).fetchall()

        rows = list(reversed(rows))

        return [
            (row["record_date"], row["bmi"])
            for row in rows
        ]

    def get_recent_records(
        self,
        limit: int = 20,
    ):
        """Used by the BMI Trend chart."""

        with self._connect() as conn:

            rows = conn.execute(
                """
                SELECT record_date, bmi
                FROM bmi_records
                ORDER BY id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()

        rows = list(reversed(rows))

        return [
            (row["record_date"], row["bmi"])
            for row in rows
        ]
        # --------------------------------------------------
    # UPDATE OPERATIONS
    # --------------------------------------------------

    def update_record(self, record_id: int, **fields) -> None:
        """Update selected fields of a record."""
        if not fields:
            return

        columns = ", ".join(f"{key} = ?" for key in fields)
        values = list(fields.values())
        values.append(record_id)

        with self._connect() as conn:
            conn.execute(
                f"UPDATE bmi_records SET {columns} WHERE id = ?",
                values,
            )
            conn.commit()

    # --------------------------------------------------
    # DELETE OPERATIONS
    # --------------------------------------------------

    def delete_record(self, record_id: int) -> None:
        with self._connect() as conn:
            conn.execute(
                "DELETE FROM bmi_records WHERE id = ?",
                (record_id,),
            )
            conn.commit()

    def clear_all(self) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM bmi_records")
            conn.commit()