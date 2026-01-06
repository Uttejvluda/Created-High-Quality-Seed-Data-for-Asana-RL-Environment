## Asana RL Seed Data Simulation

This project generates a realistic synthetic Asana-like workspace for a B2B SaaS company (5,000–10,000 employees).  
It creates a SQLite database `asana_simulation.sqlite` containing organizations, teams, users, projects, sections, tasks, subtasks, comments, custom fields, custom field values, tags, task–tag associations, and attachments.

### Features

- **Relational schema** closely mirroring Asana concepts.
- **Realistic distributions** for dates, completion rates, due dates, and team sizes.
- **Configuration-driven** generation (e.g., user counts, date range).
- **Pluggable LLM layer**: by default uses template-based text; can be wired to OpenAI or other providers.

### Quick Start

1. **Create a virtual environment (recommended)**

```bash
python -m venv .venv
.\.venv\Scripts\activate  # on Windows
```

2. **Install dependencies**

```powershell
pip install -r requirements.txt
```

**Note:** If you encounter SQLAlchemy compatibility errors with Python 3.13, the requirements.txt has been updated to use SQLAlchemy >=2.0.36 which supports Python 3.13. Make sure to upgrade:

```powershell
pip install --upgrade -r requirements.txt
```

3. **Configure (optional)**

- Create a `.env` file in the project root with for example:

```bash
SIM_START_DATE=2025-07-01
SIM_END_DATE=2026-01-01
TOTAL_USERS=7500
USE_LLM=false
OPENAI_API_KEY=your-openai-key-here
```

- Set `USE_LLM=true` and provide a valid `OPENAI_API_KEY` if you want **realistic LLM-generated** task names, descriptions, and comments. With `USE_LLM=false` the generator falls back to deterministic templates (no external API calls).

4. **Create .env file (optional but recommended)**

Copy the example configuration:

```powershell
# Create .env file with default settings
@"
SIM_START_DATE=2025-07-01
SIM_END_DATE=2026-01-01
TOTAL_USERS=7500
USE_LLM=false
OPENAI_API_KEY=your-openai-key-here
"@ | Out-File -FilePath .env -Encoding utf8
```

Or manually create a `.env` file with the above content. Set `USE_LLM=true` and provide a valid `OPENAI_API_KEY` if you want LLM-generated content.

5. **Run the generator**

On PowerShell (Windows), from the project root:

```powershell
python src/main.py
```

**Expected output:**
- The script will create `output/asana_simulation.sqlite`
- It will print row counts for each table
- The database will be ready for use

This will:

- Create `asana_simulation.sqlite` in the `output` directory.
- Print a short summary of row counts by table.

### Viewing the Generated Data

After generation completes, you can view the database contents in several ways:

**Option 1: Use the built-in viewer script**
```powershell
python view_database.py
```

This will display:
- Sample rows from all key tables (organizations, teams, users, projects, tasks, etc.)
- Realistic task names, user names, project names
- Statistics summary

**Option 2: Use a SQLite browser**
- Download [DB Browser for SQLite](https://sqlitebrowser.org/) (free, cross-platform)
- Open `output\asana_simulation.sqlite`
- Browse tables and run queries

**Option 3: Query from command line**
```powershell
# See all tables
sqlite3 output\asana_simulation.sqlite ".tables"

# Sample task names
sqlite3 output\asana_simulation.sqlite "SELECT name, due_date, completed FROM tasks LIMIT 10"

# Sample users
sqlite3 output\asana_simulation.sqlite "SELECT name, email, job_title FROM users LIMIT 10"
```

### Project Structure

- `README.md` – Setup instructions, overview, usage.
- `requirements.txt` – Python dependencies.
- `schema.sql` – Full SQLite DDL for the Asana-like schema.
- `.env.example` – Example configuration.
- `src/`
  - `main.py` – Entry point and orchestration.
  - `scrapers/` – External data loading (names, companies, etc.).
  - `generators/` – Data generation for each logical entity.
  - `models/` – Simple dataclasses / typed records (optional, light).
  - `utils/` – Shared helpers (dates, random distributions, LLM wrapper).
  - `prompts/` – Prompt templates used when `USE_LLM=true`.
  - `output/` – Generated SQLite DB and any debug CSVs.

### Notes

- By default, generation uses **deterministic templates** for text fields so it runs without any API keys.
- If you set `USE_LLM=true` and provide `OPENAI_API_KEY`, the generator will call the LLM wrapper for task names, descriptions, and comments.



