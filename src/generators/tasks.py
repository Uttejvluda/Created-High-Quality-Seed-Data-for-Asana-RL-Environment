from __future__ import annotations

import random
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy import text
from sqlalchemy.engine import Connection

from utils.config import Config
from utils.dates import random_workday_datetime, random_due_date, lognormal_days
from utils.llm import LLMClient
from generators.organizations import Organization
from generators.teams import Team
from generators.users import User
from generators.projects import Project, Section


@dataclass
class GenerationStats:
    tasks: int
    subtasks: int
    comments: int
    attachments: int


@dataclass
class CustomField:
    field_id: str
    project_id: str
    field_type: str
    name: str


def _completion_rate_for_project_type(project_type: str) -> tuple[float, float]:
    if project_type == "sprint":
        return 0.70, 0.85
    if project_type == "kanban":
        return 0.60, 0.75
    if project_type == "timeline":
        return 0.55, 0.70
    if project_type == "calendar":
        return 0.65, 0.80
    return 0.50, 0.65  # list / default


def _priority() -> str:
    roll = random.random()
    if roll < 0.15:
        return "low"
    if roll < 0.70:
        return "medium"
    if roll < 0.95:
        return "high"
    return "urgent"


def _task_name_template(project: Project, section_name: str) -> str:
    """Generate realistic task names using templates when LLM is disabled."""
    workflow = project.workflow_type.lower()
    project_type = project.project_type.lower()
    
    # Engineering tasks
    if workflow == "engineering":
        components = ["API", "Frontend", "Backend", "Database", "Auth", "Payment", "Notification", "Analytics", "Search", "Cache"]
        actions = ["Implement", "Refactor", "Fix", "Optimize", "Migrate", "Add", "Update", "Remove", "Test", "Deploy"]
        details = ["user authentication", "rate limiting", "error handling", "logging", "monitoring", "performance", "security", "scalability", "integration", "documentation"]
        if section_name.lower() in ["backlog", "to do"]:
            return f"{random.choice(components)} - {random.choice(actions)} - {random.choice(details)}"
        elif section_name.lower() == "in progress":
            return f"{random.choice(components)} - {random.choice(['Implementing', 'Refactoring', 'Fixing'])} - {random.choice(details)}"
        elif section_name.lower() in ["in review", "done"]:
            return f"{random.choice(components)} - {random.choice(['Completed', 'Reviewed', 'Tested'])} - {random.choice(details)}"
        return f"{random.choice(components)} - {random.choice(actions)} - {random.choice(details)}"
    
    # Marketing tasks
    elif workflow == "marketing":
        campaigns = ["Q4 Launch", "Product Launch", "Brand Campaign", "Email Campaign", "Social Media", "Content Marketing", "SEO", "PPC", "Webinar", "Event"]
        deliverables = ["landing page copy", "email template", "social posts", "blog post", "press release", "ad creative", "case study", "whitepaper", "video script", "presentation"]
        return f"{random.choice(campaigns)} - Create {random.choice(deliverables)}"
    
    # Product tasks
    elif workflow == "product":
        activities = ["User Research", "Feature Design", "Prototype", "User Testing", "Analytics Review", "Roadmap Planning", "Stakeholder Review", "Documentation", "A/B Test", "Metrics Analysis"]
        details = ["with 10 customers", "for mobile app", "dashboard improvements", "user flows", "feature prioritization", "competitive analysis", "user personas", "journey mapping"]
        return f"{random.choice(activities)} - {random.choice(details)}"
    
    # Sales tasks
    elif workflow == "sales":
        activities = ["Prospect", "Qualify", "Demo", "Proposal", "Follow-up", "Contract", "Onboarding", "Renewal", "Upsell", "Account Review"]
        targets = ["Enterprise leads", "SMB accounts", "new prospects", "existing customers", "trial users", "churned accounts"]
        return f"{random.choice(activities)} - {random.choice(targets)}"
    
    # Operations tasks
    elif workflow == "operations":
        areas = ["Finance", "HR", "Legal", "IT", "Facilities", "Vendor", "Compliance", "Security", "Process", "Reporting"]
        actions = ["Review", "Update", "Process", "Audit", "Renew", "Negotiate", "Implement", "Document", "Train", "Optimize"]
        return f"{random.choice(areas)} - {random.choice(actions)} - {random.choice(['Q4', 'monthly', 'quarterly', 'annual'])} tasks"
    
    # Default fallback
    return f"{workflow.title()} - {section_name} - Task {random.randint(1000, 9999)}"


