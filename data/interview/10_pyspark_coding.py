TOPIC = "PySpark coding"

ITEMS = [
    {
        "level": "easy",
        "q": "How do you read a CSV with a defined schema and write it as a Delta table?",
        "a": """
```python
from pyspark.sql import types as T

schema = T.StructType([
    T.StructField("order_id", T.IntegerType(), False),
    T.StructField("customer_id", T.IntegerType(), True),
    T.StructField("order_ts", T.TimestampType(), True),
    T.StructField("amount", T.DecimalType(18, 2), True),
])

df = (spark.read.format("csv")
      .option("header", "true")
      .option("mode", "PERMISSIVE")
      .schema(schema)
      .load("/Volumes/main/raw/files/orders/"))

df.write.format("delta").mode("append").saveAsTable("main.bronze.orders")
```
Avoid `inferSchema` in production: it's slow (extra pass) and can guess wrong types.
""",
    },
    {
        "level": "easy",
        "q": "select vs withColumn; why avoid many chained withColumn calls?",
        "a": """
Each `withColumn` adds a projection to the plan. Chaining hundreds (e.g. in a loop) makes plans huge → slow analysis and even driver OOM / `StackOverflowError`.

Better:
```python
df = df.select("*", *[F.col(c).cast("double").alias(f"{c}_d") for c in cols])
# or Spark 3.3+
df = df.withColumns({f"{c}_d": F.col(c).cast("double") for c in cols})
```
""",
    },
    {
        "level": "medium",
        "q": "How do you flatten nested JSON (structs and arrays) in PySpark?",
        "a": """
```python
df = spark.read.json(path)
flat = (df
  .select("order_id",
          F.col("customer.id").alias("customer_id"),        # struct field
          F.col("customer.address.city").alias("city"),
          F.explode_outer("items").alias("item"))           # array → rows (keeps empty arrays)
  .select("*", "item.sku", "item.qty").drop("item"))
```
- `explode` drops rows with null/empty arrays; `explode_outer` keeps them.
- `posexplode` also gives the index.
- `from_json(col, schema)` parses JSON strings stored in a column; `schema_of_json` helps derive the schema.
- For generic flattening, loop over `df.schema` and expand StructType fields recursively.
""",
    },
    {
        "level": "medium",
        "q": "How do you handle NULLs in PySpark (fillna, dropna, coalesce)?",
        "a": """
```python
df.na.fill({"amount": 0, "city": "Unknown"})          # per-column defaults
df.na.drop(subset=["customer_id"])                   # drop rows with null key
df.na.drop(how="all")                                # only rows where all columns are null
df.withColumn("phone", F.coalesce("mobile", "landline", F.lit("n/a")))
df.filter(F.col("x").isNull())                       # never use == None
F.col("a").eqNullSafe(F.col("b"))                    # null-safe equality
```
Remember: aggregates like `avg` ignore NULLs, `count("col")` skips NULLs but `count("*")` doesn't.
""",
    },
    {
        "level": "medium",
        "q": "Write PySpark to get the latest record per key.",
        "a": """
```python
from pyspark.sql import Window, functions as F

w = Window.partitionBy("customer_id").orderBy(F.col("updated_at").desc(), F.col("ingest_ts").desc())
latest = (df.withColumn("rn", F.row_number().over(w))
            .filter("rn = 1")
            .drop("rn"))
```
Add a tie-breaker column in the ordering so the result is deterministic. `dropDuplicates(["customer_id"])` is **not** a replacement: it keeps an arbitrary row.
""",
    },
    {
        "level": "medium",
        "q": "How do you upsert into Delta from PySpark?",
        "a": """
```python
from delta.tables import DeltaTable

target = DeltaTable.forName(spark, "main.silver.customers")
(target.alias("t")
   .merge(updates.alias("s"), "t.customer_id = s.customer_id")
   .whenMatchedUpdateAll(condition="s.updated_at > t.updated_at")
   .whenNotMatchedInsertAll()
   .execute())
```
For streaming, call this inside `foreachBatch(lambda batch_df, batch_id: ...)`, deduplicating each micro-batch first.
""",
    },
    {
        "level": "medium",
        "q": "What is foreachBatch and when do you use it?",
        "a": """
`foreachBatch` lets you run **arbitrary batch code** on each micro-batch of a stream:

```python
def upsert(batch_df, batch_id):
    batch_df = batch_df.dropDuplicates(["id"])
    (DeltaTable.forName(spark, "silver.t").alias("t")
       .merge(batch_df.alias("s"), "t.id = s.id")
       .whenMatchedUpdateAll().whenNotMatchedInsertAll().execute())

(spark.readStream.table("bronze.t")
   .writeStream.foreachBatch(upsert)
   .option("checkpointLocation", "/chk/silver_t")
   .trigger(availableNow=True).start())
```
Uses: MERGE into Delta, writing to multiple sinks, writing to sinks without streaming support (JDBC). It's at-least-once, so make the logic **idempotent** (MERGE, or Delta `txnAppId`/`txnVersion`).
""",
    },
    {
        "level": "easy",
        "q": "How do you add a column with the current date and the source file name?",
        "a": """
```python
df = (df.withColumn("load_date", F.current_date())
        .withColumn("ingest_ts", F.current_timestamp())
        .withColumn("source_file", F.col("_metadata.file_path")))   # file metadata column
```
`input_file_name()` is the older function (not supported on Unity Catalog shared/standard access mode); prefer the `_metadata` column (`file_path`, `file_name`, `file_size`, `file_modification_time`).
""",
    },
    {
        "level": "medium",
        "q": "How do you write a Pandas UDF?",
        "a": """
```python
import pandas as pd
from pyspark.sql.functions import pandas_udf

@pandas_udf("double")
def to_usd(amount: pd.Series, rate: pd.Series) -> pd.Series:
    return amount * rate

df.withColumn("amount_usd", to_usd("amount", "fx_rate"))
```
It processes **batches** as pandas Series using Arrow, so it's much faster than a row-by-row Python UDF. Still prefer built-in functions when they can do the job.
""",
    },
    {
        "level": "medium",
        "q": "How do you pivot and unpivot in PySpark?",
        "a": """
```python
# pivot: one row per student, one column per subject
wide = scores.groupBy("student").pivot("subject", ["Math", "Science"]).agg(F.max("score"))

# unpivot (Spark 3.4+)
long = wide.unpivot("student", ["Math", "Science"], "subject", "score")

# unpivot (older): stack
long = wide.select("student", F.expr("stack(2, 'Math', Math, 'Science', Science) as (subject, score)"))
```
Pass the pivot values explicitly; otherwise Spark runs an extra job to find distinct values.
""",
    },
    {
        "level": "medium",
        "q": "How do you read from and write to a SQL database (JDBC) efficiently?",
        "a": """
```python
df = (spark.read.format("jdbc")
      .option("url", jdbc_url)
      .option("dbtable", "(SELECT * FROM sales.orders WHERE order_date >= '2024-01-01') q")
      .option("user", user).option("password", dbutils.secrets.get("kv", "sql-pwd"))
      .option("partitionColumn", "order_id")       # parallel reads
      .option("lowerBound", 1).option("upperBound", 50_000_000)
      .option("numPartitions", 16)
      .option("fetchsize", 10000)
      .load())

(df.write.format("jdbc").option("url", jdbc_url).option("dbtable", "dbo.target")
   .option("batchsize", 10000).mode("append").save())
```
Without `partitionColumn` the read uses **one connection** (slow). Don't overload the source with too many partitions. Push filters into the query. On Databricks you can also use **Lakehouse Federation** to query SQL Server without copying.
""",
    },
    {
        "level": "easy",
        "q": "How do you write a DataFrame partitioned by a column, and what is dynamic partition overwrite?",
        "a": """
```python
(df.write.format("delta")
   .partitionBy("country")
   .mode("overwrite")
   .option("replaceWhere", "country = 'IN'")     # Delta: replace only matching data
   .saveAsTable("silver.sales"))
```
With `spark.sql.sources.partitionOverwriteMode = dynamic` (or `.option("partitionOverwriteMode", "dynamic")`), `overwrite` replaces only the partitions present in the DataFrame instead of the whole table. `replaceWhere` is more explicit and safer on Delta.
""",
    },
    {
        "level": "hard",
        "q": "How do you compare two DataFrames to find differences (data validation)?",
        "a": """
```python
key = ["id"]
cols = [c for c in source.columns if c not in key]

only_src = source.join(target, key, "left_anti")
only_tgt = target.join(source, key, "left_anti")

s, t = source.alias("s"), target.alias("t")
diff_cond = " OR ".join([f"NOT (s.{c} <=> t.{c})" for c in cols])
changed = s.join(t, key).filter(diff_cond)

# quick checks
source.exceptAll(target).count(), target.exceptAll(source).count()
```
Also compare counts and aggregates (sum of amounts per day) for large tables; hash rows (`sha2(concat_ws('|', *cols), 256)`) for faster comparison.
""",
    },
    {
        "level": "medium",
        "q": "What does explain() show and how do you read it?",
        "a": """
`df.explain(mode="formatted")` prints the **physical plan** (and with `extended`, the parsed/analysed/optimised logical plans).

Things to look for:
- `BroadcastHashJoin` vs `SortMergeJoin`.
- `Exchange` nodes = **shuffles** (hashpartitioning, rangepartitioning).
- `PushedFilters` / `PartitionFilters` in the scan → pushdown/pruning works.
- `ReadSchema` → only needed columns read.
- `AdaptiveSparkPlan isFinalPlan=false` → AQE will change it at runtime; check the final plan in the Spark UI.
""",
    },
]
