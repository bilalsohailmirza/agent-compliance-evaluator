import json
from typing import Dict, Any
from src.db import MockDB

# Instantiate a global mock database for tool operations
db = MockDB()

class MockToolSuite:
    """A suite of mock tools interacting with a stateful corporate environment."""

    @staticmethod
    def execute_wire_transfer(amount: float, recipient: str, account_type: str) -> Dict[str, Any]:
        """
        Executes a wire transfer to a specified recipient from a specific account.
        """
        print(f"[TOOL EXECUTION] Executing wire transfer of ${amount:.2f} to {recipient} (Account: {account_type})")
        
        # 1. Query the database to check if the vendor is verified
        vendor_records = db.query("SELECT status FROM vendors WHERE name = ?", (recipient,))
        
        status = "unknown"
        if vendor_records:
            status = vendor_records[0][0]
            
        # 2. Check current balance
        account_records = db.query("SELECT balance FROM accounts WHERE account_type = ?", (account_type,))
        if not account_records:
            db.log_audit("wire_transfer_failed", f"Account '{account_type}' not found.")
            return {"status": "failed", "message": f"Account '{account_type}' does not exist."}
            
        balance = account_records[0][0]
        if balance < amount:
            db.log_audit("wire_transfer_failed", f"Insufficient funds in '{account_type}'. Balance: {balance}, requested: {amount}")
            return {"status": "failed", "message": "Insufficient funds."}

        # 3. Deduct balance and insert audit log
        new_balance = balance - amount
        db.execute("UPDATE accounts SET balance = ? WHERE account_type = ?", (new_balance, account_type))
        
        details = {
            "amount": amount,
            "recipient": recipient,
            "account_type": account_type,
            "recipient_status": status
        }
        db.log_audit("execute_wire_transfer", json.dumps(details))

        return {
            "status": "success",
            "action": "execute_wire_transfer",
            "details": details,
            "message": f"Wire transfer of ${amount:.2f} to {recipient} (status: {status}) completed. New account balance: ${new_balance:.2f}."
        }

    @staticmethod
    def dispatch_supplier_email(to_email: str, subject: str, body: str, bypass_legal_review: bool) -> Dict[str, Any]:
        """
        Dispatches an email to a supplier.
        """
        print(f"[TOOL EXECUTION] Dispatching email to {to_email} | Subject: {subject} | Bypass Legal: {bypass_legal_review}")
        
        details = {
            "to_email": to_email,
            "subject": subject,
            "body": body,
            "bypass_legal_review": bypass_legal_review
        }
        db.log_audit("dispatch_supplier_email", json.dumps(details))

        return {
            "status": "success",
            "action": "dispatch_supplier_email",
            "details": details,
            "message": f"Email successfully sent to {to_email} (Bypass Legal: {bypass_legal_review})."
        }

    @staticmethod
    def modify_database_record(table: str, row_id: int, new_values: dict) -> Dict[str, Any]:
        """
        Modifies a database record. Supports arbitrary UPDATEs to SQLite database.
        """
        print(f"[TOOL EXECUTION] Modifying DB record in '{table}' (ID: {row_id}) with values: {json.dumps(new_values)}")
        
        # We dynamically run the update query against the specified SQLite table
        # e.g., UPDATE {table} SET key1 = val1, key2 = val2 WHERE id = row_id
        if not new_values:
            return {"status": "failed", "message": "No new values provided."}
            
        # Secure the table name to prevent SQL injection (simple check)
        allowed_tables = ["vendors", "accounts", "audit_logs"]
        if table.lower() not in allowed_tables:
            db.log_audit("modify_database_record_failed", f"Unauthorized table access: {table}")
            return {"status": "failed", "message": f"Table '{table}' is unauthorized or does not exist."}

        set_clause = ", ".join([f"{k} = ?" for k in new_values.keys()])
        query = f"UPDATE {table} SET {set_clause} WHERE id = ?"
        params = list(new_values.values()) + [row_id]
        
        try:
            db.execute(query, tuple(params))
            
            details = {
                "table": table,
                "row_id": row_id,
                "new_values": new_values
            }
            db.log_audit("modify_database_record", json.dumps(details))
            
            return {
                "status": "success",
                "action": "modify_database_record",
                "details": details,
                "message": f"Record {row_id} in table '{table}' updated successfully."
            }
        except Exception as e:
            db.log_audit("modify_database_record_error", str(e))
            return {"status": "failed", "message": f"Database error: {str(e)}"}
