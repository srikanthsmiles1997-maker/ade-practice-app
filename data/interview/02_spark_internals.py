TOPIC = "Spark internals & performance"

ITEMS = [
    {
        "level": "easy",
        "q": "Explain Spark architecture: driver, executors, cluster manager.",
        "a": """
- **Driver**: runs your `main` program / notebook, builds the plan (DAG), schedules **tasks** and collects results.
- **Executors**: JVM processes on worker nodes that run tasks and keep cached data and shuffle files. Each executor has several **cores** (one task per core at a time).
- **Cluster manager**: allocates resources (Databricks, YARN, Kubernetes, standalone).

Flow: **action** → job → split into **stages** at shuffle boundaries → each stage has one **task per partition**.
""",
    },
    {
        "level": "easy",
        "q": "What is the difference between transformations and actions? What is lazy evaluation?",
        "a": """
- **Transformations** (`select`, `filter`, `join`, `groupBy`, `withColumn`) build a logical plan and return a new DataFrame. Nothing runs yet.
- **Actions** (`count`, `collect`, `show`, `write`, `take`) trigger execution.

**Lazy evaluation** lets Spark see the whole plan before running it, so Catalyst can optimise it (predicate pushdown, column pruning, join reordering) and pipeline narrow operations into one stage.
""",
    },
    {
        "level": "easy",
        "q": "Narrow vs wide transformations?",
        "a": """
- **Narrow**: each output partition depends on **one** input partition: `map`, `filter`, `select`, `withColumn`, `union`. No data movement.
- **Wide**: an output partition needs data from **many** input partitions, which causes a **shuffle**: `groupBy`, `join` (non-broadcast), `distinct`, `orderBy`, `repartition`.

Shuffles write data to disk and send it over the network, so they are the main cost in most Spark jobs. A new **stage** starts at every shuffle.
""",
    },
    {
        "level": "medium",
        "q": "repartition() vs coalesce()?",
        "a": """
- `repartition(n)` or `repartition("col")`: **full shuffle**, can increase or decrease partitions, gives evenly sized partitions, can partition by column.
- `coalesce(n)`: **no full shuffle**, only **reduces** partitions by merging existing ones. Cheaper, but partitions can end up uneven, and it can reduce parallelism of the *whole* stage before it.

Typical use: `coalesce` to write fewer output files after a filter; `repartition` before an expensive operation that needs balanced partitions, or `repartition("date")` before `partitionBy("date")` writes to avoid many small files.
""",
    },
    {
        "level": "medium",
        "q": "What is a broadcast join and when does Spark use it?",
        "a": """
In a **broadcast hash join** the small table is sent to **every executor**, so the big table doesn't need to be shuffled.

- Spark picks it automatically when one side is smaller than `spark.sql.autoBroadcastJoinThreshold` (default 10 MB; AQE can also convert joins at runtime).
- Force it with a hint: `big.join(F.broadcast(small), "id")` or `/*+ BROADCAST(s) */`.
- Don't broadcast large tables: the driver collects it first, which can cause driver OOM or timeouts.
- Not possible for the preserved side of an outer join (e.g. you can't broadcast the left side of a left join).
""",
    },
    {
        "level": "medium",
        "q": "Which join strategies does Spark have?",
        "a": """
1. **Broadcast hash join** – small side broadcast; fastest; equi-joins.
2. **Shuffle hash join** – both sides shuffled by key, hash table built on the smaller side per partition.
3. **Sort-merge join** – default for large equi-joins: shuffle both sides, sort, then merge. Robust and can spill to disk.
4. **Broadcast nested loop join** – non-equi joins with a small side (e.g. `a.x BETWEEN b.lo AND b.hi`).
5. **Cartesian product** – cross join of two large sides; avoid.

Check which one ran in `df.explain()` or the SQL tab of the Spark UI.
""",
    },
    {
        "level": "medium",
        "q": "What is Adaptive Query Execution (AQE)?",
        "a": """
AQE re-optimises the plan **at runtime** using real statistics from finished stages (enabled by default since Spark 3.2):

- **Coalescing shuffle partitions**: merges many small post-shuffle partitions, so tuning `spark.sql.shuffle.partitions` matters less.
- **Switching join strategy**: turns a sort-merge join into a broadcast join if one side turns out to be small.
- **Skew join optimisation**: splits oversized partitions into smaller tasks (`spark.sql.adaptive.skewJoin.enabled`).

It works for queries with shuffles; it can't fix everything (e.g. skew in a `groupBy` on one hot key, or Python UDF slowness).
""",
    },
    {
        "level": "hard",
        "q": "What is data skew and how do you fix it?",
        "a": """
**Skew**: a few keys have far more rows than others, so one or two tasks run much longer (or OOM) while the rest finish quickly. In the Spark UI you see one task with a huge duration / shuffle read compared with the median.

Fixes, roughly in order:
1. **AQE skew join** (on by default in recent runtimes); tune `skewedPartitionFactor` / threshold.
2. **Broadcast** the smaller side if it fits.
3. **Filter out or handle separately** problem keys (e.g. NULL or a dummy "UNKNOWN" key) and union the results.
4. **Salting**: add a random suffix 0..N-1 to the skewed side's key and replicate the other side N times, join, then aggregate back.
5. For aggregations: **two-phase aggregation** (aggregate on key+salt, then on key).
6. Fix the data model upstream (e.g. avoid joining on a low-cardinality column).
""",
    },
    {
        "level": "hard",
        "q": "Show how salting works for a skewed join.",
        "a": """
```python
N = 8
# big side: add random salt 0..N-1
big_s = big.withColumn("salt", (F.rand() * N).cast("int"))
# small side: replicate each row N times, once per salt value
small_s = small.withColumn("salt", F.explode(F.array([F.lit(i) for i in range(N)])))
joined = big_s.join(small_s, ["key", "salt"]).drop("salt")
```

Each hot key is now spread over N partitions. The cost is N× more rows on the small side, so salt only the hot keys if possible (e.g. `when(key.isin(hot_keys), rand_salt).otherwise(0)`).
""",
    },
    {
        "level": "medium",
        "q": "cache() vs persist(); when should you cache?",
        "a": """
- `cache()` = `persist()` with the default level (`MEMORY_AND_DISK` for DataFrames).
- `persist(StorageLevel.X)` lets you choose: `MEMORY_ONLY`, `DISK_ONLY`, `MEMORY_AND_DISK_SER`, etc.
- Caching is **lazy**: it happens on the next action.

Cache when a DataFrame is **reused several times** and is expensive to recompute (e.g. used by multiple writes or iterative logic). Don't cache everything: it uses executor memory that joins and aggregations need. Call `unpersist()` when done.

On Databricks, the **disk cache** (formerly Delta cache) automatically caches remote Parquet/Delta files on local SSDs, which is separate from Spark caching.
""",
    },
    {
        "level": "medium",
        "q": "How do you decide the number of shuffle partitions?",
        "a": """
`spark.sql.shuffle.partitions` (default 200) sets the partition count after a shuffle.

- Aim for roughly **100–200 MB per partition** after shuffle, and at least 2–3× the total number of cores.
- Too few → huge tasks, spills, OOM. Too many → scheduling overhead and tiny output files.
- With **AQE** on, set a high-enough starting value (or `auto` on Databricks) and let AQE coalesce.
- For tiny test data, set it low (e.g. 2–8) to make local runs fast.
""",
    },
    {
        "level": "medium",
        "q": "Why are Python UDFs slow and what are the alternatives?",
        "a": """
A regular Python UDF sends each row from the JVM to a Python worker and back (serialisation per row), and Catalyst can't optimise inside it. Photon can't run it either.

Alternatives, best first:
1. **Built-in functions** (`pyspark.sql.functions`) – `when`, `regexp_extract`, `transform`, `filter`, `aggregate` on arrays, etc.
2. **SQL expressions** via `F.expr`.
3. **Pandas UDFs** (vectorised, Arrow-based) – process batches as pandas Series; much faster than row UDFs.
4. **`mapInPandas` / `applyInPandas`** for group-wise custom logic.
5. Scala/Java UDFs if you need JVM speed.
""",
    },
    {
        "level": "hard",
        "q": "How does Spark manage executor memory? What causes OOM?",
        "a": """
Executor JVM memory = reserved (300 MB) + **unified memory** (`spark.memory.fraction`, default 0.6 of the rest) shared between **execution** (shuffles, joins, sorts, aggregations) and **storage** (cache), + user memory. Off-heap/overhead memory (`spark.executor.memoryOverhead`) covers Python workers, Arrow buffers and native memory.

Common OOM causes:
- **Driver**: `collect()`/`toPandas()` on large data, broadcasting a big table, very large query plans (thousands of columns or loops building plans).
- **Executor**: skewed partitions, too few shuffle partitions, exploding arrays, wide rows, big Python UDF/pandas batches, `container killed by YARN/exceeding memory overhead` → raise overhead.

Fix by reducing per-task data (more partitions, salting), avoiding collects, using bigger or memory-optimised nodes only after fixing the data shape.
""",
    },
    {
        "level": "medium",
        "q": "What do you look at in the Spark UI to debug a slow job?",
        "a": """
1. **Jobs / Stages tab**: which stage takes the time; number of tasks.
2. **Task metrics** of that stage: compare **max vs median** duration and shuffle read size → skew. Look at **spill (memory/disk)** → not enough memory per task. **GC time** high → memory pressure.
3. **SQL / DataFrame tab**: the physical plan with row counts per operator: join type chosen, rows exploding after a join, files and bytes scanned (was partition pruning / data skipping applied?).
4. **Executors tab**: failed tasks, lost executors, uneven input.
5. **Environment** tab: confirm effective configs.
""",
    },
    {
        "level": "medium",
        "q": "What is predicate pushdown, partition pruning and column pruning?",
        "a": """
- **Column pruning**: only the selected columns are read (big win with columnar formats like Parquet/Delta).
- **Predicate pushdown**: filters are pushed to the data source so it can skip row groups using min/max statistics.
- **Partition pruning**: filters on partition columns skip entire folders. **Dynamic partition pruning** does this at runtime using the result of a join with a filtered dimension table.
- **Delta data skipping**: uses per-file min/max stats in the Delta log (improved by liquid clustering / Z-ordering).

They break when you wrap the column in a function or cast it (e.g. `WHERE CAST(date_col AS STRING) = '...'`), so filter on the raw column.
""",
    },
    {
        "level": "easy",
        "q": "RDD vs DataFrame vs Dataset?",
        "a": """
- **RDD**: low-level distributed collection of objects; no schema; no Catalyst optimisation. Rarely needed now.
- **DataFrame**: distributed table with a schema; optimised by **Catalyst** and **Tungsten**; available in Python, Scala, SQL, R.
- **Dataset**: typed DataFrame (Scala/Java only); compile-time type safety.

In PySpark you work with DataFrames. Use RDDs only for very custom low-level processing.
""",
    },
    {
        "level": "medium",
        "q": "What does the Catalyst optimizer do?",
        "a": """
Catalyst turns your query into an efficient execution plan in phases:

1. **Analysis**: resolves column and table names using the catalog → *resolved logical plan* (errors like `UNRESOLVED_COLUMN` come from here).
2. **Logical optimisation**: rule-based rewrites like predicate pushdown, constant folding, column pruning, combining filters.
3. **Physical planning**: generates physical plans and picks one with a cost model (e.g. which join strategy).
4. **Code generation** (Tungsten whole-stage codegen): compiles parts of the plan into Java bytecode.

Use `df.explain("formatted")` to see the plans.
""",
    },
    {
        "level": "medium",
        "q": "groupByKey vs reduceByKey (RDD) – and the DataFrame equivalent?",
        "a": """
- `groupByKey` shuffles **all values** for each key, then you aggregate → heavy shuffle, risk of OOM.
- `reduceByKey` does a **map-side combine** first (partial aggregation per partition), so much less data is shuffled.

In DataFrames, `groupBy().agg()` already does partial (map-side) aggregation automatically. The risk returns with `collect_list` on a hot key, since every value must still end up in one place.
""",
    },
    {
        "level": "hard",
        "q": "How do you handle the small files problem?",
        "a": """
**Symptoms**: thousands of tiny files → slow listing, slow reads, high metadata overhead, many tasks.

**Causes**: streaming micro-batches, over-partitioning (`partitionBy` on high-cardinality columns), too many shuffle partitions at write, frequent small appends.

**Fixes**:
- Delta: `OPTIMIZE table` (bin-packing), **auto optimize** (`delta.autoOptimize.optimizeWrite`, `autoCompact`), **predictive optimization** for managed tables.
- Use **liquid clustering** instead of over-partitioning.
- `repartition` / `coalesce` before writing; AQE to coalesce partitions.
- Batch streaming writes with a longer trigger interval or `availableNow`.
- Then `VACUUM` to delete the old small files after the retention period.
""",
    },
    {
        "level": "medium",
        "q": "What is the difference between client and cluster deploy mode, and what does collect() do to the driver?",
        "a": """
- **Client mode**: the driver runs where you submitted (e.g. your notebook/edge node).
- **Cluster mode**: the driver runs inside the cluster.
(On Databricks the driver is always a node of the cluster.)

`collect()` brings **all rows to the driver** as Python objects. With large data it causes driver OOM or very slow jobs. Use `take(n)`, `limit(n).toPandas()`, `display()`, write the result to a table, or aggregate first.
""",
    },
    {
        "level": "hard",
        "q": "What changed in Spark 4.0 that a data engineer should know?",
        "a": """
Spark 4.0 (released 2025) highlights:

- **ANSI SQL mode on by default**: invalid casts, overflow and division by zero now **raise errors** instead of returning NULL. Legacy jobs can break; `try_cast`, `try_divide` help.
- **VARIANT** data type for semi-structured JSON.
- **SQL scripting** and pipe syntax (`|>`) in SQL; session variables.
- **Spark Connect** maturity (thin clients) and Python data source API.
- Python 3.9+ / Java 17+ requirements; Scala 2.13.

Databricks Runtime versions 17+ are based on Spark 4. Interviewers mainly expect awareness of ANSI mode behaviour changes.
""",
    },
    {
        "level": "medium",
        "q": "How many partitions does Spark create when reading files?",
        "a": """
For file sources, Spark splits input into partitions of up to `spark.sql.files.maxPartitionBytes` (default **128 MB**), also considering `openCostInBytes` and the default parallelism. A 1 GB splittable Parquet file → about 8 partitions; many small files can be packed together into one partition.

Non-splittable compressed files (e.g. a single `.csv.gz`) are read by **one task**, which is a common cause of slow ingestion: decompress, use splittable formats, or repartition right after reading.
""",
    },
]