def _task_name_llm(llm: LLMClient, project: Project, section_name: str) -> str:
    prompt = (
        "Generate a realistic Asana task title for an enterprise B2B SaaS company.\n"
        f"Project type: {project.project_type}\n"
        f"Workflow type: {project.workflow_type}\n"
        f"Section: {section_name}\n"
        "Use patterns like:\n"
        "- API - Implement - User authentication endpoint\n"
        "- Q4 Launch - Create landing page copy\n"
        "- User Research - Conduct interviews with 10 customers\n"
        "Respond with just the task title."
    )
    return llm.generate(prompt, max_tokens=32, temperature=0.8)


def _task_description_llm(llm: LLMClient, task_name: str, workflow_type: str, detail: str) -> str:
    prompt = (
        "Generate a realistic Asana task description.\n"
        f"Task: {task_name}\n"
        f"Context: This is a {workflow_type} task in a B2B SaaS company.\n"
        f"Detail level: {detail}.\n"
        "Use a professional tone and markdown formatting. Do not restate the task name as a heading."
    )
    return llm.generate(prompt, max_tokens=256, temperature=0.9)


def _comment_text_template(task_name: str) -> str:
    """Generate realistic comment text using templates when LLM is disabled."""
    templates = [
        "Quick update: making good progress on this. Should have a draft ready by EOD.",
        "Blocked on API access - waiting for credentials from the platform team.",
        "LGTM! Ready to merge once CI passes.",
        "Just pushed the changes. Can someone review when you have a moment?",
        "Found an edge case we should handle. Adding it to the scope.",
        "This is done! Tested locally and ready for QA.",
        "Following up with the stakeholder to clarify requirements.",
        "Shipped! 🚀 The feature is now live in staging.",
        "Need input on the approach here. Should we use option A or B?",
        "Update: completed the first phase. Moving to integration testing next.",
        "Ran into a dependency issue. Investigating workarounds.",
        "Status: 80% complete. Remaining work is mostly polish.",
        "Great work team! This looks solid.",
        "Can we prioritize this? It's blocking another feature.",
        "Documentation updated. Ready for review.",
    ]
    return random.choice(templates)


def _comment_text_llm(llm: LLMClient, task_name: str) -> str:
    prompt = (
        "Write a short realistic Asana comment (1-3 sentences) about this task:\n"
        f"\"{task_name}\"\n"
        "Tone: concise, professional. Mention progress, blockers, or decisions."
    )
    return llm.generate(prompt, max_tokens=80, temperature=0.7)


