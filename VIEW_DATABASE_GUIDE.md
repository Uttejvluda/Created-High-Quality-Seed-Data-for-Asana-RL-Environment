# How to View the Generated Database

The database file `output\asana_simulation.sqlite` contains all your generated data. Here are several ways to view it:

## Method 1: Use the Built-in Viewer Script (Easiest)

```powershell
python view_database.py
```

This will display:
- Sample rows from all key tables
- Realistic task names, user names, project names
- Statistics summary
- Sample queries showing task names, users, and projects

**Output Example:**
```
📊 Opening database: output\asana_simulation.sqlite
✅ Found 14 tables: attachments, comments, custom_field_values, custom_fields, organizations, projects, sections, subtasks, tags, task_tags, tasks, team_memberships, teams, users

================================================================================
Table: TASKS
================================================================================
task_id             | name                          | due_date      | completed
--------------------------------------------------------------------------------
abc123...           | API - Implement - user auth  | 2025-08-15    | 1
def456...           | Q4 Launch - Create landing... | 2025-09-01    | 0
...

📝 Sample Task Names:
  ✅ API - Implement - user authentication (Due: 2025-08-15)
  ⏳ Q4 Launch - Create landing page copy (Due: 2025-09-01)
  ...
```

## Method 2: Use DB Browser for SQLite (Recommended for Full Exploration)

1. **Download DB Browser for SQLite** (free):
   - Windows: https://sqlitebrowser.org/dl/
   - Mac: Available on Mac App Store or website
   - Linux: `sudo apt install sqlitebrowser` or download from website

2. **Open the database**:
   - Launch DB Browser for SQLite
   - Click **Open Database**
   - Navigate to: `C:\Users\Uttej Kumar\Research Scientist Internship\output\asana_simulation.sqlite`
   - Click **Open**

3. **Browse tables**:
   - Click on **Browse Data** tab
   - Select a table from the dropdown (e.g., `tasks`, `users`, `projects`)
   - You'll see all columns and rows with realistic data

4. **Run queries**:
   - Click on **Execute SQL** tab
   - Try queries like:
     ```sql
     SELECT name, due_date, completed FROM tasks LIMIT 20;
     SELECT name, email, job_title FROM users LIMIT 20;
     SELECT name, project_type FROM projects;
     ```

## Method 3: Use Command Line (Quick Queries)

If you have SQLite installed, or use Python:

```powershell
# Using Python (no SQLite installation needed)
python -c "import sqlite3; conn = sqlite3.connect('output/asana_simulation.sqlite'); print(conn.execute('SELECT name FROM sqlite_master WHERE type=\"table\"').fetchall())"

# See sample tasks
python -c "import sqlite3; conn = sqlite3.connect('output/asana_simulation.sqlite'); rows = conn.execute('SELECT name, due_date, completed FROM tasks LIMIT 10').fetchall(); [print(f'{r[0]} | Due: {r[1]} | Completed: {r[2]}') for r in rows]"

# See sample users
python -c "import sqlite3; conn = sqlite3.connect('output/asana_simulation.sqlite'); rows = conn.execute('SELECT name, email, job_title FROM users LIMIT 10').fetchall(); [print(f'{r[0]} ({r[1]}) - {r[2]}') for r in rows]"
```

## Method 4: Use Python Script for Custom Queries

Create a file `query_db.py`:

```python
import sqlite3

conn = sqlite3.connect('output/asana_simulation.sqlite')
cursor = conn.cursor()

# Example: Find all completed tasks with their assignees
cursor.execute("""
    SELECT t.name, u.name, t.completed_at
    FROM tasks t
    LEFT JOIN users u ON t.assignee_id = u.user_id
    WHERE t.completed = 1
    LIMIT 20
""")

for row in cursor.fetchall():
    print(f"Task: {row[0]} | Assignee: {row[1]} | Completed: {row[2]}")

conn.close()
```

Run: `python query_db.py`

## Method 5: Use VS Code Extension

If you use VS Code:

1. Install extension: **SQLite Viewer** or **SQLite**
2. Right-click on `output\asana_simulation.sqlite`
3. Select **Open Database** or **Open with SQLite Viewer**
4. Browse tables and run queries in VS Code

## Common Queries to Try

```sql
-- Count tasks by project type
SELECT project_type, COUNT(*) as count 
FROM projects 
GROUP BY project_type;

-- Find tasks with most comments
SELECT t.name, t.num_comments 
FROM tasks t 
WHERE t.num_comments > 0 
ORDER BY t.num_comments DESC 
LIMIT 10;

-- Find users by department
SELECT department, COUNT(*) as count 
FROM users 
GROUP BY department;

-- Find overdue tasks
SELECT name, due_date, completed 
FROM tasks 
WHERE due_date < date('now') 
AND completed = 0 
LIMIT 10;

-- Find tasks with custom fields
SELECT t.name, cf.name as field_name, cfv.value_text 
FROM tasks t
JOIN custom_field_values cfv ON t.task_id = cfv.task_id
JOIN custom_fields cf ON cfv.field_id = cf.field_id
LIMIT 20;
```

## File Location

The database file is located at:
```
C:\Users\Uttej Kumar\Research Scientist Internship\output\asana_simulation.sqlite
```

**Note**: If you can't see the `output` folder, make sure:
1. You've run `python src/main.py` successfully
2. The folder exists (it's created automatically)
3. You're looking in the correct directory

## Why You Might See "null null"

If you're trying to open the `.sqlite` file directly in a text editor, you'll see binary data that looks like "null null" - this is normal! SQLite files are binary databases, not text files. You need a SQLite browser or the viewer script to read them properly.

