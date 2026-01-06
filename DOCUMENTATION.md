# Research Scientist Internship: Take-Home Assignment
## Creating High-Quality Seed Data for Asana RL Environment

**Author:** [AVULA UTTEJ KUMAR]  
**Date:** January 2026  
**Repository:** [[GitHub Link](https://github.com/Uttejvluda/Created-High-Quality-Seed-Data-for-Asana-RL-Environment)]

---

## Table of Contents

1. [Database Schema](#section-a-database-schema)
2. [Seed Data Methodology](#section-b-seed-data-methodology)
   - Organizations
   - Teams
   - Users
   - Team Memberships
   - Projects
   - Sections
   - Tasks
   - Subtasks
   - Comments
   - Custom Fields
   - Custom Field Values
   - Tags
   - Task-Tag Associations
   - Attachments
3. [Temporal Consistency](#temporal-consistency)
4. [Relational Consistency](#relational-consistency)
5. [Data Sources](#data-sources)

---

## Section A: Database Schema

### Overview

The database schema simulates an Asana workspace for a B2B SaaS company with 5,000-10,000 employees. The schema includes all core Asana entities: organizations, teams, users, projects, sections, tasks, subtasks, comments, custom fields, tags, and attachments.

### Entity-Relationship Diagram

```
┌─────────────────┐
│ Organizations   │
└────────┬────────┘
         │
         ├───┐
         │   │
    ┌────▼───▼────┐      ┌──────────────┐
    │    Teams    │◄─────┤ Team         │
    └────┬───┬────┘      │ Memberships  │
         │   │           └──────┬───────┘
         │   │                  │
    ┌────▼───▼────┐      ┌──────▼───────┐
    │  Projects   │      │    Users    │
    └────┬───┬────┘      └──────────────┘
         │   │
    ┌────▼───▼────┐
    │  Sections   │
    └────┬───┬────┘
         │   │
    ┌────▼───▼────┐      ┌──────────────┐
    │   Tasks     │◄─────┤  Subtasks    │
    └────┬───┬────┘      └──────────────┘
         │   │
    ┌────▼───▼────┐      ┌──────────────┐
    │  Comments   │      │ Attachments  │
    └─────────────┘      └──────────────┘
         │
    ┌────▼──────────────┐
    │  Custom Fields    │
    └────┬──────────────┘
         │
    ┌────▼──────────────┐
    │ Custom Field      │
    │ Values            │
    └───────────────────┘
         │
    ┌────▼──────────────┐      ┌──────────────┐
    │      Tags          │◄─────┤ Task-Tag     │
    └────────────────────┘      │ Associations│
                                 └──────────────┘
```

### Schema Design Decisions

#### Custom Fields Handling

Custom fields are implemented using two tables:
- **`custom_fields`**: Defines field schemas (name, type, enum options) at organization or project level
- **`custom_field_values`**: Stores actual values per task, using separate columns (`value_text`, `value_number`, `value_enum_option_id`, `value_date`, `value_people_id`) based on field type

**Rationale**: This approach allows flexible custom field definitions while maintaining type safety and efficient querying. Only one value column is populated per row, matching the field's type.

#### Task Hierarchy

Tasks and subtasks are stored in separate tables:
- **`tasks`**: Top-level tasks with `parent_task_id = NULL`
- **`subtasks`**: Child tasks with `parent_task_id` referencing the parent task

**Rationale**: This separation allows different schemas for tasks vs subtasks (e.g., subtasks may have simpler metadata) and enables efficient queries for task hierarchies.

### Complete Schema (DDL)

See `schema.sql` in the repository for the complete SQLite DDL. Key tables include:

- `organizations` - Workspace/org entity
- `teams` - Organizational units (Engineering, Marketing, etc.)
- `users` - People in the organization
- `team_memberships` - Many-to-many user-team relationships
- `projects` - Collections of tasks
- `sections` - Subdivisions within projects
- `tasks` - Fundamental work units
- `subtasks` - Nested child tasks
- `comments` - Activity and discussion
- `custom_fields` - Field definitions
- `custom_field_values` - Field values per task
- `tags` - Cross-project labels
- `task_tags` - Task-tag associations
- `attachments` - Files attached to tasks

---

## Section B: Seed Data Methodology

This section provides a column-by-column breakdown of data generation strategies for each table.

### 1. Organizations

**Represents top-level workspace/organization entity**

| Column | Data Type | Source Strategy | Methodology & Justification |
|--------|-----------|-----------------|---------------------------|
| `organization_id` | TEXT (UUID) | Generated | UUIDv4 generation using `uuid.uuid4()`, hyphens removed to simulate Asana's GID format |
| `name` | TEXT | Scraped | Company names from curated list of 50-100 real B2B SaaS companies (e.g., Stripe, Salesforce, Atlassian). Ensures realistic, recognizable company names instead of placeholders |
| `domain` | TEXT | Derived | Derived from `name` by lowercasing, stripping spaces/special chars, appending `.com` (e.g., "Stripe" → `stripe.com`). Simplifies email generation while maintaining realism |
| `created_at` | TIMESTAMP | Synthetic | Set to `SIMULATION_START_DATE` (default: 6 months before simulation end). Represents when company started using Asana, provides full 6-month activity window |
| `is_organization` | BOOLEAN | Constant | Always `TRUE` to reflect verified corporate organization vs. personal workspace |
| `settings` | JSON | Synthetic | Static JSON with realistic workspace settings: `{"default_view": "list", "color_coding_enabled": true, "time_tracking_enabled": true, "week_start": "monday"}` |

---

### 2. Teams

**Organizational units within the company (Engineering, Marketing, etc.)**

| Column | Data Type | Source Strategy | Methodology & Justification |
|--------|-----------|-----------------|---------------------------|
| `team_id` | TEXT (UUID) | Generated | UUIDv4 with hyphens removed |
| `organization_id` | TEXT (FK) | Derived | Foreign key to `organizations.organization_id` |
| `name` | TEXT | Constant | Fixed set: `Engineering`, `Product`, `Marketing`, `Sales`, `Operations`. Reflects typical B2B SaaS org structure |
| `description` | TEXT | Template | Short templates like "Software development and infrastructure", "Product strategy and roadmap", etc. Varies per team for realism |
| `team_type` | TEXT | Constant | Enum: `engineering`, `product`, `marketing`, `sales`, `operations`. Used for downstream logic (project types, task naming patterns) |
| `created_at` | TIMESTAMP | Synthetic | Set equal to `organizations.created_at`. Assumes core teams existed when company adopted Asana |

**Team Size Distribution (for user allocation):**
- Engineering: 35% (largest team in tech companies)
- Sales: 25% (significant for B2B SaaS)
- Marketing: 15%
- Operations: 15% (HR, Finance, Legal)
- Product: 10%

**Source**: Based on typical B2B SaaS company structure from industry reports and public org charts.

---

### 3. Users

**People in the organization who can be assigned tasks and belong to teams**

| Column | Data Type | Source Strategy | Methodology & Justification |
|--------|-----------|-----------------|---------------------------|
| `user_id` | TEXT (UUID) | Generated | UUIDv4 with hyphens removed |
| `organization_id` | TEXT (FK) | Derived | Foreign key to `organizations.organization_id` |
| `email` | TEXT | Generated | Generated from names + org domain using patterns: 70% `firstname.lastname@domain`, 20% `flastname@domain`, 10% `firstnamel@domain`. Ensures uniqueness by appending `_<number>` if collision detected. Reflects realistic corporate email diversity |
| `name` | TEXT | Scraped | Generated from Faker library using US Census Bureau-style name frequency data. Top ~100 male/female first names and top ~100 last names, weighted by frequency. 50/50 gender split in name selection. **Source**: Faker's `en_US` locale which incorporates census data |
| `role` | TEXT | Synthetic | Enum: `admin`, `member`, `guest`. Distribution: 5% `admin`, 93% `member`, 2% `guest`. Based on typical Asana workspace usage (few admins, majority members) |
| `job_title` | TEXT | Template + Heuristics | Assigned from department-specific lists. Examples: Engineering → `Software Engineer`, `Senior Software Engineer`, `Tech Lead`, `Engineering Manager`; Sales → `Account Executive`, `Sales Manager`; Marketing → `Content Marketing Manager`, etc. Weighted so individual contributors dominate (~70-80%) |
| `department` | TEXT | Derived | One of `Engineering`, `Product`, `Marketing`, `Sales`, `Operations`. Used to tie users to primary team; sampled according to team distribution (35/25/15/15/10) |
| `created_at` | TIMESTAMP | Synthetic | User "join date" uniformly sampled between `SIMULATION_START_DATE` and `SIMULATION_END_DATE - 30 days`. Ensures every user has at least 30 days of potential activity |
| `is_active` | BOOLEAN | Synthetic | 98% `TRUE`, 2% `FALSE` to reflect small cohort of deactivated/inactive users |
| `photo_url` | TEXT | Generated | Placeholder avatar URLs using pravatar.cc service: `https://i.pravatar.cc/150?u={email}`. Provides consistent, unique avatars per user |

**User Generation Steps:**
1. Calculate users per team based on `TEAM_DISTRIBUTION` percentages
2. For each user:
   - Generate name from Faker (weighted by frequency)
   - Create email from name + company domain (ensure uniqueness)
   - Set `department` by team allocation
   - Assign `job_title` from department-specific title pools
   - Sample `created_at` join date within allowed window
   - Assign `role` (5% chance admin, 2% chance guest)
   - Set `is_active` with 98% chance TRUE

---

### 4. Team Memberships

**Many-to-many relationship between users and teams**

| Column | Data Type | Source Strategy | Methodology & Justification |
|--------|-----------|-----------------|---------------------------|
| `membership_id` | TEXT (UUID) | Generated | UUIDv4 with hyphens removed |
| `team_id` | TEXT (FK) | Derived | Foreign key to `teams.team_id` |
| `user_id` | TEXT (FK) | Derived | Foreign key to `users.user_id` |
| `joined_at` | TIMESTAMP | Derived | Set equal to `users.created_at` for user's primary team. For secondary memberships (cross-functional), sampled between `users.created_at` and `SIMULATION_END_DATE` |
| `is_team_lead` | BOOLEAN | Synthetic | For each team, ~5% of members flagged as `TRUE`, approximating typical 1 lead per 15-20 people ratio. Chosen from most senior job titles first (e.g., Manager, Lead) |

**Consistency Rules:**
- Users' **primary** membership `team_id` must match their `department`
- Unique constraint on (`team_id`, `user_id`) prevents duplicate memberships
- `joined_at >= users.created_at` and `joined_at >= teams.created_at`

---

### 5. Projects

**Collections of tasks organized around goals/initiatives**

| Column | Data Type | Source Strategy | Methodology & Justification |
|--------|-----------|-----------------|---------------------------|
| `project_id` | TEXT (UUID) | Generated | UUIDv4 with hyphens removed |
| `organization_id` | TEXT (FK) | Derived | Foreign key to `organizations.organization_id` |
| `team_id` | TEXT (FK) | Derived | Foreign key to `teams.team_id`. Each project owned by single team |
| `name` | TEXT | Template + Heuristics | Team-specific naming patterns: Engineering → "Sprint {N} - {Component}", "Platform - Performance Improvements"; Marketing → "Q{N} Campaign - {Product} Awareness"; Sales → "Enterprise Pipeline - {Region}"; Operations → "Quarterly Finance Close - Q{N}". Templates parameterized using quarter, region, product name lists |
| `description` | TEXT | Template | Short, 1-3 sentence description: "Project for {team_name} team to manage {goal} over Q{N}." Some variation via templated phrases |
| `project_type` | TEXT | Synthetic | Enum: `sprint`, `kanban`, `timeline`, `calendar`, `list`. Distribution approximating Asana usage: Sprint 30%, Kanban 25%, Timeline 20%, List 20%, Calendar 5%. **Source**: Based on Asana's public usage patterns and project type documentation |
| `workflow_type` | TEXT | Derived | Mirrors `team_type` (`engineering`, `product`, etc.). Helps drive LLM prompts and heuristics |
| `owner_id` | TEXT (FK) | Derived | Random active member of `team_id`. Mild weighting towards senior titles (manager/lead) |
| `created_at` | TIMESTAMP | Synthetic | Sampled between `SIMULATION_START_DATE` and `SIMULATION_END_DATE - 14 days`. Ensures projects not created at very end. Distribution mildly increasing over time to reflect adoption |
| `due_date` | DATE | Synthetic | For ~20% of projects, due date sampled 30-180 days after `created_at` (typical project timelines). 80% have `NULL` due_date (ongoing boards) |
| `is_archived` | BOOLEAN | Synthetic | Initial: mostly `FALSE`. Optionally 5-10% of older projects (created early, high completion) marked `TRUE` |
| `color` | TEXT | Synthetic | Uniformly sampled from Asana's 18-color palette (`light-pink`, `dark-blue`, etc.) |
| `privacy_setting` | TEXT | Constant | Fixed to `team` (visible to team by default) |

**Project Counts (for ~7,500-person org):**
- Engineering: ~25 projects
- Marketing: ~20 projects
- Product: ~15 projects
- Sales: ~10 projects
- Operations: ~10 projects
- **Total: ~80 projects** (realistic density for 6 months)

---

### 6. Sections

**Subdivisions within projects (columns in Kanban, stages in workflows)**

| Column | Data Type | Source Strategy | Methodology & Justification |
|--------|-----------|-----------------|---------------------------|
| `section_id` | TEXT (UUID) | Generated | UUIDv4 with hyphens removed |
| `project_id` | TEXT (FK) | Derived | Foreign key to `projects.project_id` |
| `name` | TEXT | Template | Based on `project_type`, aligned to Asana templates: Sprint → `["Backlog", "To Do", "In Progress", "In Review", "Done"]`; Kanban → `["To Do", "In Progress", "Blocked", "Done"]`; Timeline → `["Planning", "Execution", "Review", "Complete"]`; List/Calendar → `["To Do", "In Progress", "Done"]`. **Source**: Asana's default templates and common practice |
| `position` | INTEGER | Derived | Sequential 0-based index (0,1,2,...) within each project |
| `created_at` | TIMESTAMP | Derived | Equal to `projects.created_at` (sections created with project) |

**Consistency Rules:**
- Unique (`project_id`, `position`)
- Sections generated in fixed order matching chosen template
- Every task's `section_id` must reference a section for its `project_id`

---

### 7. Tasks

**Fundamental units of work; top-level tasks within projects**

| Column | Data Type | Source Strategy | Methodology & Justification |
|--------|-----------|-----------------|---------------------------|
| `task_id` | TEXT (UUID) | Generated | UUIDv4 with hyphens removed |
| `project_id` | TEXT (FK) | Derived | Foreign key to `projects.project_id` |
| `section_id` | TEXT (FK) | Derived | Foreign key to `sections.section_id`; chosen only among sections belonging to same `project_id` |
| `name` | TEXT | LLM + Templates | **LLM**: Generated via GPT-4-style LLM using prompts tailored to `project_type` and `workflow_type`. Engineering pattern: `"[Component] - [Action] - [Detail]"` (e.g., "API - Implement - User authentication endpoint"); Marketing: `"[Campaign] - [Deliverable]"`; Product: `"[Activity] - [Detail]"`. Prompt includes project name, team, section context; temperature ~0.8 for variety. **Template Fallback**: When LLM disabled, uses workflow-specific templates (Engineering: "API - Implement - user authentication", Marketing: "Q4 Launch - Create landing page copy", etc.) |
| `description` | TEXT | LLM + Templates | Three-length distribution: 20% empty (`NULL`), 50% brief (1-3 sentences), 30% detailed (multi-paragraph with bullets). **LLM Prompt**: "Generate a realistic task description for: '{task_name}'. Context: This is a {workflow_type} task in an enterprise B2B SaaS company. Detail level: {brief/detailed}. Use professional tone and markdown formatting." **Template Fallback**: Brief descriptions use simple templates; detailed ones include bullet points |
| `assignee_id` | TEXT (FK) | Derived | 85% of tasks assigned; 15% left `NULL`. When assigned, randomly select from active members of `project.team_id`, lightly balancing load |
| `created_by_id` | TEXT (FK) | Derived | Random active team member, independent of assignee (reflects manager-created tasks) |
| `created_at` | TIMESTAMP | Synthetic | Sampled between `projects.created_at` and `SIMULATION_END_DATE`. Time-of-day: 80% between 9:00-18:00 local time. Weekday distribution: Mon 25%, Tue 23%, Wed 22%, Thu 17%, Fri 10%, weekend 3% |
| `modified_at` | TIMESTAMP | Derived | Latest of `created_at`, `completed_at`, last comment timestamp |
| `due_date` | DATE | Synthetic + Heuristics | Global pattern: 25% due within 7 days, 40% within 30 days, 20% between 31-90 days, 10% `NULL`, 5% overdue. Avoid weekends for ~85% of due dates (shift Sat/Sun to Monday). **Source**: Based on sprint durations and planning horizons from agile methodology research |
| `start_date` | DATE | Synthetic | Filled for ~30% of tasks with due dates, set 1-7 days before `due_date`. Never before `created_at` |
| `completed` | BOOLEAN | Synthetic + Heuristics | Probabilities by `project_type`: Sprint 70-85%, Kanban 60-75%, Timeline 55-70%, List 50-65%, Calendar 65-80%. Older tasks have higher completion likelihood (age-based multiplier). **Source**: Asana's "Anatomy of Work" reports and productivity research |
| `completed_at` | TIMESTAMP | Derived | If `completed = TRUE`, sampled using log-normal distribution 1-21 days after `created_at`, constrained to `<= SIMULATION_END_DATE` |
| `completed_by_id` | TEXT (FK) | Derived | If completed: 80% equals `assignee_id` (if not NULL), otherwise random active team member |
| `priority` | TEXT | Synthetic | Enum: `low`, `medium`, `high`, `urgent`. Distribution: `medium` 55%, `high` 25%, `low` 15%, `urgent` 5% |
| `num_subtasks` | INTEGER | Derived | Populated after subtask generation: count of subtasks with `parent_task_id = task_id` |
| `num_comments` | INTEGER | Derived | Populated after comment generation |
| `num_attachments` | INTEGER | Derived | Populated after attachment generation |

**Task Generation Steps:**
1. For each project section, sample 5-15 tasks (triangular distribution)
2. For each task:
   - Generate `created_at` (workday hours, weekday-weighted)
   - Generate `name` (LLM if enabled, else template)
   - Determine description detail level (20% empty, 50% brief, 30% detailed)
   - Generate `description` (LLM if enabled, else template)
   - Assign to team member (85% probability)
   - Generate `due_date` (following distribution)
   - Determine completion status (based on project type completion rate)
   - If completed: generate `completed_at` (log-normal distribution)
   - Generate `priority` (30% probability)

---

### 8. Subtasks

**Child tasks nested under parent tasks**

| Column | Data Type | Source Strategy | Methodology & Justification |
|--------|-----------|-----------------|---------------------------|
| `subtask_id` | TEXT (UUID) | Generated | UUIDv4 with hyphens removed |
| `parent_task_id` | TEXT (FK) | Derived | Foreign key to `tasks.task_id`. 20-30% of tasks have subtasks (1-5 each) |
| `project_id` | TEXT (FK) | Derived | Copied from parent task's `project_id` |
| `name` | TEXT | LLM + Templates | Shorter instructions like "Implement success state UI", "Write unit tests for {component}". Template fallback uses parent task context |
| `description` | TEXT | LLM + Templates | Distribution: 50% empty, 40% brief (1-2 sentences), 10% detailed |
| `assignee_id` | TEXT (FK) | Derived | 70% inherit parent's assignee; 30% different team member; 20% unassigned |
| `created_at` | TIMESTAMP | Derived | Sampled between parent task's `created_at` and `parent_task_created_at + 7 days` |
| `due_date` | DATE | Synthetic | If parent has due date, 80% of subtasks' due dates between parent `created_at` and parent `due_date` |
| `completed` | BOOLEAN | Synthetic | Slightly higher completion than parent tasks (+5-10%) |
| `completed_at` | TIMESTAMP | Derived | If completed, between subtask `created_at` and parent task's `completed_at` (if parent completed) |

---

### 9. Comments

**Activity and discussion on tasks**

| Column | Data Type | Source Strategy | Methodology & Justification |
|--------|-----------|-----------------|---------------------------|
| `comment_id` | TEXT (UUID) | Generated | UUIDv4 with hyphens removed |
| `task_id` | TEXT (FK) | Derived | Foreign key to `tasks.task_id` |
| `user_id` | TEXT (FK) | Derived | Random active member of project's team; 40% equals `assignee_id`, 40% equals `created_by_id`, 20% other team member |
| `text` | TEXT | LLM + Templates | **LLM**: Generated via GPT-4 with prompt: "Write a short realistic Asana comment (1-3 sentences) about this task: '{task_name}'. Tone: concise, professional. Mention progress, blockers, or decisions." **Template Fallback**: 15 realistic templates like "LGTM! Ready to merge once CI passes", "Blocked on API access - waiting for credentials", "Quick update: making good progress on this" |
| `created_at` | TIMESTAMP | Synthetic | Sampled between task's `created_at` and `min(task.completed_at, SIMULATION_END_DATE)`. Comments cluster: first comment close to creation, subsequent ones around due date/completion |
| `comment_type` | TEXT | Synthetic | Enum: `comment`, `system`, `attachment`. Distribution: 85% `comment`, 10% `system` (auto-updates), 5% `attachment` |

**Comment Distribution:**
- 30% of tasks have 0 comments
- 50% have 1-3 comments
- 20% have 4+ comments

---

### 10. Custom Field Definitions

**User-defined fields (schema for custom fields)**

| Column | Data Type | Source Strategy | Methodology & Justification |
|--------|-----------|-----------------|---------------------------|
| `field_id` | TEXT (UUID) | Generated | UUIDv4 with hyphens removed |
| `organization_id` | TEXT (FK) | Derived | Foreign key to `organizations.organization_id` |
| `project_id` | TEXT (FK) | Derived | `NULL` for org-wide fields, otherwise FK to `projects.project_id` |
| `name` | TEXT | Template | Curated list: `Priority`, `Effort`, `Story Points`, `Sprint`, `Status`, `Impact`, `Customer Tier`, etc. Chosen based on project/team type |
| `field_type` | TEXT | Synthetic | Enum: `text`, `number`, `enum`, `date`, `people`. Distribution: ~40% `enum`, 30% `number`, 20% `text`, 5% `date`, 5% `people` |
| `description` | TEXT | Template | 1-2 sentence: "Track story points for estimation", "Indicates customer priority for escalation" |
| `created_at` | TIMESTAMP | Derived | For project-scoped: equal to `projects.created_at`. For org-wide: sampled between `organizations.created_at` and `SIMULATION_END_DATE - 60 days` |
| `enum_options` | JSON | Synthetic | For `enum` fields: JSON array of option objects. Options reflect field semantics (e.g., `To Do/In Progress/Review/Done` for `Status`) |

**Custom Field Methodology:**
- 3-5 custom fields per project
- Fields aligned with project/team type (e.g., `MQL Stage` in Sales, `Release Train` in Engineering)

---

### 11. Custom Field Values

**Per-task values for custom fields**

| Column | Data Type | Source Strategy | Methodology & Justification |
|--------|-----------|-----------------|---------------------------|
| `value_id` | TEXT (UUID) | Generated | UUIDv4 with hyphens removed |
| `field_id` | TEXT (FK) | Derived | Foreign key to `custom_fields.field_id` |
| `task_id` | TEXT (FK) | Derived | Foreign key to `tasks.task_id` |
| `value_text` | TEXT | Synthetic | For `text` fields. Short templates or LLM-generated snippets. 40-60% of tasks leave text fields empty |
| `value_number` | REAL | Synthetic | For `number` fields. Distributions tailored: `Story Points` from {1,2,3,5,8,13}; `Effort` from 1-10 |
| `value_enum_option_id` | TEXT | Synthetic | For `enum` fields: references `enum_options.id`. Choice distributions reflect realistic use |
| `value_date` | DATE | Synthetic | For date fields: sampled relative to `task.created_at` and `due_date` |
| `value_people_id` | TEXT (FK) | Synthetic | For people fields: FK to `users.user_id`; typically secondary owner/reviewer |
| `updated_at` | TIMESTAMP | Synthetic | Sampled between `task.created_at` and `task.modified_at` |

**Coverage:**
- Not every task has every custom field set
- 60-80% filled for core fields (Priority/Status)
- 30-40% for optional fields

---

### 12. Tags

**Labels applied across projects**

| Column | Data Type | Source Strategy | Methodology & Justification |
|--------|-----------|-----------------|---------------------------|
| `tag_id` | TEXT (UUID) | Generated | UUIDv4 with hyphens removed |
| `organization_id` | TEXT (FK) | Derived | Foreign key to `organizations.organization_id` |
| `name` | TEXT | Template | Curated list of 15-20: `urgent`, `blocked`, `customer`, `internal`, `tech debt`, `regression`, `Q4`, `OKR`, `churn-risk`, `vip-customer`, etc. |
| `created_at` | TIMESTAMP | Synthetic | Sampled between `organizations.created_at` and `SIMULATION_END_DATE - 30 days` |

---

### 13. Task-Tag Associations

**Many-to-many association between tasks and tags**

| Column | Data Type | Source Strategy | Methodology & Justification |
|--------|-----------|-----------------|---------------------------|
| `task_tag_id` | TEXT (UUID) | Generated | UUIDv4 with hyphens removed |
| `task_id` | TEXT (FK) | Derived | Foreign key to `tasks.task_id` |
| `tag_id` | TEXT (FK) | Derived | Foreign key to `tags.tag_id` |
| `applied_at` | TIMESTAMP | Synthetic | Sampled between `task.created_at` and `task.modified_at` |

**Tag Usage:**
- ~40% of tasks have at least one tag
- 20% of those have 2+ tags
- Specific tags applied more frequently for relevant project types

---

### 14. Attachments

**Files attached to tasks**

| Column | Data Type | Source Strategy | Methodology & Justification |
|--------|-----------|-----------------|---------------------------|
| `attachment_id` | TEXT (UUID) | Generated | UUIDv4 with hyphens removed |
| `task_id` | TEXT (FK) | Derived | Foreign key to `tasks.task_id` |
| `file_name` | TEXT | Template | Synthetic names: `design-spec-v2.pdf`, `q4-campaign-brief.docx`, `error-logs-2025-11-01.txt` |
| `file_type` | TEXT | Synthetic | Derived from extension: `pdf`, `docx`, `xlsx`, `png`, `jpg`, `txt`. Distribution: docs/spreadsheets for ops/sales/marketing; images for design/marketing; txt/logs for engineering |
| `file_size_kb` | INTEGER | Synthetic | Log-normal distribution: small (10-100 KB) for text, medium (100-2,000 KB) for PDFs/docs, larger (500-5,000 KB) for images |
| `url` | TEXT | Generated | Placeholder URLs: `https://files.example.com/{organization_id}/{attachment_id}/{file_name}` |
| `uploaded_by_id` | TEXT (FK) | Derived | Active member of project's team, 70% same as `assignee_id` or `created_by_id` |
| `uploaded_at` | TIMESTAMP | Synthetic | Between `task.created_at` and `task.modified_at` |

**Attachment Distribution:**
- ~60% of tasks have 0 attachments
- 30% have 1-2 attachments
- 10% have 3+ attachments

---

## Temporal Consistency

All time-based fields maintain logical consistency:

### Rules Enforced:

1. **Creation Ordering**: 
   - `created_at` of children (tasks, subtasks, comments, attachments) is never before parent entity's `created_at`
   - Example: Task `created_at >= project.created_at`

2. **Completion Ordering**:
   - `completed_at >= created_at` for tasks/subtasks
   - `completed_at <= SIMULATION_END_DATE`

3. **Due Date Ordering**:
   - `due_date >= created_at` when set
   - Subtask `due_date` typically before or equal to parent task `due_date`

4. **Join Date Ordering**:
   - `joined_at >= users.created_at` and `joined_at >= teams.created_at`

5. **Modification Ordering**:
   - `modified_at >= created_at`
   - `modified_at` updated when comments/attachments added

6. **Comment Timing**:
   - Comments `created_at` between task `created_at` and `min(completed_at, SIMULATION_END_DATE)`

7. **Simulation Window**:
   - All timestamps `<= SIMULATION_END_DATE`
   - All timestamps `>= SIMULATION_START_DATE` (except for historical join dates)

---

## Relational Consistency

Referential integrity and business logic maintained:

### Rules Enforced:

1. **Foreign Key Integrity**:
   - All FKs (`organization_id`, `team_id`, `project_id`, `section_id`, `user_id`, `task_id`, `field_id`, `tag_id`) reference existing rows
   - Cascade deletes handled appropriately

2. **Task-Section-Project Consistency**:
   - Task's `section_id` belongs to same `project_id` as task's `project_id`
   - Sections belong to correct project

3. **User-Team Consistency**:
   - Users' primary team membership `team_id` matches their `department`
   - `assignee_id`, `created_by_id`, `completed_by_id` are users within corresponding project's team
   - Users are typically active (`is_active = TRUE`)

4. **Subtask Consistency**:
   - Subtask's `project_id` matches parent task's `project_id`
   - Subtask `created_at >= parent_task.created_at`

5. **Custom Field Consistency**:
   - Only one value column (`value_text`, `value_number`, etc.) populated per `custom_field_values` row, matching `field_type`
   - Custom field values only assigned to tasks in projects where field is defined

6. **Tag Consistency**:
   - Tags belong to same `organization_id` as tasks they're applied to

7. **Unique Constraints**:
   - `users.email` unique (enforced with collision detection)
   - `(team_id, user_id)` unique in `team_memberships`
   - `(project_id, position)` unique in `sections`

---

## Data Sources

### Scraped/Real-World Data Sources:

1. **Company Names**: Curated list of 50-100 real B2B SaaS companies (Stripe, Salesforce, Atlassian, etc.)

2. **User Names**: Faker library (`en_US` locale) incorporating US Census Bureau name frequency data
   - Top ~100 male/female first names
   - Top ~100 last names
   - Weighted by frequency for realistic distribution

3. **Project Names**: Templates derived from:
   - Common Asana project naming patterns
   - GitHub project board conventions
   - ProductHunt launch naming styles

4. **Task Names**: 
   - **LLM**: GPT-4 with prompts including project context
   - **Templates**: Patterns extracted from public issue trackers (GitHub, Jira) and Asana community templates

5. **Section Names**: Asana's default templates for each project type

### Distribution Research:

1. **Task Completion Rates**: 
   - **Source**: Asana's "Anatomy of Work" reports
   - Sprint projects: 70-85%
   - Kanban: 60-75%
   - Timeline: 55-70%
   - List: 50-65%

2. **Due Date Patterns**: 
   - **Source**: Research on sprint durations (typically 1-4 weeks) and planning horizons
   - 25% within 1 week, 40% within 1 month, 20% 1-3 months out

3. **Team Size Distributions**: 
   - **Source**: Industry data on B2B SaaS team composition
   - Engineering: 35%, Sales: 25%, Marketing: 15%, Operations: 15%, Product: 10%

4. **Workday Patterns**:
   - **Source**: Productivity research on work hours
   - 80% of tasks created between 9:00-18:00
   - Weekday distribution: Mon-Wed higher (70%), Thu-Fri lower (27%), weekend minimal (3%)

### LLM Content Generation:

**Prompt Templates** (see `prompts/` directory):

1. **Task Names** (`prompts/task_name.md`):
   - Includes project type, workflow type, section name
   - Few-shot examples: "API - Implement - User authentication endpoint"
   - Temperature: 0.8 for variety

2. **Task Descriptions** (`prompts/task_description.md`):
   - Includes task name, workflow type, detail level (brief/detailed)
   - Instructions for professional tone and markdown formatting
   - Temperature: 0.9 for creativity

3. **Comments** (`prompts/comment.md`):
   - Includes task name
   - Instructions for concise, professional tone
   - Temperature: 0.7 for consistency

**Variety Ensured Through**:
- Temperature settings (0.7-0.9)
- Parameterized prompts with project context
- Few-shot examples in prompts
- Template fallbacks when LLM disabled

---

## Conclusion

This methodology produces realistic, high-quality seed data for Asana RL environments by:
- Using real-world data sources where possible
- Following evidence-based distributions
- Maintaining strict temporal and relational consistency
- Providing both LLM-generated and template-based content
- Ensuring realistic edge cases (overdue tasks, unassigned items, empty projects)

The generated database serves as a faithful simulation of an enterprise Asana workspace, enabling meaningful model evaluation and fine-tuning for computer-use AI agents.

