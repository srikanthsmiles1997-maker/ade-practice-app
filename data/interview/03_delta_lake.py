TOPIC = "Delta Lake"

ITEMS = [
    {
        "level": "easy",
        "q": "What is Delta Lake and why not just use Parquet?",
        "a": """
**Delta Lake** = Parquet data files + a **transaction log** (`_delta_log/` JSON commits and Parquet checkpoints).

What the log adds over plain Parquet:
- **ACID transactions**: readers never see half-written data; concurrent writers are handled with optimistic concurrency.
- **UPDATE / DELETE / MERGE** support.
- **Schema enforcement and evolution**.
- **Time travel** (query older versions) and `RESTORE`.
- **Data skipping** using per-file statistics, plus OPTIMIZE / liquid clustering.
- Unified batch and streaming source/sink, **Change Data Feed**.
""",
    },
    {
        "level": "medium",
        "q": "How does the Delta transaction log work?",
        "a": """
- Every write creates a new commit file `_delta_log/00000000000000000N.json` listing actions: **add** file, **remove** file, metadata/schema change, protocol, commit info.
- The table state at version N = replay of all actions up to N. Every 10 commits (by default) Delta writes a **checkpoint** Parquet file so readers don't replay thousands of JSON files.
- Writers use **optimistic concurrency**: they read the latest version, write new data files, then try to commit version N+1 atomically. If someone else committed first, Delta checks for logical conflicts and either retries or raises a `ConcurrentModificationException`.
- Removed files stay on storage (for time travel) until `VACUUM` deletes them.
""",
    },
    {
        "level": "medium",
        "q": "Write a MERGE (upsert) statement and explain the common pitfalls.",
        "a": """
```sql
MERGE INTO silver.customers AS t
USING updates AS s
ON t.customer_id = s.customer_id
WHEN MATCHED AND s.op = 'D' THEN DELETE
WHEN MATCHED THEN UPDATE SET *
WHEN NOT MATCHED AND s.op <> 'D' THEN INSERT *
```

Pitfalls:
- **Duplicate keys in the source** → error "multiple source rows matched". Deduplicate first (ROW_NUMBER, latest per key).
- **Full table scans**: add partition/cluster column predicates to the `ON` clause, e.g. `AND t.event_date >= '2024-01-01'`, so Delta can prune files.
- **Concurrent MERGEs** on the same files → conflicts; partition or cluster so writers touch different files, or serialise.
- `UPDATE SET *` requires matching column names; schema evolution needs `WITH SCHEMA EVOLUTION` (or the autoMerge setting).
""",
    },
    {
        "level": "easy",
        "q": "What is time travel in Delta and how do you use it?",
        "a": """
Query older versions of a table:

```sql
SELECT * FROM sales VERSION AS OF 42;
SELECT * FROM sales TIMESTAMP AS OF '2024-06-01T00:00:00';
DESCRIBE HISTORY sales;
RESTORE TABLE sales TO VERSION AS OF 42;
```

Use cases: audit, reproducing a report, rolling back a bad load, comparing versions.

Limits: you can only go back as far as the files still exist: `VACUUM` removes data files older than the retention (default **7 days**), and log retention is 30 days by default.
""",
    },
    {
        "level": "medium",
        "q": "What do OPTIMIZE, ZORDER and VACUUM do?",
        "a": """
- **OPTIMIZE**: compacts small files into larger ones (~1 GB target) to speed up reads.
- **ZORDER BY (col1, col2)**: during OPTIMIZE, co-locates related values in the same files so **data skipping** works better for filters on those columns. Not incremental: it rewrites a lot of data each time.
- **VACUUM**: deletes data files no longer referenced by the table and older than the retention period (default 7 days / 168 hours). After vacuum, time travel to older versions fails.

Don't reduce VACUUM retention below the longest running query/stream, or readers can fail with missing files. On new tables Databricks recommends **liquid clustering** instead of ZORDER.
""",
    },
    {
        "level": "medium",
        "q": "What is liquid clustering and when would you use it instead of partitioning?",
        "a": """
**Liquid clustering** (`CLUSTER BY (col1, col2)`) organises data by clustering keys **incrementally** without fixed folder partitions.

```sql
CREATE TABLE events (...) CLUSTER BY (event_date, customer_id);
ALTER TABLE events CLUSTER BY (customer_id);   -- keys can change without rewriting
OPTIMIZE events;                                -- clusters new data incrementally
```

Advantages over partitioning + Z-order:
- No small-file problem from high-cardinality partitions; works well for skewed data.
- You can **change keys** later without rewriting the whole table.
- Incremental: OPTIMIZE only clusters new or unclustered data.
- `CLUSTER BY AUTO` lets Databricks pick keys based on query patterns (managed tables).

Databricks recommends it for **all new Delta tables**. Classic partitioning still makes sense mainly for very large tables with a clear low-cardinality key (e.g. date) used for data management like deleting whole partitions.
""",
    },
    {
        "level": "medium",
        "q": "Schema enforcement vs schema evolution in Delta?",
        "a": """
- **Schema enforcement**: writes with columns that don't exist or incompatible types are **rejected** (`AnalysisException: A schema mismatch detected`). Protects tables from bad data.
- **Schema evolution**: explicitly allow changes:
  - `df.write.option("mergeSchema", "true").mode("append")` adds new columns.
  - `.option("overwriteSchema", "true")` with overwrite replaces the schema (and allows type changes).
  - `MERGE WITH SCHEMA EVOLUTION` for merges.
- Renaming/dropping columns needs **column mapping** (`delta.columnMapping.mode = 'name'`).
- Type widening (e.g. INT → BIGINT) is supported in newer Delta versions with the type widening feature.
""",
    },
    {
        "level": "medium",
        "q": "What is Change Data Feed (CDF)?",
        "a": """
CDF records **row-level changes** (insert, update_preimage, update_postimage, delete) for each commit of a Delta table.

```sql
ALTER TABLE silver.orders SET TBLPROPERTIES (delta.enableChangeDataFeed = true);
SELECT * FROM table_changes('silver.orders', 120);         -- from version 120
```
```python
spark.readStream.option("readChangeFeed", "true").option("startingVersion", 120).table("silver.orders")
```

Use it to propagate only changed rows from silver to gold, to feed downstream systems, or for audit, instead of re-reading the whole table. Extra columns: `_change_type`, `_commit_version`, `_commit_timestamp`.
""",
    },
    {
        "level": "hard",
        "q": "How do you implement SCD Type 2 with Delta MERGE?",
        "a": """
A common trick: union the updates twice so one MERGE both **expires** the old row and **inserts** the new version.

```sql
MERGE INTO dim_customer t
USING (
  -- rows to insert as new versions (merge_key NULL → never matches)
  SELECT NULL AS merge_key, s.* FROM staged s
  JOIN dim_customer d ON d.customer_id = s.customer_id AND d.is_current
  WHERE d.city <> s.city
  UNION ALL
  -- rows to match on the business key
  SELECT s.customer_id AS merge_key, s.* FROM staged s
) u
ON t.customer_id = u.merge_key AND t.is_current
WHEN MATCHED AND t.city <> u.city THEN
  UPDATE SET is_current = false, valid_to = u.effective_date
WHEN NOT MATCHED THEN
  INSERT (customer_id, city, valid_from, valid_to, is_current)
  VALUES (u.customer_id, u.city, u.effective_date, NULL, true)
```

Alternatives: **AUTO CDC / APPLY CHANGES** in Lakeflow Declarative Pipelines with `STORED AS SCD TYPE 2`, or a hash column of tracked attributes to detect changes.
""",
    },
    {
        "level": "medium",
        "q": "How do concurrent writes work in Delta and how do you avoid conflicts?",
        "a": """
Delta uses **optimistic concurrency control**: two writers can work in parallel; at commit time Delta checks if the files they read were changed by another commit.

Conflict examples: `ConcurrentAppendException`, `ConcurrentDeleteReadException`, `ConcurrentDeleteDeleteException`, `MetadataChangedException`.

Avoid them by:
- Making concurrent jobs touch **different partitions/clusters** and putting those predicates explicitly in MERGE/UPDATE conditions.
- Using **row-level concurrency** (deletion vectors + liquid clustering on Databricks), which reduces conflicts to the row level.
- Serialising writers (one job per table) or retry logic.
- Never running schema changes during heavy writes.
""",
    },
    {
        "level": "medium",
        "q": "What are deletion vectors?",
        "a": """
**Deletion vectors** let DELETE, UPDATE and MERGE mark rows as removed in a small side file instead of **rewriting the whole Parquet file** (merge-on-read).

- Much faster writes for small changes on big files.
- Reads apply the vector to skip deleted rows.
- Files are physically rewritten later by `OPTIMIZE`/`REORG TABLE ... APPLY (PURGE)` or auto compaction.
- Enabled by default on new tables in recent Databricks runtimes; older readers that don't support the feature can't read the table.
""",
    },
    {
        "level": "easy",
        "q": "How do you convert an existing Parquet table to Delta?",
        "a": """
```sql
CONVERT TO DELTA parquet.`abfss://data@acct.dfs.core.windows.net/sales/`
  PARTITIONED BY (sale_date DATE);
```
It creates the `_delta_log` from existing files **in place** without rewriting data. Alternatively use `CREATE TABLE ... AS SELECT` / `DEEP CLONE` to copy into a new managed Delta table (rewrites data but lets you change layout).
""",
    },
    {
        "level": "medium",
        "q": "Shallow clone vs deep clone?",
        "a": """
- **Deep clone**: copies data files **and** metadata to the target. Independent copy; good for backups, migrations, moving to managed tables. Can be re-run incrementally.
- **Shallow clone**: copies only the **metadata**; data files are referenced from the source. Instant and cheap; good for testing changes on prod-like data. If the source vacuums its files, the shallow clone can break.

```sql
CREATE TABLE dev.sales_test SHALLOW CLONE prod.sales;
CREATE OR REPLACE TABLE backup.sales DEEP CLONE prod.sales;
```
""",
    },
    {
        "level": "hard",
        "q": "A Delta table query got slow over months. How do you investigate?",
        "a": """
1. `DESCRIBE DETAIL t` → **numFiles** and sizeInBytes: many small files? → OPTIMIZE / auto compaction / liquid clustering.
2. `DESCRIBE HISTORY t` → frequent small appends, MERGEs rewriting a lot, when OPTIMIZE last ran.
3. Check the query plan: are **files pruned**? (`files read` vs total in the SQL UI). If not, filters aren't on clustering/partition columns, or stats aren't collected on those columns (`delta.dataSkippingNumIndexedCols`, default 32 first columns).
4. Over-partitioning: thousands of partitions with tiny files.
5. Too many deletion vectors not purged; old log files without checkpoints.
6. Run VACUUM to reduce storage listing overhead; consider predictive optimization on managed tables.
""",
    },
    {
        "level": "medium",
        "q": "What table properties and constraints can you set on Delta tables?",
        "a": """
Constraints:
```sql
ALTER TABLE orders ALTER COLUMN order_id SET NOT NULL;
ALTER TABLE orders ADD CONSTRAINT positive_amount CHECK (amount >= 0);
```
Writes violating them fail. Unity Catalog also supports informational **PRIMARY KEY / FOREIGN KEY** constraints (not enforced).

Useful properties:
- `delta.enableChangeDataFeed`
- `delta.autoOptimize.optimizeWrite`, `delta.autoOptimize.autoCompact`
- `delta.logRetentionDuration`, `delta.deletedFileRetentionDuration`
- `delta.columnMapping.mode = 'name'` (rename/drop columns)
- `delta.enableDeletionVectors`
- **Generated columns** and **identity columns** (`GENERATED ALWAYS AS IDENTITY`) for surrogate keys.
""",
    },
    {
        "level": "medium",
        "q": "How do you make a batch load idempotent (safe to re-run)?",
        "a": """
Re-running a failed or duplicated run must not create duplicates:

- Use **MERGE** on a business key instead of blind `append`.
- Or **replace a slice**: `df.write.mode("overwrite").option("replaceWhere", "load_date = '2024-06-01'")` (or dynamic partition overwrite).
- For streaming/Auto Loader: rely on **checkpoints**; for `foreachBatch` writes use `txnAppId` + `txnVersion` options so Delta skips already-committed batches.
- Record processed files/batches in a control table; make downstream steps keyed by run date.
""",
    },
    {
        "level": "easy",
        "q": "What's the difference between DELETE + VACUUM and dropping a table, for GDPR deletion requests?",
        "a": """
`DELETE FROM customers WHERE id = 42` only creates a new version; the old data files (with the person's data) are still on storage for **time travel**. To physically remove them:
1. `DELETE` (or `MERGE`) the rows.
2. If deletion vectors are used, run `REORG TABLE ... APPLY (PURGE)` to rewrite files.
3. `VACUUM` after the retention period so old files are deleted.
Also handle **CDF** data, clones and downstream copies. `DROP TABLE` on a managed table removes everything, but that's rarely what you want.
""",
    },
]
