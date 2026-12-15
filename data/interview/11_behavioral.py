TOPIC = "Project & behavioral"

ITEMS = [
    {
        "level": "easy",
        "q": "Walk me through your current project architecture.",
        "a": """
Interviewers ask this in almost every ADE interview. Prepare a 2-minute answer with a simple flow:

1. **Sources**: "We ingest from 6 sources: SQL Server (on-prem), Salesforce API, and CSV files from vendors."
2. **Ingestion**: "ADF with a self-hosted IR copies data incrementally into ADLS Gen2 raw zone, metadata-driven from a control table."
3. **Processing**: "Databricks with Unity Catalog: Auto Loader into bronze, PySpark/SQL transformations into silver with MERGE and SCD2, gold star schema."
4. **Serving**: "Power BI on a Databricks SQL warehouse."
5. **Ops**: "Jobs orchestrated by ADF/Databricks Workflows, CI/CD with Azure DevOps and Asset Bundles, alerts to Teams, Key Vault for secrets."
6. **Numbers**: data volume per day, number of tables, SLAs, team size.
7. **Your role**: what *you* built and improved.

Be ready for deep dives on any box you mention.
""",
    },
    {
        "level": "easy",
        "q": "What data volumes and cluster sizes do you work with?",
        "a": """
Give concrete, believable numbers and link them to decisions:

"Daily incremental load is about 30–50 GB across 120 tables; the largest fact table is ~2 TB / 4 billion rows. Daily jobs run on job clusters with 4–8 workers (e.g. Standard_E8ds_v5, autoscaling), the largest job runs about 40 minutes. We use Photon for the gold aggregations and serverless SQL warehouses for Power BI."

Follow-ups to expect: why that node type (memory-optimised for joins/shuffles), how you sized it (Spark UI, spill), and cost per run.
""",
    },
    {
        "level": "medium",
        "q": "How do you handle a disagreement with a stakeholder about requirements or deadlines?",
        "a": """
Show listening, data and trade-offs:

- Clarify the underlying need ("what decision does this report support?").
- Present options with impact: "We can deliver the daily version by Friday, or the near real-time version in three weeks with higher run cost."
- Agree on priorities in writing, flag risks early, and deliver incrementally (MVP first).
- Example in STAR form with a positive outcome and what you learned.
""",
    },
    {
        "level": "medium",
        "q": "How do you ensure the quality of your code and pipelines?",
        "a": """
- Code in **Git** with pull requests and reviews; branching strategy.
- **Unit tests** for transformation functions (pytest + local Spark), integration tests in a test environment.
- **Linting/formatting** (ruff/black, sqlfluff).
- Parameterised, modular code (functions/wheels rather than huge notebooks).
- **Data-quality checks** in pipelines and reconciliation reports.
- CI/CD with automated deployment, no manual changes in prod.
- Documentation: README per pipeline, runbooks, data dictionary/Unity Catalog comments.
""",
    },
    {
        "level": "easy",
        "q": "Why do you want to move to this role / what are you learning now?",
        "a": """
Connect your experience to the job description and show continuous learning, e.g.:

"I've spent three years building batch pipelines with ADF and Databricks. I want to work on larger-scale and streaming workloads, which your platform has. Recently I've been learning Lakeflow Declarative Pipelines, liquid clustering and Unity Catalog governance, and I'm preparing for the DP-700 Fabric Data Engineer certification."

Keep it positive, specific and short.
""",
    },
    {
        "level": "medium",
        "q": "Describe a time you made a mistake in production.",
        "a": """
Interviewers test honesty and ownership. Structure:

- **What happened**: "A deployment changed a join from left to inner and the gold sales table lost 3% of rows for two days."
- **How you found it**: "A finance user noticed; I traced it with row-count comparisons by layer."
- **How you fixed it**: "Restored the table with Delta time travel, fixed the join, re-ran the two days, informed stakeholders."
- **What you changed**: "Added row-count variance checks that fail the job above 1%, and unit tests for the join logic."

Never blame others; focus on learning and prevention.
""",
    },
    {
        "level": "easy",
        "q": "What questions should you ask the interviewer at the end?",
        "a": """
Good ones:
- "What does the data platform look like today, and what are the biggest challenges in the next 6 months?"
- "Is the team on Databricks with Unity Catalog, Fabric, Synapse, or a mix?"
- "How are pipelines deployed and monitored, and what does on-call look like?"
- "How do you measure success for this role in the first 90 days?"
- "How is the team structured (data engineers, analysts, platform team)?"

Avoid asking only about salary/leave in technical rounds.
""",
    },
    {
        "level": "medium",
        "q": "How do you estimate effort for a new pipeline?",
        "a": """
Break it down and include the non-coding work:

1. Source analysis and access (often the longest wait: firewalls, credentials, sample data).
2. Ingestion build (incremental logic, schema).
3. Transformations and data model.
4. Data-quality checks and reconciliation.
5. Testing (unit, integration, UAT with business users).
6. Deployment, scheduling, monitoring, documentation.

Give a range with assumptions and risks ("3–4 weeks, assuming API access by week 1"), and re-estimate after the first spike.
""",
    },
]
