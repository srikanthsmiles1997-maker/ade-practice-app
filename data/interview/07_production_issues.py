TOPIC = "Production issues & fixes"

ITEMS = [
    {
        "level": "medium",
        "q": "A daily Spark job that took 20 minutes now takes 3 hours. How do you troubleshoot?",
        "a": """
**Approach: compare with a good run, find the slow stage, find the cause.**

1. **What changed?** Data volume (input size, row counts), code deploys, cluster config/runtime, source system behaviour, a new join or column.
2. **Spark UI** of the slow run: which stage dominates? Look at task duration **max vs median** (skew), **spill**, **GC time**, **shuffle read/write**, number of tasks.
3. **SQL plan**: has a broadcast join become sort-merge because a table grew? Are partition filters still pruning? Did a join explode the row count (duplicate keys)?
4. **Storage**: small files accumulated on input tables (`DESCRIBE DETAIL` numFiles) → OPTIMIZE.
5. **Cluster**: fewer nodes (autoscale limits, spot evictions), slower start, other jobs sharing the cluster.

**Typical fixes**: fix skew (AQE/salting), restore broadcast hint, compact files, add clustering, process incrementally instead of full reloads, right-size the cluster.
""",
    },
    {
        "level": "medium",
        "q": "Job fails with java.lang.OutOfMemoryError / 'Container killed due to exceeding memory limits'. What do you do?",
        "a": """
**First find where**: driver or executor? (Error message + which log.)

**Driver OOM**, typical causes:
- `collect()`, `toPandas()`, large `display()`.
- Broadcasting a large table (auto broadcast after stats were wrong, or an explicit hint).
- Huge plans (loops building hundreds of unions/withColumns), very many small files to list.
→ Remove collects, write results to tables, lower `autoBroadcastJoinThreshold`, use `select` with many columns at once instead of chained `withColumn`, bigger driver as a last resort.

**Executor OOM / memory overhead exceeded**:
- Skewed partitions, too few shuffle partitions, `explode` producing huge rows, big pandas UDF batches.
→ Increase shuffle partitions, fix skew, reduce `spark.sql.execution.arrow.maxRecordsPerBatch`, raise `spark.executor.memoryOverhead` for Python-heavy jobs, use memory-optimised nodes.

**Prevention**: alerts on duration/memory, test with production-size data.
""",
    },
    {
        "level": "medium",
        "q": "Duplicate records appeared in a silver table after a pipeline re-run. How do you fix and prevent it?",
        "a": """
**Root cause** usually: the load used `append`, and a failed or manual re-run appended the same batch again. Other causes: source sent duplicates, a join with non-unique keys, Auto Loader checkpoint was deleted/reset.

**Fix now**:
1. Identify duplicates: `GROUP BY key HAVING COUNT(*) > 1` (or full-row duplicates).
2. Rewrite cleanly, e.g. `CREATE OR REPLACE TABLE t AS SELECT * EXCEPT(rn) FROM (SELECT *, ROW_NUMBER() OVER (PARTITION BY key ORDER BY updated_at DESC) rn FROM t) WHERE rn = 1` or `RESTORE` to the version before the bad run (`DESCRIBE HISTORY`).
3. Rebuild downstream gold tables.

**Prevent**:
- Make loads **idempotent**: `MERGE` on business keys, or `replaceWhere` for the batch date.
- Deduplicate the source inside the batch before MERGE.
- Data-quality checks (uniqueness expectation) that fail the job before publishing.
- Never delete streaming checkpoints casually.
""",
    },
    {
        "level": "hard",
        "q": "MERGE fails with 'Cannot perform Merge as multiple source rows matched and attempted to modify the same target row'. Fix?",
        "a": """
**Cause**: the source (updates) has **more than one row per merge key**, so Delta doesn't know which one to apply.

**Fix**: deduplicate the source to one row per key first, keeping the latest change:

```python
w = Window.partitionBy("id").orderBy(F.desc("updated_at"), F.desc("seq"))
latest = updates.withColumn("rn", F.row_number().over(w)).filter("rn = 1").drop("rn")
```

Also check the `ON` condition: a missing key column (e.g. composite key `id + country`) makes unrelated rows match. Add a uniqueness check on the source as a data-quality rule and log the duplicates for the source team.
""",
    },
    {
        "level": "hard",
        "q": "One task in a stage runs for 45 minutes while all others finish in 30 seconds. What is it and how do you fix it?",
        "a": """
Classic **data skew**: one partition holds most rows of a hot key (often `NULL`, `'UNKNOWN'`, `-1`, or one huge customer).

**Confirm**: Spark UI stage → task summary: max duration and shuffle read size far above the 75th percentile. Then query the key distribution: `df.groupBy("key").count().orderBy(F.desc("count"))`.

**Fix**:
1. Ensure **AQE skew join** is enabled (and the skew threshold is met).
2. Filter **NULL keys** before the join (they never match in an inner join anyway) and union them back if needed.
3. **Broadcast** the smaller side if it fits in memory.
4. **Salt** the hot keys (spread across N sub-keys) or process the hot keys in a separate branch.
5. For aggregations, two-stage aggregation with a salt.
""",
    },
    {
        "level": "medium",
        "q": "A pipeline failed halfway: some tables are updated, others are not. How do you recover?",
        "a": """
1. **Stop downstream consumers** from reading inconsistent data (pause dependent jobs/dashboards refresh).
2. Check what completed: job run logs, control/audit table, `DESCRIBE HISTORY` on each Delta table (which version was written by this run).
3. Options:
   - **Re-run** the failed run from the failed task (Jobs "repair run") if loads are **idempotent**.
   - Or **roll back** the partially updated tables with `RESTORE TABLE t TO VERSION AS OF n`, then re-run everything.
4. Root-cause the failure (logs, source availability, schema change) before re-running.

Design lessons: idempotent tasks, one transaction per table (Delta), a control table with batch status, and publishing gold tables only after all checks pass (e.g. write to staging then swap/MERGE).
""",
    },
    {
        "level": "medium",
        "q": "The source system added a new column and the pipeline broke. How should you handle schema changes?",
        "a": """
**Why it broke**: Delta **schema enforcement** rejects unknown columns, or downstream code selects columns by position, or a type changed (e.g. INT → STRING).

**Handle it**:
- **Bronze**: ingest with Auto Loader **schema evolution** (`cloudFiles.schemaEvolutionMode = addNewColumns`); the stream stops once on a new column and picks it up on restart. Keep `_rescued_data` for unexpected/malformed values.
- **Silver**: select columns explicitly by name; allow additive changes with `mergeSchema` / `MERGE WITH SCHEMA EVOLUTION` when agreed.
- **Breaking changes** (type changes, renames): alert and handle deliberately (column mapping, type widening, or new versioned table).
- **Data contracts** with the source team and schema checks in CI.
- Alerting on schema drift so it's a planned change rather than a 3 am failure.
""",
    },
    {
        "level": "medium",
        "q": "Streaming job keeps restarting / fails with checkpoint errors after a code change. What's going on?",
        "a": """
Typical causes:
- The query changed in a way **incompatible with the checkpoint**: different aggregation keys, changed stateful operations, changed source (e.g. different topic), changed number of shuffle partitions for stateful queries.
- **Two streams writing with the same checkpoint**, or the checkpoint folder was partially deleted.
- Source data deleted before it was processed (Kafka retention / Event Hubs retention, or files vacuumed in a Delta source → set `ignoreDeletes`/`skipChangeCommits` or re-start).

Fixes: for incompatible changes start a **new checkpoint** and decide where to restart (`startingOffsets`/`startingVersion` or reprocess from bronze). Make the sink idempotent so reprocessing is safe. Keep checkpoint paths unique per stream and versioned with the code.
""",
    },
    {
        "level": "hard",
        "q": "Streaming job memory keeps growing until it crashes after a few days. Why?",
        "a": """
**Unbounded state**: stateful operations without limits keep every key forever:
- `dropDuplicates()` on a stream without a **watermark**,
- streaming aggregations without watermark,
- stream-stream joins without watermark + time-range join condition,
- `mapGroupsWithState`/`transformWithState` without timeouts.

**Fix**: add `withWatermark(...)` and use `dropDuplicatesWithinWatermark`, add time constraints to joins, set state timeouts. Use the **RocksDB state store** (`spark.sql.streaming.stateStore.providerClass`) so state lives on disk instead of JVM heap. Monitor state size in the streaming query progress (`stateOperators.numRowsTotal`, memory used).
""",
    },
    {
        "level": "medium",
        "q": "Power BI report shows different numbers than the source system. How do you investigate?",
        "a": """
Work backwards layer by layer with the **same filter** (one day, one customer):

1. Gold table vs report: is the report filtering, using a different date (order vs ship date), time zone, or DAX measure logic? Is the dataset refreshed?
2. Gold vs silver: aggregation logic, join types (inner join dropping rows with missing dimension keys!), duplicates from one-to-many joins inflating sums.
3. Silver vs bronze: dedup rules, late-arriving records not yet loaded, filters on status, failed data-quality rows dropped.
4. Bronze vs source: incremental watermark gaps (records updated with an older `modified_date`, timezone shifts), deletes not captured, extraction during source maintenance.

Fix the root cause and add **reconciliation checks** (row counts and sums per day, source vs target) as a scheduled job with alerts.
""",
    },
    {
        "level": "medium",
        "q": "Incremental load using a last_modified watermark is missing some records. Why?",
        "a": """
Common reasons:
- **Clock/timezone** differences between source and the watermark stored (UTC vs local).
- **Long-running transactions** in the source commit rows with a `modified_date` **earlier** than the watermark you already saved.
- Using `>=` vs `>` incorrectly or saving the watermark as `now()` instead of `max(modified_date)` of what was actually read.
- Source updates that don't update the `modified_date` column (bulk fixes, triggers disabled).
- **Deletes** never show up.

Fixes: use the max value *read*, add an **overlap window** (re-read last N minutes/hours and dedupe with MERGE), prefer **CDC / change tracking / rowversion** columns, periodic full reconciliation of keys to catch deletes.
""",
    },
    {
        "level": "medium",
        "q": "ADF Copy activity from on-prem SQL Server is very slow. What do you check?",
        "a": """
1. **Self-hosted IR**: CPU/memory/network of the SHIR VM during the copy; scale up or add nodes; place it near the source.
2. **Source query**: missing indexes for the filter, reading `SELECT *` of wide tables, locking/blocking in the source.
3. **Parallelism**: enable **partitioned reads** (dynamic range on an integer/date column or physical partitions) and parallel copies.
4. **Network**: VPN/ExpressRoute bandwidth, proxy, TLS inspection.
5. **Sink**: writing Parquet requires Java on the SHIR (JRE) and memory; CSV may be faster to write but slower later. Staged copy settings.
6. Look at the Copy activity **monitoring details**: time spent in queue, pre-copy script, reading from source vs writing to sink.
""",
    },
    {
        "level": "easy",
        "q": "A job failed with 'Access denied' / 403 on ADLS. How do you troubleshoot?",
        "a": """
1. **Which identity** made the request? (Cluster's access mode/user, job's run-as service principal, UC storage credential's managed identity, ADF's managed identity.)
2. RBAC: does it have **Storage Blob Data Reader/Contributor** (not just *Reader* or *Contributor*, which are control-plane roles)? Role assignments can take minutes to propagate.
3. **ACLs**: execute permission on every parent folder + read/write on the target.
4. **Network**: storage firewall / private endpoints; is the compute's VNet or trusted service allowed?
5. **Unity Catalog**: does the user have `READ FILES`/`WRITE FILES` on the external location, or the right table privileges?
6. Expired **SAS token / client secret** in a secret scope or linked service.
""",
    },
    {
        "level": "medium",
        "q": "Delta table: 'ConcurrentAppendException: Files were added to the root of the table by a concurrent update'. What does it mean?",
        "a": """
Two jobs wrote to the same table at the same time, and the second writer's operation (e.g. MERGE/UPDATE/DELETE) **read files that the first writer changed or added**, so Delta can't prove there's no conflict.

Fixes:
- Make the operations touch **disjoint data** and make that explicit in the condition (e.g. `ON t.region = 'EU' AND ...`), so Delta's conflict detection can see they don't overlap.
- Use **liquid clustering + deletion vectors** to enable **row-level concurrency** on Databricks.
- Serialise writers to the table (one job, or a queue), or add **retry** logic with backoff.
- Don't run OPTIMIZE at the same time as heavy MERGEs on the same data, or use auto compaction instead.
""",
    },
    {
        "level": "medium",
        "q": "A notebook ran fine yesterday but today fails with 'FileNotFoundException ... It is possible the underlying files have been updated'. Why?",
        "a": """
Spark cached the **list of files** or file metadata, and meanwhile the files changed:
- Another job **overwrote** the table/folder while this one was reading.
- `VACUUM` deleted files that a long-running query or a stale cached DataFrame still referenced (retention set too low).
- Reading plain Parquet/CSV folders that are rewritten in place.

Fixes: use **Delta** (readers see a consistent snapshot), don't vacuum with retention shorter than your longest job, `REFRESH TABLE` / restart to clear stale caches, avoid overwriting while others read (write a new version, or use Delta's atomic overwrite).
""",
    },
    {
        "level": "hard",
        "q": "Cluster takes 10+ minutes to start and jobs miss their SLA. What can you do?",
        "a": """
- Use **serverless jobs / serverless SQL** where possible (seconds to start).
- Use **instance pools** with idle instances (pre-warmed VMs) for job clusters.
- Reduce **init scripts** and library installation at start: bake dependencies into a wheel, use cluster-scoped libraries sparingly, or Databricks container services.
- Check for **VM quota/capacity** issues in the region (cluster events show `CLOUD_PROVIDER_LAUNCH_FAILURE`, quota errors) → request quota, choose other VM families.
- Run several small tasks on a **shared job cluster** inside one job instead of a new cluster per task.
- Start the pipeline earlier or make it incremental so it runs faster once started.
""",
    },
    {
        "level": "medium",
        "q": "A job reads a CSV and some rows end up with NULLs or shifted columns. What's wrong?",
        "a": """
Usual suspects:
- **Multi-line values** with newlines inside quotes → set `multiLine=true`, correct `quote` and `escape` (`escape='\"'` for doubled quotes).
- **Delimiter inside values** without quoting.
- **Encoding** (UTF-8 vs UTF-16/Windows-1252, BOM) → `encoding` option.
- Schema mismatch: `inferSchema` guessed wrong; types that fail to parse become NULL in **PERMISSIVE** mode.
- Header handling, trailing delimiters.

Fixes: define an explicit schema, use `mode=PERMISSIVE` with `columnNameOfCorruptRecord` (or `badRecordsPath` on Databricks) to capture bad rows, Auto Loader `_rescued_data`, and data-quality checks on row counts vs the source file.
""",
    },
    {
        "level": "easy",
        "q": "Timestamps are off by 5.5 hours in reports. What happened?",
        "a": """
Time zone handling. Typical causes:
- Source sends local time (IST) without offset; Spark interprets it with `spark.sql.session.timeZone` (often UTC) or vice versa.
- `current_timestamp()` vs local business date; `to_date()` on a UTC timestamp gives the wrong business day near midnight.
- Power BI / client converting again.

Fix: store timestamps in **UTC** consistently (convert at ingestion with `to_utc_timestamp(ts, 'Asia/Kolkata')`), keep the source time zone in metadata, convert to local time only in the presentation layer (`from_utc_timestamp`), and set the session time zone explicitly in jobs.
""",
    },
    {
        "level": "hard",
        "q": "Your Databricks bill doubled this month. How do you find out why?",
        "a": """
1. Query **`system.billing.usage`** joined with `list_prices`: group cost by `workspace_id`, `sku_name`, `usage_metadata.job_id`, `cluster_id`, `warehouse_id`, and custom **tags**; compare month over month.
2. Look for: all-purpose clusters left running (no auto-termination), jobs moved to interactive clusters, SQL warehouses that never stop (dashboards refreshing every minute), runaway streaming jobs, failed jobs retrying, new serverless usage, Photon enabled on jobs that don't benefit.
3. Job-level: duration trends (`system.lakeflow.job_run_timeline`) to find jobs that got slower (data growth, small files, skew).
4. Fix: cluster policies, auto-stop, schedule review, incremental processing, right-sizing, budgets and alerts.
""",
    },
    {
        "level": "medium",
        "q": "A gold table is empty after a run that 'succeeded'. How can that happen and how do you prevent it?",
        "a": """
How it happens:
- An upstream source delivered an empty file / no new data, and the job did `mode("overwrite")`.
- A filter with a wrong parameter (e.g. empty `run_date` widget → `WHERE date = ''`).
- Inner join with a dimension table that was empty or being reloaded at the same time.
- Errors swallowed by a `try/except: pass`.

Prevention:
- **Data-quality gates** before publishing: minimum row count, row count vs previous run (± threshold), not-null checks; fail the job on violation.
- Use MERGE / `replaceWhere` instead of full overwrite.
- Validate parameters at the start of the job.
- Fast recovery: `RESTORE TABLE gold.x TO VERSION AS OF n`.
""",
    },
    {
        "level": "medium",
        "q": "How do you set up monitoring and alerting for data pipelines?",
        "a": """
**Pipeline health**: job failure alerts (email/Teams/PagerDuty via job notifications or ADF + Azure Monitor alerts), duration thresholds/SLA alerts, retries.

**Data health** (pipelines can succeed with bad data):
- Freshness (max timestamp lag), volume (row counts vs history), schema changes, null/duplicate rates, referential integrity.
- Tools: Lakeflow Declarative Pipelines expectations, Databricks **Lakehouse Monitoring / data quality monitoring**, Great Expectations / dbt tests, custom checks writing to an audit table + SQL alerts.

**Platform**: cluster events, cost (system tables), Log Analytics for ADF/Databricks diagnostic logs, dashboards for on-call.

And a **runbook** for common failures.
""",
    },
    {
        "level": "hard",
        "q": "Tell me about a production issue you solved (how to answer).",
        "a": """
Use the **STAR** format and be specific with numbers:

- **Situation**: "Our nightly sales pipeline (Databricks, ~800 M rows) started missing its 6 am SLA, finishing at 9 am."
- **Task**: "I owned finding the cause and getting it back under 1 hour."
- **Action**: "Spark UI showed one join stage with a 50-minute task while median was 20 s. The key distribution showed 40% of rows had `store_id = -1` (unknown). AQE skew handling wasn't triggering because of our config. I split unknown-store rows into a separate path (no join needed), enabled AQE skew join properly, and added OPTIMIZE with liquid clustering on the fact table, which had 120k small files."
- **Result**: "Runtime dropped from 3 hours to 35 minutes, cost fell ~60%, and I added a duration alert and a skew check to catch it early."

Prepare 2–3 such stories: a performance fix, a data-quality incident, and a failure/recovery.
""",
    },
]
