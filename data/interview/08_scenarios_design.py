TOPIC = "Scenario & design questions"

ITEMS = [
    {
        "level": "hard",
        "q": "Design an end-to-end Azure pipeline to ingest data from on-prem SQL Server, an API and CSV files into a reporting layer.",
        "a": """
**Ingestion**
- On-prem SQL Server → **ADF Copy** via **self-hosted IR**, incremental with watermark/CDC → ADLS `raw/` as Parquet, folder per source/table/date.
- REST API → ADF Web/Copy (REST connector with pagination) or a Databricks job (Python requests) → raw JSON.
- CSV drops → landing container; **storage event trigger** or **Auto Loader**.

**Processing (Databricks, Unity Catalog)**
- **Bronze**: Auto Loader into Delta, add `_ingest_time`, `_source_file`.
- **Silver**: clean types, dedupe, MERGE upserts, SCD2 for dimensions, data-quality expectations.
- **Gold**: star schema / aggregates for reporting.

**Serving**: Power BI on a **Databricks SQL warehouse** (or Fabric/Synapse).

**Orchestration**: ADF master pipeline or Databricks Jobs; parameters; retries.
**Cross-cutting**: Key Vault + managed identities, private endpoints, CI/CD (Asset Bundles / ARM), monitoring and alerts, lineage via Unity Catalog, cost tags.
""",
    },
    {
        "level": "hard",
        "q": "How would you process a 5 TB one-time historical backfill plus daily incremental loads?",
        "a": """
- **Separate the backfill** from the daily job: same transformation code, different parameters.
- Backfill in **chunks** (e.g. month by month) so failures restart only one chunk, using `replaceWhere` per chunk for idempotency; track progress in a control table.
- Size compute for throughput (bigger job cluster, Photon), raise shuffle partitions, write with good layout (liquid clustering) and run OPTIMIZE at the end.
- Validate counts and sums per chunk vs the source.
- Then switch to **incremental**: watermark/CDC/Auto Loader `availableNow`, MERGE only changed rows.
- Don't run backfill and daily load against the same table partitions concurrently.
""",
    },
    {
        "level": "hard",
        "q": "How do you handle late-arriving data (facts arriving before or after their dimension rows)?",
        "a": """
**Late facts** (events from last week arriving today):
- Partition/cluster by **event date**, not load date; MERGE into the right date; recompute affected gold aggregates (only the impacted dates, e.g. via CDF or a list of changed dates).
- In streaming: watermarks define how late is accepted; very late data goes to a side table for reprocessing.

**Early-arriving facts / late dimensions** (fact references a customer not yet in the dimension):
- Insert an **inferred member** (placeholder dimension row with the business key and "Unknown" attributes) so the fact keeps a valid surrogate key; update it when the real dimension row arrives (SCD1 update of the placeholder).
- Or load facts with key `-1` (unknown) and re-key later, which is simpler but needs a fix-up job.
""",
    },
    {
        "level": "medium",
        "q": "Star schema vs snowflake schema; fact vs dimension tables?",
        "a": """
- **Fact table**: measurable events (sales, clicks) at a defined **grain**, with foreign keys to dimensions and numeric measures. Types: transactional, periodic snapshot, accumulating snapshot, factless.
- **Dimension table**: descriptive context (customer, product, date) with attributes for filtering/grouping; surrogate keys; may track history (SCD).
- **Star schema**: dimensions are **denormalised**, one join from fact to each dimension. Simple and fast for BI (Power BI loves it).
- **Snowflake schema**: dimensions normalised into sub-dimensions (product → category → department). Less redundancy, more joins.

In lakehouse gold layers, star schemas are the norm.
""",
    },
    {
        "level": "medium",
        "q": "Explain SCD types 0, 1, 2, 3 and 6.",
        "a": """
- **Type 0**: never change (original value kept, e.g. date of birth).
- **Type 1**: **overwrite** the attribute; no history.
- **Type 2**: **new row per change** with `valid_from`, `valid_to`, `is_current` (and a new surrogate key). Full history.
- **Type 3**: keep **previous value in an extra column** (`current_city`, `previous_city`); limited history.
- **Type 4**: history in a separate history table.
- **Type 6** (1+2+3): Type 2 rows plus a current-value column updated on all rows of that entity.

Most interviews focus on implementing Type 1 (simple MERGE UPDATE) and Type 2 (MERGE with expire + insert, or AUTO CDC in declarative pipelines).
""",
    },
    {
        "level": "hard",
        "q": "How do you design data-quality checks in a lakehouse?",
        "a": """
**What to check** (by layer):
- Bronze: file arrived, schema matches, row count > 0, parse errors.
- Silver: not-null keys, uniqueness, valid ranges/enums, referential integrity, freshness.
- Gold: reconciliation with source (counts/sums), business rules (revenue ≥ 0), trend anomalies.

**How**:
- Lakeflow Declarative Pipelines **expectations** (`warn`, `drop`, `fail`), or Great Expectations / dbt tests / custom PySpark checks.
- **Quarantine** bad rows to an error table with a reason instead of dropping silently.
- Severity levels: block publishing for critical rules, alert for warnings.
- Store results in an audit table and build a DQ dashboard; alert owners.
""",
    },
    {
        "level": "hard",
        "q": "Batch vs streaming: how do you decide, and what is the Lambda vs Kappa architecture?",
        "a": """
**Decide on latency needs and cost**: if the business needs minutes-level freshness (fraud, IoT alerts), stream; if daily/hourly is fine, batch is cheaper and simpler. With Structured Streaming + `availableNow`, the **same code** can run as incremental batch now and continuous later.

- **Lambda**: separate **batch** layer (accurate, recomputed) and **speed** layer (fast, approximate), merged at serving. Two code paths to maintain.
- **Kappa**: **one streaming** path; reprocess history by replaying the log (Kafka/Event Hubs or Delta). Delta Lake makes Kappa-style designs practical because the same tables serve batch and streaming.
""",
    },
    {
        "level": "medium",
        "q": "How do you implement a restartable, auditable pipeline (control framework)?",
        "a": """
- **Control table**: one row per pipeline/table with config (source, target, load type, watermark, active).
- **Audit table**: one row per run and step: run_id, start/end time, status, rows read/written/rejected, error message, watermark before/after.
- Steps update status at start and end; a failed run can **resume from the failed step** because each step is idempotent.
- Watermarks are only advanced after successful commits.
- Dashboards/alerts on the audit table; it also helps answer "when did this data arrive?" for business users.
""",
    },
    {
        "level": "hard",
        "q": "How would you migrate an on-prem SQL Server data warehouse (SSIS + stored procedures) to Azure Databricks?",
        "a": """
1. **Assess**: inventory SSIS packages, stored procedures, tables, data volumes, dependencies, SLAs and consumers (reports).
2. **Land data**: ADF + SHIR to copy source tables into bronze (initial full load, then incremental).
3. **Re-platform logic**: translate stored procedures into Spark SQL / PySpark (bronze → silver → gold); tools like Databricks' migration accelerators (e.g. Lakebridge) help convert SQL. Replace cursor/row-by-row logic with set-based logic.
4. **Re-model** where useful (star schemas in gold, liquid clustering instead of indexes).
5. **Validate**: run old and new in parallel, compare row counts, sums, and sample records per table/report.
6. **Cut over** reports (Power BI to Databricks SQL), then decommission.
7. Governance (Unity Catalog), CI/CD and monitoring from day one.
""",
    },
    {
        "level": "medium",
        "q": "How do you choose between partitioning by date vs liquid clustering for a 10 TB events table?",
        "a": """
- Queries mostly filter by **date ranges** + maybe customer_id; data arrives daily; old data is deleted after 2 years.
- **Liquid clustering** on `(event_date, customer_id)`: flexible multi-column skipping, no small-file issue, keys can change. Databricks' default recommendation for new tables.
- **Date partitioning** still useful if you regularly need to **drop/overwrite whole days** cheaply or other engines that only understand Hive-style partitions read the files.
- Never partition by high-cardinality columns (customer_id), and keep partitions ≥ 1 GB.

Good answer: start with liquid clustering; justify partitioning only with a specific operational need.
""",
    },
    {
        "level": "medium",
        "q": "How do you handle deletes from the source system in your lake?",
        "a": """
- **CDC feeds** (SQL Server CDC, Debezium, ADF CDC): carry an operation type; apply with MERGE `WHEN MATCHED AND op = 'D' THEN DELETE`.
- **Soft deletes**: keep the row with `is_deleted = true` and `deleted_at` (good for audit and SCD2).
- No CDC: periodic **full key extract** and anti-join with the target to find missing keys (`WHEN NOT MATCHED BY SOURCE THEN DELETE` in Delta MERGE).
- Propagate downstream with Change Data Feed so gold tables also remove them.
""",
    },
    {
        "level": "hard",
        "q": "You need near real-time dashboards (under 1 minute latency) on sales events. Design it.",
        "a": """
- **Ingest**: POS apps → **Event Hubs** (partition key = store_id for ordering).
- **Process**: Databricks **Structured Streaming** (or declarative pipeline in continuous mode) reading Event Hubs via Kafka API → bronze Delta (append) → silver (parse, dedupe with watermark, enrich with a broadcast store dimension) → gold aggregates by minute/store with watermark and `update` output, or **materialized views** refreshed frequently.
- **Serve**: Databricks SQL warehouse (serverless) with Power BI DirectQuery, or a low-latency store (e.g. Fabric Eventhouse/KQL, Azure SQL, Cosmos DB) if sub-second queries are needed.
- **Reliability**: checkpoints, exactly-once Delta sinks, dead-letter for bad events, monitoring of lag (input vs processed rate).
- Discuss cost: always-on cluster vs micro-batch every minute.
""",
    },
]
