"""
Simple script to view the Asana simulation database contents.
Run this after generating the database to see realistic data.
"""
import sqlite3
from pathlib import Path
from typing import Any

DB_PATH = Path("output/asana_simulation.sqlite")


def print_table(conn: sqlite3.Connection, table_name: str, limit: int = 10) -> None:
    """Print sample rows from a table."""
    cursor = conn.execute(f"SELECT * FROM {table_name} LIMIT {limit}")
    columns = [desc[0] for desc in cursor.description]
    
    print(f"\n{'='*80}")
    print(f"Table: {table_name.upper()}")
    print(f"{'='*80}")
    
    # Print column headers
    print(" | ".join(f"{col:20}" for col in columns))
    print("-" * 80)
    
    # Print rows
    for row in cursor.fetchall():
        print(" | ".join(str(val)[:20] if val is not None else "NULL" for val in row))
    
    # Print total count
    total = conn.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()[0]
    print(f"\nTotal rows: {total}")


def main() -> None:
    if not DB_PATH.exists():
        print(f"[ERROR] Database not found at: {DB_PATH}")
        print("   Please run 'python src/main.py' first to generate the database.")
        return
    
    print(f"[INFO] Opening database: {DB_PATH}")
    conn = sqlite3.connect(str(DB_PATH))
    
    # Get all tables
    tables = [
        row[0] 
        for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
        ).fetchall()
    ]
    
    print(f"\n[SUCCESS] Found {len(tables)} tables: {', '.join(tables)}")
    
    # Show key tables with realistic data
    key_tables = [
        "organizations",
        "teams", 
        "users",
        "projects",
        "sections",
        "tasks",
        "subtasks",
        "comments",
        "tags",
        "custom_fields",
    ]
    
    for table in key_tables:
        if table in tables:
            print_table(conn, table, limit=5)
    
    # Show some sample queries
    print(f"\n{'='*80}")
    print("SAMPLE QUERIES")
    print(f"{'='*80}")
    
    # Sample task names
    print("\n=== Sample Task Names ===")
    tasks = conn.execute(
        "SELECT name, due_date, completed FROM tasks LIMIT 10"
    ).fetchall()
    for name, due_date, completed in tasks:
        status = "[DONE]" if completed else "[PENDING]"
        print(f"  {status} {name} (Due: {due_date})")
    
    # Sample user names and emails
    print("\n=== Sample Users ===")
    users = conn.execute(
        "SELECT name, email, job_title, department FROM users LIMIT 10"
    ).fetchall()
    for name, email, job_title, dept in users:
        print(f"  {name} ({email}) - {job_title} in {dept}")
    
    # Sample project names
    print("\n=== Sample Projects ===")
    projects = conn.execute(
        "SELECT name, project_type, workflow_type FROM projects LIMIT 10"
    ).fetchall()
    for name, ptype, wtype in projects:
        print(f"  {name} ({ptype} / {wtype})")
    
    # Statistics
    print(f"\n{'='*80}")
    print("STATISTICS")
    print(f"{'='*80}")
    
    stats = {
        "Total Users": conn.execute("SELECT COUNT(*) FROM users").fetchone()[0],
        "Total Teams": conn.execute("SELECT COUNT(*) FROM teams").fetchone()[0],
        "Total Projects": conn.execute("SELECT COUNT(*) FROM projects").fetchone()[0],
        "Total Tasks": conn.execute("SELECT COUNT(*) FROM tasks").fetchone()[0],
        "Completed Tasks": conn.execute("SELECT COUNT(*) FROM tasks WHERE completed = 1").fetchone()[0],
        "Total Comments": conn.execute("SELECT COUNT(*) FROM comments").fetchone()[0],
        "Total Tags": conn.execute("SELECT COUNT(*) FROM tags").fetchone()[0],
    }
    
    for key, value in stats.items():
        print(f"  {key}: {value:,}")
    
    conn.close()
    print(f"\n[SUCCESS] Database viewer complete!")
    print(f"   To explore more, use a SQLite browser like DB Browser for SQLite")
    print(f"   or run custom queries: sqlite3 {DB_PATH}")


if __name__ == "__main__":
    main()

