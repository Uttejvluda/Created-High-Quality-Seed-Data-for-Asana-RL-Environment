# How to Run the Asana Simulation Generator

## Issue Fixed
✅ **SQLAlchemy compatibility with Python 3.13** - Updated to SQLAlchemy >=2.0.36

## Step-by-Step Commands

### 1. Activate Virtual Environment (if not already activated)
```powershell
.\.venv\Scripts\activate
```

### 2. Upgrade Dependencies (Important!)
```powershell
pip install --upgrade -r requirements.txt
```

This will install SQLAlchemy 2.0.45+ which is compatible with Python 3.13.

### 3. Create .env File (Optional)
Create a `.env` file in the project root with:

```env
SIM_START_DATE=2025-07-01
SIM_END_DATE=2026-01-01
TOTAL_USERS=7500
USE_LLM=false
OPENAI_API_KEY=your-openai-key-here
```

**Note:** 
- Set `USE_LLM=true` if you want realistic LLM-generated content (requires valid OpenAI API key)
- With `USE_LLM=false`, the generator uses template-based content (no API calls needed)

### 4. Run the Generator
```powershell
python src/main.py
```
### 5. VIEW the DATABASE
```powershell
python view_database.py
```


### Expected Output
You should see:
```
INFO Simulation window: 2025-07-01 to 2026-01-01, total_users=7500, use_llm=False
INFO Generating organization
INFO Generating teams
INFO Generating users and memberships
INFO Generating projects and sections
INFO Generating tasks, subtasks, comments, attachments, and tags
INFO Generated X tasks, Y subtasks, Z comments, W attachments
Generation complete. Row counts:
- organizations: 1
- teams: 5
- users: 7500
- team_memberships: 7500
- projects: 80
- sections: 320
- tasks: [varies]
- subtasks: [varies]
- comments: [varies]
- custom_fields: [varies]
- custom_field_values: [varies]
- tags: 20
- task_tags: [varies]
- attachments: [varies]
SQLite DB written to: output\asana_simulation.sqlite
```

### Troubleshooting

**If you still get SQLAlchemy errors:**
1. Make sure you're in the virtual environment: `.\.venv\Scripts\activate`
2. Uninstall and reinstall SQLAlchemy:
   ```powershell
   pip uninstall SQLAlchemy
   pip install SQLAlchemy>=2.0.36
   ```

**If you get import errors:**
- Make sure you're running from the project root directory
- Check that all files in `src/` exist

**If generation is slow:**
- This is normal for 7500 users - it may take 5-15 minutes depending on your machine
- With `USE_LLM=true`, it will be slower due to API calls

### Database Location
The final database will be saved at:
```
output\asana_simulation.sqlite
```

You can open this file with any SQLite browser (DB Browser for SQLite, DBeaver, etc.) or query it programmatically.

