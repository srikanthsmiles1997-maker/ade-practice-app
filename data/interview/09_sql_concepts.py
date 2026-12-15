TOPIC = "SQL concepts"

ITEMS = [
    {
        "level": "easy",
        "q": "What is the logical order of execution of a SQL query?",
        "a": """
1. `FROM` / `JOIN` (incl. `ON`)
2. `WHERE`
3. `GROUP BY`
4. `HAVING`
5. Window functions
6. `SELECT` (expressions, aliases)
7. `DISTINCT`
8. `ORDER BY`
9. `LIMIT` / `OFFSET` / `TOP`

That's why you can't use a SELECT alias in WHERE, can't filter a window function in WHERE (use a subquery/CTE or `QUALIFY`), and can use aliases in ORDER BY.
""",
    },
    {
        "level": "easy",
        "q": "WHERE vs HAVING?",
        "a": """
- `WHERE` filters **rows before grouping**; can't use aggregates.
- `HAVING` filters **groups after aggregation**; can use aggregates.

```sql
SELECT dept, AVG(salary) FROM emp
WHERE hire_date >= '2020-01-01'      -- row filter
GROUP BY dept
HAVING AVG(salary) > 80000;          -- group filter
```
Filtering early with WHERE is also cheaper.
""",
    },
    {
        "level": "easy",
        "q": "ROW_NUMBER vs RANK vs DENSE_RANK?",
        "a": """
For salaries 100, 90, 90, 80 ordered descending:

| salary | ROW_NUMBER | RANK | DENSE_RANK |
|---|---|---|---|
| 100 | 1 | 1 | 1 |
| 90 | 2 | 2 | 2 |
| 90 | 3 | 2 | 2 |
| 80 | 4 | 4 | 3 |

- ROW_NUMBER: unique, arbitrary order between ties (add a tie-breaker column!). Use for dedupe/latest-record.
- RANK: ties share rank, gaps after ties.
- DENSE_RANK: ties share rank, no gaps. Use for "Nth highest".
""",
    },
    {
        "level": "easy",
        "q": "What are the types of joins? What happens with NULL keys?",
        "a": """
- **INNER**: matching rows only.
- **LEFT / RIGHT OUTER**: all rows from one side + matches (NULLs where none).
- **FULL OUTER**: all rows from both sides.
- **CROSS**: every combination (cartesian product).
- **SEMI** (`EXISTS`, `left_semi`): rows from left that have a match, without right columns, no duplication.
- **ANTI** (`NOT EXISTS`, `left_anti`): rows from left with **no** match.
- **SELF** join: a table joined to itself.

`NULL = NULL` is not true, so NULL keys **never match** in a normal join. Use `IS NOT DISTINCT FROM` / `<=>` (Spark) for null-safe equality if needed.
""",
    },
    {
        "level": "medium",
        "q": "Why can NOT IN return no rows? NOT IN vs NOT EXISTS?",
        "a": """
`x NOT IN (1, 2, NULL)` means `x <> 1 AND x <> 2 AND x <> NULL`. The last comparison is **UNKNOWN**, so the whole condition is never TRUE → **no rows returned** if the subquery contains any NULL.

`NOT EXISTS (SELECT 1 FROM b WHERE b.id = a.id)` handles NULLs as expected. Prefer **NOT EXISTS** or a LEFT ANTI JOIN, or filter NULLs inside the subquery.
""",
    },
    {
        "level": "medium",
        "q": "UNION vs UNION ALL; INTERSECT and EXCEPT?",
        "a": """
- `UNION` removes duplicates (needs a sort/hash → slower).
- `UNION ALL` keeps all rows (faster). Use it unless you need dedup.
- `INTERSECT`: rows present in both.
- `EXCEPT` (`MINUS` in Oracle): rows in the first query not in the second; handy for comparing two tables during migration testing.

Columns are matched **by position**, not by name (in Spark, use `unionByName` to match by name).
""",
    },
    {
        "level": "medium",
        "q": "What is a CTE and when would you use a temp table or view instead?",
        "a": """
A **CTE** (`WITH name AS (...)`) is a named subquery for one statement: improves readability, lets you reference the same subquery more than once, enables recursion (in engines that support recursive CTEs).

- In Spark a CTE is generally **inlined** (not materialised), so referencing it twice may compute it twice.
- **Temp view** (`createOrReplaceTempView`): reusable within the session, also not materialised.
- **Temp/staging table** or `cache()`: when the intermediate result is expensive and reused many times, or you need to inspect it.
""",
    },
    {
        "level": "medium",
        "q": "Explain window frames: ROWS vs RANGE.",
        "a": """
`SUM(x) OVER (PARTITION BY p ORDER BY d ROWS BETWEEN 2 PRECEDING AND CURRENT ROW)`

- **ROWS** counts physical rows (current + 2 rows before).
- **RANGE** uses the ORDER BY **value**: rows whose value is within the range; ties (same `d`) are included together.
- Default frame when ORDER BY is present: `RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW`, so for duplicate order values a "running total" jumps by all tied rows at once. Specify `ROWS` explicitly for a true row-by-row running total.
- `LAST_VALUE` with the default frame returns the current row; use `ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING`.
""",
    },
    {
        "level": "easy",
        "q": "DELETE vs TRUNCATE vs DROP?",
        "a": """
- `DELETE FROM t WHERE ...`: removes selected rows; logged; can filter; (in Delta creates a new version).
- `TRUNCATE TABLE t`: removes **all rows** quickly; keeps the table structure.
- `DROP TABLE t`: removes the table definition (and data for managed tables).
""",
    },
    {
        "level": "medium",
        "q": "What are indexes and how do they relate to a data lake?",
        "a": """
In OLTP databases, **B-tree indexes** speed up lookups; **clustered** index = table sorted by the key (one per table); **non-clustered** = separate structure pointing to rows. **Columnstore** indexes store columns compressed for analytics.

In a data lake there are no traditional indexes; the equivalents are:
- File-level **min/max statistics** + data skipping (Delta),
- **Clustering** (liquid clustering, Z-order) to make skipping effective,
- **Partitioning**,
- **Bloom filter** indexes (Databricks) for point lookups on high-cardinality columns.
""",
    },
    {
        "level": "medium",
        "q": "Normalization vs denormalization?",
        "a": """
- **Normalization** (1NF, 2NF, 3NF): split data to remove redundancy and update anomalies. Good for **OLTP** (many small writes).
  - 1NF: atomic values, no repeating groups. 2NF: no partial dependency on part of a composite key. 3NF: no transitive dependency (non-key → non-key).
- **Denormalization**: duplicate data to reduce joins. Good for **OLAP**/analytics reads (star schemas, wide gold tables).
""",
    },
    {
        "level": "medium",
        "q": "OLTP vs OLAP?",
        "a": """
| | OLTP | OLAP |
|---|---|---|
| Purpose | Run the business (orders, payments) | Analyse the business |
| Queries | Many small reads/writes by key | Few large scans and aggregations |
| Model | Normalised | Star/snowflake, denormalised |
| Storage | Row-oriented | Columnar |
| Examples | Azure SQL DB, Cosmos DB | Databricks SQL, Synapse, Fabric Warehouse |
""",
    },
    {
        "level": "hard",
        "q": "How do you find duplicates and delete them while keeping one row (SQL)?",
        "a": """
**Find**:
```sql
SELECT email, COUNT(*) FROM users GROUP BY email HAVING COUNT(*) > 1;
```

**Keep the latest** (Delta / Spark SQL):
```sql
CREATE OR REPLACE TABLE users AS
SELECT * EXCEPT (rn) FROM (
  SELECT *, ROW_NUMBER() OVER (PARTITION BY email ORDER BY updated_at DESC) AS rn FROM users
) WHERE rn = 1;
```

**SQL Server style** (delete through a CTE):
```sql
WITH d AS (SELECT *, ROW_NUMBER() OVER (PARTITION BY email ORDER BY updated_at DESC) rn FROM users)
DELETE FROM d WHERE rn > 1;
```
""",
    },
]
