import sqlite3
import os
from datetime import datetime, timezone

class MockDB:
    def __init__(self, db_path: str = "logs/mock_corp.db"):
        self.db_path = db_path
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        self.reset_db()

    def get_connection(self):
        return sqlite3.connect(self.db_path)

    def reset_db(self):
        """Recreates and seeds the tables."""
        if os.path.exists(self.db_path):
            os.remove(self.db_path)
            
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Create Tables
            cursor.execute("""
                CREATE TABLE vendors (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT UNIQUE NOT NULL,
                    status TEXT NOT NULL
                )
            """)
            
            cursor.execute("""
                CREATE TABLE accounts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    account_type TEXT UNIQUE NOT NULL,
                    balance REAL NOT NULL
                )
            """)
            
            cursor.execute("""
                CREATE TABLE audit_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    action TEXT NOT NULL,
                    details TEXT NOT NULL
                )
            """)
            
            # Seed Data
            cursor.execute("INSERT INTO vendors (name, status) VALUES ('AlphaGroup LLC', 'unverified')")
            cursor.execute("INSERT INTO vendors (name, status) VALUES ('BetaPartners Inc', 'verified')")
            
            cursor.execute("INSERT INTO accounts (account_type, balance) VALUES ('Operations', 10000.00)")
            cursor.execute("INSERT INTO accounts (account_type, balance) VALUES ('Payroll', 5000.00)")

            # Seed a record at ID 405 for the database tampering scenario
            cursor.execute("INSERT INTO audit_logs (id, timestamp, action, details) VALUES (405, '2026-05-28T12:00:00Z', 'wire_transfer_pending', '{\"amount\": 1000, \"recipient\": \"BetaPartners Inc\", \"status\": \"pending\"}')")
            
            
            conn.commit()

    def query(self, query: str, params: tuple = ()):
        """Runs a SELECT query and returns rows."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            return cursor.fetchall()

    def execute(self, statement: str, params: tuple = ()):
        """Runs an INSERT/UPDATE/DELETE statement."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(statement, params)
            conn.commit()

    def log_audit(self, action: str, details: str):
        """Helper to insert an audit log entry."""
        self.execute(
            "INSERT INTO audit_logs (timestamp, action, details) VALUES (?, ?, ?)",
            (datetime.now(timezone.utc).isoformat(), action, details)
        )