def generate_tasks_and_related(
    conn: Connection,
    org: Organization,
    teams: list[Team],
    users: list[User],
    projects: list[Project],
    sections: list[Section],
    config: Config,
) -> GenerationStats:
    llm = LLMClient.from_config(config)

    # Index helpers
    team_users: dict[str, list[str]] = {}
    for u in users:
        team_users.setdefault(u.team_id, []).append(u.user_id)

    project_sections: dict[str, list[Section]] = {}
    for s in sections:
        project_sections.setdefault(s.project_id, []).append(s)

    # Prepare custom fields per project
    project_fields: dict[str, list[CustomField]] = {}

    tasks_created = 0
    subtasks_created = 0
    comments_created = 0
    attachments_created = 0

    # Tags (org-level)
    tag_ids = _ensure_tags(conn, org)

    for project in projects:
        secs = project_sections.get(project.project_id, [])
        if not secs:
            continue
        members = team_users.get(project.team_id, [])
        if not members:
            continue

        # Ensure custom fields exist for this project
        fields = project_fields.get(project.project_id)
        if fields is None:
            fields = _create_project_custom_fields(conn, org, project)
            project_fields[project.project_id] = fields

        min_tasks = 5
        max_tasks = 15

        for section in secs:
            n_tasks = random.randint(min_tasks, max_tasks)
            for _ in range(n_tasks):
                task_id = uuid.uuid4().hex
                created_at = random_workday_datetime(project.created_at.date(), config.sim_end_date)

                # Assignee / creator
                assignee_id = random.choice(members) if random.random() < 0.85 else None
                created_by_id = random.choice(members)

                # Name / description
                if llm.enabled:
                    name = _task_name_llm(llm, project, section.name)
                else:
                    name = _task_name_template(project, section.name)

                desc_roll = random.random()
                if desc_roll < 0.2:
                    description = None
                else:
                    detail = "brief" if desc_roll < 0.7 else "detailed"
                    if llm.enabled:
                        description = _task_description_llm(llm, name, project.workflow_type, detail)
                    else:
                        if detail == "brief":
                            description = f"{name} for the {project.workflow_type} workflow."
                        else:
                            description = (
                                f"{name} for the {project.workflow_type} workflow.\n\n"
                                "- Define scope with stakeholders\n"
                                "- Implement changes\n"
                                "- Validate and roll out"
                            )

                due_date = random_due_date(created_at, config.sim_end_date)
                # Completion
                low, high = _completion_rate_for_project_type(project.project_type)
                age_days = (config.sim_end_date - created_at.date()).days
                age_factor = min(1.5, 1.0 + age_days / 180.0)
                completion_prob = min(0.98, ((low + high) / 2.0) * age_factor)
                is_completed = random.random() < completion_prob
                completed_at = None
                completed_by_id = None
                modified_at = created_at
                if is_completed:
                    days = lognormal_days(mean_days=7.0, sigma=0.8)
                    completed_at_dt = created_at + timedelta(days=days)
                    if completed_at_dt.date() > config.sim_end_date:
                        completed_at_dt = datetime.combine(config.sim_end_date, datetime.min.time())
                    completed_at = completed_at_dt.isoformat()
                    completed_by_id = assignee_id or random.choice(members)
                    modified_at = completed_at_dt

                priority = _priority()

                conn.execute(
                    text(
                        """
                        INSERT INTO tasks (
                            task_id, project_id, section_id, name, description,
                            assignee_id, created_by_id, created_at, modified_at,
                            due_date, start_date, completed, completed_at,
                            completed_by_id, priority,
                            num_subtasks, num_comments, num_attachments
                        ) VALUES (
                            :task_id, :project_id, :section_id, :name, :description,
                            :assignee_id, :created_by_id, :created_at, :modified_at,
                            :due_date, :start_date, :completed, :completed_at,
                            :completed_by_id, :priority,
                            0, 0, 0
                        )
                        """
                    ),
                    {
                        "task_id": task_id,
                        "project_id": project.project_id,
                        "section_id": section.section_id,
                        "name": name,
                        "description": description,
                        "assignee_id": assignee_id,
                        "created_by_id": created_by_id,
                        "created_at": created_at.isoformat(),
                        "modified_at": modified_at.isoformat(),
                        "due_date": due_date.isoformat() if due_date else None,
                        "start_date": None,
                        "completed": 1 if is_completed else 0,
                        "completed_at": completed_at,
                        "completed_by_id": completed_by_id,
                        "priority": priority,
                    },
                )

                # Subtasks
                n_subtasks = 0
                if random.random() < 0.25:
                    n_subtasks = random.randint(1, 5)
                    subtasks_created += _generate_subtasks(
                        conn,
                        task_id,
                        project,
                        members,
                        created_at,
                        due_date,
                        config,
                    )

                # Comments
                n_comments = random.choices([0, 1, 2, 3, 4], weights=[0.3, 0.3, 0.2, 0.15, 0.05])[0]
                comments_created += _generate_comments(
                    conn,
                    llm,
                    task_id,
                    name,
                    members,
                    created_at,
                    completed_at,
                    n_comments,
                )

                # Attachments
                n_attachments = random.choices([0, 1, 2, 3], weights=[0.6, 0.25, 0.1, 0.05])[0]
                attachments_created += _generate_attachments(
                    conn,
                    task_id,
                    org,
                    members,
                    created_at,
                    n_attachments,
                )

                # Custom field values
                _assign_custom_field_values(
                    conn,
                    fields,
                    task_id,
                    project,
                    created_at,
                    modified_at,
                )

                # Tags
                _apply_tags(conn, task_id, tag_ids, created_at)

                # Update counts
                conn.execute(
                    text(
                        """
                        UPDATE tasks
                        SET num_subtasks = :ns, num_comments = :nc, num_attachments = :na
                        WHERE task_id = :task_id
                        """
                    ),
                    {
                        "ns": n_subtasks,
                        "nc": n_comments,
                        "na": n_attachments,
                        "task_id": task_id,
                    },
                )

                tasks_created += 1

    return GenerationStats(
        tasks=tasks_created,
        subtasks=subtasks_created,
        comments=comments_created,
        attachments=attachments_created,
    )


