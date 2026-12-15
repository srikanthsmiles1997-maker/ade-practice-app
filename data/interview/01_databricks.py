TOPIC = "Databricks"

ITEMS = [
    {
        "level": "easy",
        "q": "What is Azure Databricks and where does it fit in an Azure data platform?",
        "a": """
Azure Databricks is a managed Apache Spark platform (the "lakehouse" platform) offered as a first-party Azure service.

- **Compute**: Spark clusters, SQL warehouses and serverless compute that Databricks manages for you.
- **Storage**: your data stays in **ADLS Gen2**, usually as **Delta Lake** tables.
- **Governance**: **Unity Catalog** for permissions, lineage and auditing.
- **Workloads**: ETL/ELT (notebooks, Jobs, Lakeflow Declarative Pipelines), SQL analytics, streaming, ML.

A typical Azure pattern: **ADF or Databricks Jobs** orchestrate ingestion → raw files land in **ADLS** → Databricks transforms through **bronze/silver/gold** Delta tables → gold is served to **Power BI**, Synapse/Fabric or APIs.
""",
    },
    {
        "level": "easy",
        "q": "Explain the Medallion (bronze / silver / gold) architecture.",
        "a": """
A layered way to organise a lakehouse:

| Layer | What it holds | Typical operations |
|---|---|---|
| **Bronze** | Raw data as received (append-only), plus metadata like ingest time and source file | Auto Loader / COPY INTO, no business logic |
| **Silver** | Cleaned, de-duplicated, conformed data | Type casting, dedupe, joins, MERGE/upserts, data-quality checks |
| **Gold** | Business-level aggregates and dimensional models | Aggregations, star schemas, KPIs for BI |

**Why interviewers like it:** you can always **replay** from bronze if logic changes, quality improves step by step, and each layer has clear ownership. Mention that the layers are a *pattern*, not a rule: some teams add a "landing" zone or merge silver and gold for small domains.
""",
    },
    {
        "level": "easy",
        "q": "All-purpose cluster vs job cluster vs SQL warehouse vs serverless: when do you use each?",
        "a": """
- **All-purpose (interactive) cluster**: for development in notebooks; shared by people; costs more per DBU. Don't run production jobs on it.
- **Job cluster**: created for one job run and terminated afterwards. Cheaper DBU rate and isolated. The default for scheduled production pipelines.
- **SQL warehouse**: compute for SQL queries and BI tools (Power BI, dashboards). Comes as classic, pro or **serverless**.
- **Serverless compute** (notebooks, jobs, pipelines): Databricks manages the VMs; starts in seconds, no cluster tuning, billed per use. Good when you want fast start and no infra management, as long as your workload fits its limitations (e.g. limited Spark configs, no custom init scripts).

Interview tip: say *"dev on all-purpose, prod on job clusters or serverless jobs, BI on SQL warehouses"*.
""",
    },
    {
        "level": "medium",
        "q": "What is Auto Loader and why use it instead of reading the folder with spark.read?",
        "a": """
**Auto Loader** (`cloudFiles` source) incrementally ingests **new files** as they arrive in cloud storage.

```python
(spark.readStream.format("cloudFiles")
   .option("cloudFiles.format", "json")
   .option("cloudFiles.schemaLocation", "/chk/orders_schema")
   .load("abfss://raw@acct.dfs.core.windows.net/orders/")
 .writeStream
   .option("checkpointLocation", "/chk/orders")
   .trigger(availableNow=True)
   .toTable("bronze.orders"))
```

Benefits over a plain batch read:
- **Exactly-once** file tracking in the checkpoint, so no reprocessing or missed files.
- Scales to millions of files: **directory listing** mode or **file notification** mode (Event Grid + queue).
- **Schema inference and evolution** (`schemaLocation`, `cloudFiles.schemaEvolutionMode`), with unexpected fields captured in `_rescued_data`.
- `trigger(availableNow=True)` lets you run it as a cheap scheduled batch job.
""",
    },
    {
        "level": "medium",
        "q": "What are Lakeflow Declarative Pipelines (formerly Delta Live Tables / DLT)?",
        "a": """
A **declarative** framework for building pipelines: you define *what* tables should contain and Databricks handles orchestration, dependencies, retries, scaling and data-quality tracking. In 2025 Databricks renamed DLT to **Lakeflow Declarative Pipelines** (the open-source version in Apache Spark is "Spark Declarative Pipelines"). Older code using `import dlt` still works.

Key ideas:
- **Streaming tables** (incremental, append-style sources) and **materialized views** (results that get refreshed).
- **Expectations** for data quality: `@dlt.expect`, `expect_or_drop`, `expect_or_fail`.
- **AUTO CDC / APPLY CHANGES** to handle CDC feeds and build **SCD Type 1 or 2** automatically.
- Built-in lineage graph and event log.

When to choose it: standard ingestion and transformation pipelines where you want less boilerplate. When not: very custom logic, unusual orchestration, or when the team needs full control over Spark configs.
""",
    },
    {
        "level": "medium",
        "q": "How do Databricks Jobs (Lakeflow Jobs) work and how would you design a multi-task job?",
        "a": """
A **job** is a DAG of **tasks**. Each task can be a notebook, Python script/wheel, SQL, a pipeline, dbt, or another job, and each task can run on its own (or a shared) **job cluster** or serverless.

Design points to mention:
- **Dependencies** between tasks (`depends_on`), with `run_if` conditions (e.g. run cleanup *all done*).
- **Task values** to pass small values between tasks (`dbutils.jobs.taskValues.set/get`).
- **Parameters** at job level, plus dynamic values like `{{job.start_time.iso_date}}`.
- **For-each** task to loop over a list (e.g. tables to ingest).
- **Retries**, **timeouts**, **email/Slack/webhook alerts**, max concurrent runs.
- **Triggers**: schedule (cron), file arrival, table update, continuous.
- Deploy it as code with **Databricks Asset Bundles** (YAML in Git + CI/CD).
""",
    },
    {
        "level": "medium",
        "q": "What are Databricks Asset Bundles (DABs) and how do you do CI/CD with Databricks?",
        "a": """
**Asset Bundles** describe jobs, pipelines, clusters and other resources as **YAML + source code** in a Git repo. The Databricks CLI deploys them to different **targets** (dev / test / prod).

A typical CI/CD flow (Azure DevOps or GitHub Actions):
1. Developer works in a feature branch (Databricks Git folders / Repos).
2. Pull request → CI runs unit tests (pytest with local Spark) and `databricks bundle validate`.
3. Merge to main → CD runs `databricks bundle deploy -t test`, runs integration tests (`bundle run`).
4. Approval gate → `databricks bundle deploy -t prod` using a **service principal**.

Mention: environment-specific values via bundle **variables**, secrets in **Key Vault-backed secret scopes**, and never deploying from someone's personal workspace folder.
""",
    },
    {
        "level": "easy",
        "q": "What is dbutils and what are its most used utilities?",
        "a": """
`dbutils` is the Databricks utilities object available in notebooks:

- `dbutils.fs` – file operations: `ls`, `cp`, `mv`, `rm`, `head` (on DBFS, volumes, abfss paths).
- `dbutils.secrets.get(scope, key)` – read secrets (values are redacted in output).
- `dbutils.widgets` – notebook parameters (`text`, `dropdown`, `get`).
- `dbutils.notebook.run(path, timeout, args)` and `dbutils.notebook.exit(value)` – call notebooks and return values.
- `dbutils.jobs.taskValues` – pass values between job tasks.

Tip: in Unity Catalog workspaces prefer **volumes** (`/Volumes/catalog/schema/volume/...`) over DBFS mounts for files.
""",
    },
    {
        "level": "medium",
        "q": "How do you connect Databricks to ADLS Gen2 securely?",
        "a": """
Recommended (Unity Catalog):
1. Create an **Access Connector for Azure Databricks** (a managed identity).
2. Grant it **Storage Blob Data Contributor** on the storage account / container.
3. In Unity Catalog create a **storage credential** that uses the connector, then an **external location** for the `abfss://container@account.dfs.core.windows.net/path`.
4. Grant users `READ FILES` / `WRITE FILES` or create external tables/volumes on it.

Older approaches you may be asked about:
- **Service principal + OAuth** set in Spark config (`fs.azure.account.auth.type`, client id/secret from a Key Vault-backed secret scope).
- **Mounts** (`dbutils.fs.mount`) – legacy and not recommended with Unity Catalog.
- **Account keys / SAS** – avoid in production.

Never hard-code secrets in notebooks.
""",
    },
    {
        "level": "medium",
        "q": "What is Photon?",
        "a": """
**Photon** is Databricks' native vectorised query engine written in C++. It runs Spark SQL and DataFrame operations faster than the JVM engine, especially scans, joins, aggregations and writes to Delta/Parquet.

- It's on by default for SQL warehouses and serverless, and optional for clusters (Photon-enabled runtime).
- No code changes are needed; unsupported operations fall back to normal Spark.
- Python UDFs don't benefit, so prefer built-in functions.
- It costs more DBUs per hour, so it pays off when the job is mostly SQL/DataFrame work on large data.
""",
    },
    {
        "level": "medium",
        "q": "How does cluster autoscaling work and what are its risks?",
        "a": """
You set **min and max workers**; Databricks adds workers when there are pending tasks and removes idle ones.

Good for: variable workloads and shared interactive clusters.

Risks and caveats:
- **Streaming** jobs on classic autoscaling can scale poorly; consider fixed size or enhanced autoscaling in declarative pipelines.
- Scale-up takes minutes on classic compute (VM provisioning), so short jobs gain little. **Pools** (pre-warmed VMs) reduce start time.
- Removing workers loses cached data and shuffle files (mitigated by decommissioning).
- Set **auto-termination** on interactive clusters to avoid paying for idle clusters.
- Spot instances cut cost but can be evicted; keep the driver on-demand.
""",
    },
    {
        "level": "easy",
        "q": "What are Databricks widgets and how do you parameterise a notebook from ADF?",
        "a": """
Widgets define notebook parameters:

```python
dbutils.widgets.text("run_date", "")
run_date = dbutils.widgets.get("run_date")
```

From **ADF**, the *Databricks Notebook* activity has **Base parameters**; each key/value maps to a widget of the same name, e.g. `run_date = @formatDateTime(pipeline().TriggerTime, 'yyyy-MM-dd')`.

To return a value to ADF, end the notebook with `dbutils.notebook.exit(json.dumps({...}))` and read it in ADF with `@activity('Notebook1').output.runOutput`.
""",
    },
    {
        "level": "medium",
        "q": "What is the difference between managed and external tables in Databricks?",
        "a": """
- **Managed table**: Unity Catalog manages both **metadata and data files** in the managed storage location of the catalog/schema. `DROP TABLE` deletes the data (recoverable for a short period with `UNDROP` in UC). Databricks can apply automatic optimisations (e.g. predictive optimization).
- **External table**: metadata in the catalog, but files live at a **path you specify** (an external location). `DROP TABLE` removes only metadata; files stay.

Use **managed** by default (simpler, better optimised). Use **external** when other tools must read/write the same files directly, or when data must stay in a specific storage account you control.
""",
    },
    {
        "level": "hard",
        "q": "How do you control costs in Databricks?",
        "a": """
A strong answer covers compute, storage and governance:

- **Right compute type**: job clusters / serverless for production, not all-purpose; SQL warehouses with auto-stop.
- **Auto-termination** on interactive clusters; **cluster policies** to cap node types, max workers and enforce tags.
- **Autoscaling** with sensible min/max; **spot** workers for fault-tolerant batch.
- **Incremental processing** (Auto Loader, `MERGE` on changed data only, `availableNow` triggers) instead of full reloads.
- **Table layout**: liquid clustering / OPTIMIZE to reduce data scanned; VACUUM to remove old files.
- Avoid Python UDFs and huge `collect()`s; use Photon where it helps.
- **Monitoring**: system tables (`system.billing.usage`), budgets/alerts, tags per team/project for chargeback.
""",
    },
    {
        "level": "medium",
        "q": "What are Databricks system tables?",
        "a": """
Read-only tables in the `system` catalog (Unity Catalog) with operational data about your account, for example:

- `system.billing.usage` and `system.billing.list_prices` – DBU usage and cost.
- `system.access.audit` – audit logs (who did what).
- `system.access.table_lineage` / `column_lineage` – lineage.
- `system.compute.clusters`, `system.lakeflow.jobs` / `job_run_timeline` – compute and job history.
- `system.query.history` – SQL warehouse query history.

You can build cost dashboards and alerts (e.g. "jobs whose cost doubled week over week") directly on them.
""",
    },
    {
        "level": "medium",
        "q": "Explain Structured Streaming checkpoints and triggers.",
        "a": """
**Checkpoint** (`checkpointLocation`): stores the source offsets processed, state for stateful operations and the commit log. It gives **fault tolerance and exactly-once** output to idempotent sinks like Delta. One checkpoint per stream, never shared, and don't delete it unless you intend to reprocess.

**Triggers**:
- default (micro-batch as fast as possible),
- `processingTime="1 minute"` – fixed interval,
- `availableNow=True` – process everything available then stop (great for scheduled incremental batch),
- `once=True` – legacy version of availableNow,
- continuous – experimental low-latency mode.

Changing a query in incompatible ways (e.g. changing aggregation keys) can require a new checkpoint.
""",
    },
    {
        "level": "hard",
        "q": "Explain watermarks in Spark Structured Streaming.",
        "a": """
A **watermark** tells Spark how late data can arrive, so it can **finalise windows and drop old state**.

```python
(events
  .withWatermark("event_time", "10 minutes")
  .groupBy(F.window("event_time", "5 minutes"), "device_id")
  .count())
```

- Watermark = max event time seen − 10 minutes. Windows that end before it are finalised.
- Events older than the watermark **may be dropped**.
- Without a watermark, state for aggregations, dedup (`dropDuplicates`) and stream-stream joins **grows forever** → memory issues.
- Output modes: `append` emits a window only once it's final; `update` emits changes as they happen.
""",
    },
    {
        "level": "easy",
        "q": "How do you schedule and pass parameters between notebooks?",
        "a": """
Options:
1. **`%run ./other_notebook`** – includes the other notebook in the same context (functions and variables are shared). Good for shared helper code.
2. **`dbutils.notebook.run("path", 600, {"p": "v"})`** – runs it as a separate ephemeral job; pass parameters as widgets and get back the string from `dbutils.notebook.exit()`. Can be parallelised with threads.
3. **Jobs with multiple tasks** – the production approach; pass values with **task values** and job parameters.

For shared code in production, prefer **Python modules / wheels** in the repo over `%run`.
""",
    },
    {
        "level": "medium",
        "q": "What is Databricks Connect / how do you unit test Databricks code?",
        "a": """
- Put transformation logic in **plain Python functions** that take and return DataFrames, outside notebooks.
- Test with **pytest** and a local `SparkSession` (`master('local[2]')`) on small in-memory DataFrames; compare with `assertDataFrameEqual` (`pyspark.testing`, Spark 3.5+) or `chispa`.
- **Databricks Connect** lets your IDE run Spark code on a remote Databricks cluster/serverless, useful for integration tests that need Unity Catalog tables.
- Run tests in CI on every pull request; run integration tests after deploying to a test workspace with Asset Bundles.
""",
    },
    {
        "level": "hard",
        "q": "A notebook works on your all-purpose cluster but fails in a scheduled job. What do you check?",
        "a": """
1. **Identity**: the job runs as its owner or a **service principal**, which may lack permissions on tables, external locations, secrets or storage.
2. **Cluster config differences**: runtime version, Spark configs, libraries installed on the interactive cluster but not on the job cluster, init scripts, access mode (shared vs single user).
3. **State left in the notebook session**: variables, temp views or widgets defined in cells you ran manually.
4. **Parameters**: widgets that default to values only valid in dev.
5. **Relative paths / working directory** and workspace vs repo paths.
6. **Network**: job cluster in a different VNet/subnet or firewall rules.
7. Read the **driver logs / stderr** of the job run and the Spark UI.
""",
    },
]
