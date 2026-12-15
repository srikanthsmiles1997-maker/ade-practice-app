TOPIC = "Azure Data Factory"

ITEMS = [
    {
        "level": "easy",
        "q": "What are the main components of Azure Data Factory?",
        "a": """
- **Pipelines**: logical groups of activities (the workflow).
- **Activities**: steps: **Copy**, **Data Flow**, **Databricks Notebook/Job**, **Stored Procedure**, **Lookup**, **Get Metadata**, **ForEach**, **If Condition**, **Until**, **Switch**, **Web**, **Execute Pipeline**, **Wait**, **Fail**, **Set/Append Variable**.
- **Linked services**: connection info (like connection strings) to data stores and compute.
- **Datasets**: named views of data within a linked service (a table, a folder, a file pattern).
- **Integration runtimes**: the compute that runs activities.
- **Triggers**: schedule, tumbling window, storage event, custom event.
- **Parameters, variables, global parameters**, and **Data Flows** (visual Spark transformations).
""",
    },
    {
        "level": "medium",
        "q": "Explain the types of Integration Runtime.",
        "a": """
1. **Azure IR**: fully managed, serverless compute in Azure. Copies between cloud stores, runs Data Flows, dispatches activities. Can use a **managed virtual network** with private endpoints.
2. **Self-hosted IR (SHIR)**: software you install on a VM/on-prem machine to reach **on-premises or private network** sources (SQL Server, file shares, Oracle). Supports high availability with up to 4 nodes. Needs outbound 443 to Azure.
3. **Azure-SSIS IR**: managed cluster to lift-and-shift and run existing **SSIS packages**.

Interview follow-up: "how do you copy from on-prem SQL Server to ADLS?" → SHIR + Copy activity, ideally parquet output, with incremental watermark logic.
""",
    },
    {
        "level": "easy",
        "q": "What trigger types exist in ADF and how do they differ?",
        "a": """
- **Schedule trigger**: wall-clock schedule (cron-like). Many pipelines per trigger; no state of past windows.
- **Tumbling window trigger**: fixed-size, non-overlapping windows with **state**: supports **backfill** of past windows, **retries**, **dependencies** on other tumbling triggers, max concurrency. One pipeline per trigger. Exposes `@trigger().outputs.windowStartTime/windowEndTime`.
- **Storage event trigger**: fires when a blob is created/deleted (via Event Grid); gives `@triggerBody().fileName` / `folderPath`.
- **Custom event trigger**: fires on custom Event Grid topics.
- **Manual / on-demand** via the UI, REST API, SDK.
""",
    },
    {
        "level": "medium",
        "q": "How do you implement an incremental (delta) load from SQL Server in ADF?",
        "a": """
**Watermark pattern**:
1. A control table stores the last loaded watermark per table (e.g. max `modified_date` or rowversion).
2. **Lookup** activity reads the old watermark; another Lookup gets the new max watermark from the source.
3. **Copy** activity with a query `WHERE modified_date > '@{old}' AND modified_date <= '@{new}'` writes to ADLS (Parquet), e.g. into a folder per run date.
4. **Stored Procedure** activity updates the control table with the new watermark only after a successful copy.
5. Databricks then MERGEs the increment into silver.

Alternatives: **Change Tracking / CDC** in SQL Server, ADF's native **CDC resource**, or mapping data flows with CDC.
Handle deletes separately (CDC or periodic full key comparison) because watermarks don't capture them.
""",
    },
    {
        "level": "medium",
        "q": "How do you build a metadata-driven pipeline that copies 200 tables?",
        "a": """
- A **control table** (or JSON config) lists source schema/table, target path, load type (full/incremental), watermark column, active flag.
- **Lookup** reads the active rows → **ForEach** (parallel, `batchCount` e.g. 10–20) → inside, an **Execute Pipeline** or Copy activity with **parameterised datasets** (`@item().table_name`).
- **Switch/If** for full vs incremental logic.
- Log each run (rows copied `@activity('Copy').output.rowsCopied`, status, duration, errors) to a logging table.
- Add new tables by inserting rows, no pipeline changes.

Mention limits: ForEach max batchCount 50; nested ForEach isn't allowed directly (use Execute Pipeline).
""",
    },
    {
        "level": "easy",
        "q": "Parameters vs variables vs global parameters in ADF?",
        "a": """
- **Pipeline parameters**: inputs passed when the pipeline starts; **read-only** during the run. `@pipeline().parameters.x`.
- **Variables**: values you can **change during the run** with Set Variable / Append Variable. `@variables('x')`. (Careful: setting variables inside a parallel ForEach is not thread-safe.)
- **Global parameters**: factory-wide constants (e.g. environment name), overridable per environment in CI/CD.
- **Linked service / dataset parameters**: make connections and datasets reusable.
""",
    },
    {
        "level": "medium",
        "q": "How do you handle errors and retries in ADF pipelines?",
        "a": """
- Activity **retry** count and interval, plus **timeout**.
- **Dependency conditions** between activities: *Succeeded*, *Failed*, *Completed*, *Skipped*. Use them for try/catch patterns: e.g. Copy → (on Failed) → log error + send alert.
- **Fail** activity to fail the pipeline with a custom message and code.
- Copy activity **fault tolerance**: skip incompatible rows and log them to storage.
- Central **error logging** (stored procedure/Log Analytics) and **Azure Monitor alerts** on failed runs.
- Note: if an error is "handled" by an On-Failed path, the pipeline can show **Succeeded**; add a Fail activity if you need the run to show failed.
""",
    },
    {
        "level": "medium",
        "q": "Copy activity: how do you improve its performance?",
        "a": """
- **DIUs** (Data Integration Units) for Azure IR: more DIUs = more compute for the copy (auto by default).
- **Parallel copies** setting, and **partitioned source reads** (physical partitions or dynamic range on a column for SQL sources).
- Use **PolyBase / COPY statement** when loading into Synapse dedicated SQL pool.
- **Staged copy** via Blob/ADLS when needed (e.g. to Synapse or across networks).
- Write **Parquet** (compressed, columnar) instead of CSV.
- For SHIR: scale up/out nodes, check CPU/network on the VM, put it close to the source.
- Avoid copying huge numbers of tiny files one by one; use folder/wildcard copies.
""",
    },
    {
        "level": "medium",
        "q": "Mapping Data Flows vs Databricks notebooks: which would you use?",
        "a": """
**Mapping Data Flows**: visual, low-code transformations that run on ADF-managed Spark clusters. Good for teams without Spark coding skills and moderate transformations. Downsides: cluster start time (minutes; TTL helps), harder to test and version complex logic, cost at scale, less flexibility.

**Databricks**: code-first (PySpark/SQL), better for complex logic, large volumes, Delta Lake features (MERGE, streaming, CDF), unit testing and reuse.

A common answer: **ADF for orchestration and ingestion (Copy)**, **Databricks for transformations**.
""",
    },
    {
        "level": "medium",
        "q": "How do you do CI/CD for ADF?",
        "a": """
1. Connect the **dev** factory to **Git** (Azure DevOps or GitHub). Developers work in feature branches and raise PRs to the collaboration branch (main).
2. Generate ARM templates: either click **Publish** (creates `adf_publish` branch) or, better, use the **automated publish** with the `@microsoft/azure-data-factory-utilities` npm package in the build pipeline.
3. Release pipeline deploys the ARM template to **test** and **prod** factories with environment-specific **parameters** (linked service URLs, Key Vault names, global parameters).
4. Use the **pre/post-deployment script** to stop triggers before deployment and restart them after, and to clean up deleted resources.
5. Keep secrets in **Key Vault**, referenced by linked services; use managed identities.
""",
    },
    {
        "level": "medium",
        "q": "How do you secure ADF connections (secrets, networks)?",
        "a": """
- **Managed identity** of the factory to access ADLS, SQL, Key Vault, Databricks (no secrets at all where possible).
- **Azure Key Vault linked service** for remaining secrets (passwords, connection strings).
- **Managed virtual network + managed private endpoints** so the Azure IR reaches data stores privately; disable public network access on storage/SQL.
- **Self-hosted IR** for on-prem/private networks.
- RBAC on the factory (Data Factory Contributor), and **customer-managed keys** if required.
""",
    },
    {
        "level": "hard",
        "q": "A storage event trigger isn't firing. What do you check?",
        "a": """
1. **Event Grid resource provider** registered in the subscription (`Microsoft.EventGrid`).
2. The storage account is **ADLS Gen2 / StorageV2** (event triggers need it).
3. The trigger is **started** and was published to the live factory (not only saved in Git).
4. **Blob path begins/ends with** filters: case-sensitive, and *begins with* must include the container: `/container/blobs/folder/`.
5. The file is actually created via a **PutBlob/FlushWithClose** event: some tools write with temporary names and rename; filter on the final name/extension, or ignore empty blobs setting.
6. Check **Event Grid subscription metrics** on the storage account (delivered/failed events) and ADF trigger runs monitor.
7. Network/firewall settings that block Event Grid delivery.
""",
    },
    {
        "level": "medium",
        "q": "What are the useful ADF expressions and functions you use often?",
        "a": """
```text
@pipeline().RunId, @pipeline().TriggerTime, @pipeline().parameters.p
@activity('Lookup1').output.firstRow.max_date
@activity('Lookup1').output.value              -- array when firstRowOnly = false
@activity('Copy1').output.rowsCopied
@item().table_name                             -- inside ForEach
@formatDateTime(utcNow(), 'yyyy/MM/dd')
@adddays(utcNow(), -1)
@concat('raw/', pipeline().parameters.src, '/', formatDateTime(utcNow(),'yyyyMMdd'))
@if(equals(variables('x'), ''), 'default', variables('x'))
@json(activity('Notebook1').output.runOutput)
```
String interpolation: `"SELECT * FROM t WHERE d > '@{variables('wm')}'"`.
""",
    },
    {
        "level": "medium",
        "q": "Lookup vs Get Metadata activity?",
        "a": """
- **Lookup**: runs a query or reads a file/table and returns rows (first row or up to **5,000 rows / 4 MB**). Used for watermarks, config tables, driving ForEach.
- **Get Metadata**: returns metadata about a file/folder/table: `exists`, `childItems` (list of files), `lastModified`, `size`, `columnCount`, `structure`. Used to check a file arrived, loop over files, validate schema.

For more than 5,000 rows, page the Lookup, or let a notebook/stored procedure do the work.
""",
    },
    {
        "level": "hard",
        "q": "Design: copy only new files that land in a folder every hour, without reprocessing old ones.",
        "a": """
Options:
1. **Storage event trigger** on file creation → pipeline receives `@triggerBody().fileName` → copy that single file. Simple, near-real-time.
2. **Tumbling window trigger** (hourly) + Copy activity with **filter by last modified** (`modifiedDatetimeStart = windowStart`, `modifiedDatetimeEnd = windowEnd`). Backfill and retries come for free.
3. Land files and let **Databricks Auto Loader** track processed files in its checkpoint (`availableNow` job hourly), which also scales to millions of files.

Also: move/archive processed files or write a control log; make the downstream load idempotent (MERGE).
""",
    },
    {
        "level": "easy",
        "q": "How do you call a Databricks notebook from ADF and pass/return values?",
        "a": """
1. Create an **Azure Databricks linked service** (authenticate with the factory's **managed identity** or a Key Vault-stored token; choose job cluster, existing cluster or instance pool).
2. Add a **Notebook** activity: notebook path + **base parameters** (become widgets).
3. In the notebook: `dbutils.widgets.get("p")`, and at the end `dbutils.notebook.exit(json.dumps({"rows": n}))`.
4. In ADF read `@activity('Notebook1').output.runOutput.rows`.

You can also trigger a whole **Databricks Job** with the newer *Databricks Job* activity, which keeps orchestration logic in Databricks.
""",
    },
    {
        "level": "medium",
        "q": "What's Microsoft Fabric and how does it relate to ADF and Synapse?",
        "a": """
**Microsoft Fabric** is Microsoft's SaaS analytics platform (GA since late 2023) built on **OneLake** (one data lake per tenant, Delta/Parquet format). It bundles **Data Factory** (pipelines + Dataflow Gen2), **Data Engineering** (Spark lakehouses, notebooks), **Data Warehouse**, **Real-Time Intelligence**, **Data Science** and **Power BI**, billed by capacity units.

- Fabric Data Factory is the evolution of ADF; Azure ADF remains available as a PaaS service.
- Microsoft positions Fabric as the successor for many **Synapse Analytics** scenarios.
- Certification: **DP-203** (Azure Data Engineer Associate) was retired on 31 March 2025; the current one is **DP-700** (Fabric Data Engineer Associate).

In interviews, show you know both the classic stack (ADF + ADLS + Databricks/Synapse) and where Fabric fits.
""",
    },
]