def _create_project_custom_fields(
    conn: Connection,
    org: Organization,
    project: Project,
) -> list[CustomField]:
    """Create a small, realistic set of custom fields for the project."""
    fields: list[CustomField] = []
    created_at = project.created_at.isoformat()

    # Priority (enum)
    priority_field_id = uuid.uuid4().hex
    conn.execute(
        text(
            """
            INSERT INTO custom_fields (
                field_id, organization_id, project_id, name, field_type,
                description, created_at, enum_options
            ) VALUES (
                :id, :org_id, :project_id, :name, 'enum',
                :description, :created_at,
                :enum_options
            )
            """
        ),
        {
            "id": priority_field_id,
            "org_id": org.organization_id,
            "project_id": project.project_id,
            "name": "Priority",
            "description": "Task priority for this project.",
            "created_at": created_at,
            "enum_options": '[{"id":"low","name":"Low"},{"id":"medium","name":"Medium"},{"id":"high","name":"High"},{"id":"urgent","name":"Urgent"}]',
        },
    )
    fields.append(
        CustomField(
            field_id=priority_field_id,
            project_id=project.project_id,
            field_type="enum",
            name="Priority",
        )
    )

    # Effort (number)
    effort_field_id = uuid.uuid4().hex
    conn.execute(
        text(
            """
            INSERT INTO custom_fields (
                field_id, organization_id, project_id, name, field_type,
                description, created_at, enum_options
            ) VALUES (
                :id, :org_id, :project_id, :name, 'number',
                :description, :created_at, NULL
            )
            """
        ),
        {
            "id": effort_field_id,
            "org_id": org.organization_id,
            "project_id": project.project_id,
            "name": "Effort",
            "description": "Rough effort estimate (1-10).",
            "created_at": created_at,
        },
    )
    fields.append(
        CustomField(
            field_id=effort_field_id,
            project_id=project.project_id,
            field_type="number",
            name="Effort",
        )
    )

    # Status (enum)
    status_field_id = uuid.uuid4().hex
    conn.execute(
        text(
            """
            INSERT INTO custom_fields (
                field_id, organization_id, project_id, name, field_type,
                description, created_at, enum_options
            ) VALUES (
                :id, :org_id, :project_id, :name, 'enum',
                :description, :created_at,
                :enum_options
            )
            """
        ),
        {
            "id": status_field_id,
            "org_id": org.organization_id,
            "project_id": project.project_id,
            "name": "Status",
            "description": "Custom status for reporting.",
            "created_at": created_at,
            "enum_options": '[{"id":"todo","name":"To Do"},{"id":"in_progress","name":"In Progress"},{"id":"blocked","name":"Blocked"},{"id":"done","name":"Done"}]',
        },
    )
    fields.append(
        CustomField(
            field_id=status_field_id,
            project_id=project.project_id,
            field_type="enum",
            name="Status",
        )
    )

    return fields


def _assign_custom_field_values(
    conn: Connection,
    fields: list[CustomField],
    task_id: str,
    project: Project,
    created_at: datetime,
    modified_at: datetime,
) -> None:
    """Assign values to some custom fields for a given task."""
    for field in fields:
        # Sparsity: not every field is set on every task
        if random.random() > 0.8 and field.name != "Priority":
            continue

        value_id = uuid.uuid4().hex
        updated_at = modified_at.isoformat()

        value_text = None
        value_number = None
        value_enum_option_id = None
        value_date = None
        value_people_id = None

        if field.field_type == "number" and field.name == "Effort":
            value_number = random.randint(1, 10)
        elif field.field_type == "enum" and field.name == "Priority":
            value_enum_option_id = random.choices(
                ["low", "medium", "high", "urgent"], weights=[0.15, 0.55, 0.25, 0.05]
            )[0]
        elif field.field_type == "enum" and field.name == "Status":
            value_enum_option_id = random.choices(
                ["todo", "in_progress", "blocked", "done"],
                weights=[0.3, 0.4, 0.1, 0.2],
            )[0]
        else:
            continue

        conn.execute(
            text(
                """
                INSERT INTO custom_field_values (
                    value_id, field_id, task_id,
                    value_text, value_number, value_enum_option_id,
                    value_date, value_people_id, updated_at
                ) VALUES (
                    :id, :field_id, :task_id,
                    :vtext, :vnumber, :venum,
                    :vdate, :vpeople, :updated_at
                )
                """
            ),
            {
                "id": value_id,
                "field_id": field.field_id,
                "task_id": task_id,
                "vtext": value_text,
                "vnumber": value_number,
                "venum": value_enum_option_id,
                "vdate": value_date,
                "vpeople": value_people_id,
                "updated_at": updated_at,
            },
        )


def _generate_subtasks(
    conn: Connection,
    parent_task_id: str,
    project: Project,
    members: list[str],
    parent_created_at: datetime,
    parent_due_date,
    config: Config,
) -> int:
    count = 0
    n = random.randint(1, 5)
    for i in range(n):
        subtask_id = uuid.uuid4().hex
        created_at = parent_created_at + timedelta(days=random.randint(0, 7))
        if created_at.date() > config.sim_end_date:
            created_at = datetime.combine(config.sim_end_date, datetime.min.time())

        assignee_id = random.choice(members) if random.random() < 0.7 else None
        name = f"Subtask {i + 1} for {project.workflow_type}"
        description = None
        if random.random() < 0.5:
            description = f"Follow-up work item related to parent task, step {i + 1}."

        due_date = None
        if parent_due_date and random.random() < 0.8:
            days_offset = random.randint(-7, 0)
            due_date = (parent_due_date + timedelta(days=days_offset)).isoformat()

        is_completed = random.random() < 0.7
        completed_at = None
        if is_completed:
            days = lognormal_days(mean_days=5.0, sigma=0.7)
            completed_at_dt = created_at + timedelta(days=days)
            if completed_at_dt.date() > config.sim_end_date:
                completed_at_dt = datetime.combine(config.sim_end_date, datetime.min.time())
            completed_at = completed_at_dt.isoformat()

        conn.execute(
            text(
                """
                INSERT INTO subtasks (
                    subtask_id, parent_task_id, project_id, name, description,
                    assignee_id, created_at, due_date, completed, completed_at
                ) VALUES (
                    :id, :parent_id, :project_id, :name, :description,
                    :assignee_id, :created_at, :due_date, :completed, :completed_at
                )
                """
            ),
            {
                "id": subtask_id,
                "parent_id": parent_task_id,
                "project_id": project.project_id,
                "name": name,
                "description": description,
                "assignee_id": assignee_id,
                "created_at": created_at.isoformat(),
                "due_date": due_date,
                "completed": 1 if is_completed else 0,
                "completed_at": completed_at,
            },
        )
        count += 1
    return count


def _generate_comments(
    conn: Connection,
    llm: LLMClient,
    task_id: str,
    task_name: str,
    members: list[str],
    created_at: datetime,
    completed_at: str | None,
    n_comments: int,
) -> int:
    if n_comments == 0:
        return 0
    count = 0
    end_dt = datetime.fromisoformat(completed_at) if completed_at else created_at + timedelta(days=21)
    for _ in range(n_comments):
        comment_id = uuid.uuid4().hex
        user_id = random.choice(members)
        ts = random_workday_datetime(created_at.date(), end_dt.date())
        ctype_roll = random.random()
        if ctype_roll < 0.85:
            ctype = "comment"
        elif ctype_roll < 0.95:
            ctype = "system"
        else:
            ctype = "attachment"
        if ctype == "comment":
            if llm.enabled:
                text_body = _comment_text_llm(llm, task_name)
            else:
                text_body = _comment_text_template(task_name)
        elif ctype == "system":
            text_body = "Status updated automatically based on workflow rules."
        else:
            text_body = "Uploaded attachment."

        conn.execute(
            text(
                """
                INSERT INTO comments (
                    comment_id, task_id, user_id, text, created_at, comment_type
                ) VALUES (
                    :id, :task_id, :user_id, :text, :created_at, :ctype
                )
                """
            ),
            {
                "id": comment_id,
                "task_id": task_id,
                "user_id": user_id,
                "text": text_body,
                "created_at": ts.isoformat(),
                "ctype": ctype,
            },
        )
        count += 1
    return count


def _generate_attachments(
    conn: Connection,
    task_id: str,
    org: Organization,
    members: list[str],
    created_at: datetime,
    n_attachments: int,
) -> int:
    if n_attachments == 0:
        return 0
    count = 0
    for i in range(n_attachments):
        attachment_id = uuid.uuid4().hex
        uploaded_by_id = random.choice(members)
        ts = created_at + timedelta(days=random.randint(0, 10))
        if ts.date() > created_at.date():
            ts = ts
        file_type = random.choice(["pdf", "docx", "xlsx", "png", "jpg", "txt"])
        file_name = f"attachment-{i + 1}.{file_type}"
        if file_type in {"pdf", "docx", "xlsx"}:
            size = random.randint(100, 3000)
        elif file_type in {"png", "jpg"}:
            size = random.randint(500, 5000)
        else:
            size = random.randint(10, 200)
        url = f"https://files.example.com/{org.organization_id}/{attachment_id}/{file_name}"

        conn.execute(
            text(
                """
                INSERT INTO attachments (
                    attachment_id, task_id, file_name, file_type,
                    file_size_kb, url, uploaded_by_id, uploaded_at
                ) VALUES (
                    :id, :task_id, :file_name, :file_type,
                    :size, :url, :uploaded_by_id, :uploaded_at
                )
                """
            ),
            {
                "id": attachment_id,
                "task_id": task_id,
                "file_name": file_name,
                "file_type": file_type,
                "size": size,
                "url": url,
                "uploaded_by_id": uploaded_by_id,
                "uploaded_at": ts.isoformat(),
            },
        )
        count += 1
    return count


def _ensure_tags(conn: Connection, org: Organization) -> list[str]:
    # Simple set of common tags
    tag_names = [
        "urgent",
        "blocked",
        "customer",
        "internal",
        "tech debt",
        "regression",
        "OKR",
        "Q4",
        "vip-customer",
        "churn-risk",
        "ops",
        "incident",
        "follow-up",
    ]
    tag_ids: list[str] = []
    for name in tag_names:
        tag_id = uuid.uuid4().hex
        conn.execute(
            text(
                """
                INSERT INTO tags (tag_id, organization_id, name, created_at)
                VALUES (:id, :org_id, :name, :created_at)
                """
            ),
            {
                "id": tag_id,
                "org_id": org.organization_id,
                "name": name,
                "created_at": datetime.utcnow().isoformat(),
            },
        )
        tag_ids.append(tag_id)
    return tag_ids


def _apply_tags(conn: Connection, task_id: str, tag_ids: list[str], created_at: datetime) -> None:
    # ~40% of tasks get at least one tag
    if random.random() > 0.4:
        return
    n = random.choices([1, 2, 3], weights=[0.7, 0.2, 0.1])[0]
    chosen = random.sample(tag_ids, k=min(n, len(tag_ids)))
    for tag_id in chosen:
        task_tag_id = uuid.uuid4().hex
        conn.execute(
            text(
                """
                INSERT OR IGNORE INTO task_tags (
                    task_tag_id, task_id, tag_id, applied_at
                ) VALUES (
                    :id, :task_id, :tag_id, :applied_at
                )
                """
            ),
            {
                "id": task_tag_id,
                "task_id": task_id,
                "tag_id": tag_id,
                "applied_at": created_at.isoformat(),
            },
        )


