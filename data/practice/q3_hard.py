# Hard practice questions: gaps & islands, sessionization, SCD2, CDC, intervals, cohorts.

LOGINS = {
    "columns": [("user_id", "INT"), ("login_date", "DATE")],
    "rows": [
        [1, "2024-03-01"], [1, "2024-03-02"], [1, "2024-03-03"], [1, "2024-03-05"], [1, "2024-03-06"],
        [2, "2024-03-01"], [2, "2024-03-03"], [2, "2024-03-04"], [2, "2024-03-05"], [2, "2024-03-06"],
        [3, "2024-03-10"], [3, "2024-03-10"], [3, "2024-03-11"],
        [4, "2024-03-02"],
    ],
}

CLICKS = {
    "columns": [("user_id", "INT"), ("event_time", "TIMESTAMP"), ("page", "STRING")],
    "rows": [
        [1, "2024-06-01 09:00:00", "home"], [1, "2024-06-01 09:10:00", "search"], [1, "2024-06-01 09:35:00", "product"],
        [1, "2024-06-01 10:20:00", "home"], [1, "2024-06-01 10:25:00", "cart"],
        [2, "2024-06-01 11:00:00", "home"], [2, "2024-06-01 11:29:00", "product"], [2, "2024-06-01 12:00:00", "cart"],
        [3, "2024-06-01 08:00:00", "home"],
    ],
}

SNAPSHOTS = {
    "columns": [("customer_id", "INT"), ("city", "STRING"), ("snapshot_date", "DATE")],
    "rows": [
        [1, "Pune", "2024-01-01"], [1, "Pune", "2024-01-02"], [1, "Mumbai", "2024-01-03"], [1, "Mumbai", "2024-01-04"],
        [1, "Pune", "2024-01-05"],
        [2, "Delhi", "2024-01-01"], [2, "Delhi", "2024-01-02"], [2, "Delhi", "2024-01-03"], [2, "Delhi", "2024-01-04"],
        [2, "Delhi", "2024-01-05"],
        [3, "Goa", "2024-01-03"], [3, "Kochi", "2024-01-04"], [3, "Kochi", "2024-01-05"],
    ],
}

TXNS = {
    "columns": [("account_id", "INT"), ("txn_date", "DATE"), ("txn_type", "STRING"), ("amount", "DOUBLE")],
    "rows": [
        [1, "2024-02-01", "CREDIT", 1000.0], [1, "2024-02-03", "DEBIT", 300.0], [1, "2024-02-05", "DEBIT", 800.0],
        [1, "2024-02-07", "CREDIT", 500.0],
        [2, "2024-02-01", "CREDIT", 200.0], [2, "2024-02-02", "DEBIT", 50.0], [2, "2024-02-04", "DEBIT", 25.0],
        [3, "2024-02-02", "DEBIT", 100.0], [3, "2024-02-06", "CREDIT", 150.0],
    ],
}

QUESTIONS = [
    {
        "id": "h01", "level": "hard", "topic": "Gaps and islands", "title": "Longest login streak",
        "prompt": "For each user return `user_id` and `longest_streak`: the longest run of **consecutive calendar days** with a login. A user may log in more than once a day.",
        "tables": {"logins": LOGINS},
        "hints": ["Remove duplicate days first.",
                  "Trick: `login_date - ROW_NUMBER()` days is constant inside a streak. Use that as a group key.",
                  "DuckDB: `login_date - CAST(rn AS INTEGER)`. Spark: `DATE_SUB(login_date, rn)`.",
                  "Then count days per (user, group) and take MAX per user."],
        "solution_sql": """
            WITH d AS (SELECT DISTINCT user_id, login_date FROM logins),
            g AS (
                SELECT user_id, login_date,
                       login_date - CAST(ROW_NUMBER() OVER (PARTITION BY user_id ORDER BY login_date) AS INTEGER) AS grp
                FROM d
            ),
            s AS (SELECT user_id, grp, COUNT(*) AS len FROM g GROUP BY user_id, grp)
            SELECT user_id, MAX(len) AS longest_streak FROM s GROUP BY user_id
        """,
        "solution_sql_spark": """
            WITH d AS (SELECT DISTINCT user_id, login_date FROM logins),
            g AS (
                SELECT user_id, login_date,
                       DATE_SUB(login_date, CAST(ROW_NUMBER() OVER (PARTITION BY user_id ORDER BY login_date) AS INT)) AS grp
                FROM d
            ),
            s AS (SELECT user_id, grp, COUNT(*) AS len FROM g GROUP BY user_id, grp)
            SELECT user_id, MAX(len) AS longest_streak FROM s GROUP BY user_id
        """,
        "solution_pyspark": """
            w = Window.partitionBy("user_id").orderBy("login_date")
            result = (logins.dropDuplicates()
                      .withColumn("grp", F.date_sub("login_date", F.row_number().over(w)))
                      .groupBy("user_id", "grp").count()
                      .groupBy("user_id").agg(F.max("count").alias("longest_streak")))
        """,
        "explanation": "This 'gaps and islands' trick appears in many interviews: subtracting a row number from a sequence that increases by 1 gives the same value for every row in an unbroken run.",
    },
    {
        "id": "h02", "level": "hard", "topic": "Sessionization", "title": "Build sessions from clicks",
        "prompt": "A new session starts when a user has been inactive for **more than 30 minutes**. Return `user_id`, `session_no` (1, 2, … per user), `session_start`, `session_end` and `events`.",
        "tables": {"clicks": CLICKS},
        "hints": ["Use LAG(event_time) to get the previous click.",
                  "Flag a new session when there is no previous click or the gap > 30 minutes.",
                  "A running SUM of the flag gives the session number.",
                  "Gap in seconds: DuckDB `EPOCH(a) - EPOCH(b)`, Spark `UNIX_TIMESTAMP(a) - UNIX_TIMESTAMP(b)`."],
        "solution_sql": """
            WITH f AS (
                SELECT *, CASE WHEN LAG(event_time) OVER (PARTITION BY user_id ORDER BY event_time) IS NULL
                                 OR EPOCH(event_time) - EPOCH(LAG(event_time) OVER (PARTITION BY user_id ORDER BY event_time)) > 1800
                               THEN 1 ELSE 0 END AS new_session
                FROM clicks
            ),
            s AS (
                SELECT *, SUM(new_session) OVER (PARTITION BY user_id ORDER BY event_time
                                                 ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS session_no
                FROM f
            )
            SELECT user_id, session_no, MIN(event_time) AS session_start, MAX(event_time) AS session_end, COUNT(*) AS events
            FROM s GROUP BY user_id, session_no
        """,
        "solution_sql_spark": """
            WITH f AS (
                SELECT *, CASE WHEN LAG(event_time) OVER (PARTITION BY user_id ORDER BY event_time) IS NULL
                                 OR UNIX_TIMESTAMP(event_time) - UNIX_TIMESTAMP(LAG(event_time) OVER (PARTITION BY user_id ORDER BY event_time)) > 1800
                               THEN 1 ELSE 0 END AS new_session
                FROM clicks
            ),
            s AS (
                SELECT *, SUM(new_session) OVER (PARTITION BY user_id ORDER BY event_time
                                                 ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS session_no
                FROM f
            )
            SELECT user_id, session_no, MIN(event_time) AS session_start, MAX(event_time) AS session_end, COUNT(*) AS events
            FROM s GROUP BY user_id, session_no
        """,
        "solution_pyspark": """
            w = Window.partitionBy("user_id").orderBy("event_time")
            prev = F.lag("event_time").over(w)
            gap = F.unix_timestamp("event_time") - F.unix_timestamp(prev)
            s = (clicks.withColumn("new_session", F.when(prev.isNull() | (gap > 1800), 1).otherwise(0))
                 .withColumn("session_no", F.sum("new_session").over(w.rowsBetween(Window.unboundedPreceding, 0))))
            result = s.groupBy("user_id", "session_no").agg(
                F.min("event_time").alias("session_start"), F.max("event_time").alias("session_end"),
                F.count("*").alias("events"))
        """,
    },
    {
        "id": "h03", "level": "hard", "topic": "SCD Type 2", "title": "Build SCD2 history from daily snapshots",
        "prompt": "Turn daily snapshots into an SCD Type 2 dimension. Return `customer_id`, `city`, `valid_from`, `valid_to` (the day **before** the next version starts, NULL for the current version) and `is_current` (true/false). A customer who moves back to an earlier city gets a **new** version.",
        "tables": {"snapshots": SNAPSHOTS},
        "hints": ["Flag rows where city differs from the previous snapshot (LAG).",
                  "A running SUM of the flag gives a version number per customer.",
                  "Group by version: MIN(snapshot_date) = valid_from.",
                  "valid_to = LEAD(valid_from) minus 1 day. DuckDB: `LEAD(...) - 1`. Spark: `DATE_SUB(LEAD(...), 1)`."],
        "solution_sql": """
            WITH f AS (
                SELECT *, CASE WHEN city = LAG(city) OVER (PARTITION BY customer_id ORDER BY snapshot_date)
                               THEN 0 ELSE 1 END AS changed
                FROM snapshots
            ),
            v AS (
                SELECT *, SUM(changed) OVER (PARTITION BY customer_id ORDER BY snapshot_date
                                             ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS version
                FROM f
            ),
            g AS (
                SELECT customer_id, version, city, MIN(snapshot_date) AS valid_from
                FROM v GROUP BY customer_id, version, city
            )
            SELECT customer_id, city, valid_from,
                   LEAD(valid_from) OVER (PARTITION BY customer_id ORDER BY valid_from) - 1 AS valid_to,
                   LEAD(valid_from) OVER (PARTITION BY customer_id ORDER BY valid_from) IS NULL AS is_current
            FROM g
        """,
        "solution_sql_spark": """
            WITH f AS (
                SELECT *, CASE WHEN city = LAG(city) OVER (PARTITION BY customer_id ORDER BY snapshot_date)
                               THEN 0 ELSE 1 END AS changed
                FROM snapshots
            ),
            v AS (
                SELECT *, SUM(changed) OVER (PARTITION BY customer_id ORDER BY snapshot_date
                                             ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS version
                FROM f
            ),
            g AS (
                SELECT customer_id, version, city, MIN(snapshot_date) AS valid_from
                FROM v GROUP BY customer_id, version, city
            )
            SELECT customer_id, city, valid_from,
                   DATE_SUB(LEAD(valid_from) OVER (PARTITION BY customer_id ORDER BY valid_from), 1) AS valid_to,
                   LEAD(valid_from) OVER (PARTITION BY customer_id ORDER BY valid_from) IS NULL AS is_current
            FROM g
        """,
        "solution_pyspark": """
            w = Window.partitionBy("customer_id").orderBy("snapshot_date")
            v = (snapshots
                 .withColumn("changed", F.when(F.col("city") == F.lag("city").over(w), 0).otherwise(1))
                 .withColumn("version", F.sum("changed").over(w.rowsBetween(Window.unboundedPreceding, 0))))
            g = v.groupBy("customer_id", "version", "city").agg(F.min("snapshot_date").alias("valid_from"))
            w2 = Window.partitionBy("customer_id").orderBy("valid_from")
            nxt = F.lead("valid_from").over(w2)
            result = g.select("customer_id", "city", "valid_from",
                              F.date_sub(nxt, 1).alias("valid_to"), nxt.isNull().alias("is_current"))
        """,
        "explanation": "In Databricks you would usually load SCD2 incrementally with a Delta MERGE (expire the old row, insert the new one), but rebuilding from snapshots like this is a common interview exercise and a handy backfill technique.",
    },
    {
        "id": "h04", "level": "hard", "topic": "CDC / MERGE", "title": "Apply a CDC log to a table",
        "prompt": "`base` is yesterday's table. `changes` is a CDC feed with operation `I` (insert), `U` (update) or `D` (delete) and an increasing `seq`. Apply the **latest change per id** and return the final table: `id`, `name`, `amount`.",
        "tables": {
            "base": {"columns": [("id", "INT"), ("name", "STRING"), ("amount", "DOUBLE")],
                     "rows": [[1, "alpha", 10.0], [2, "beta", 20.0], [3, "gamma", 30.0], [4, "delta", 40.0]]},
            "changes": {"columns": [("id", "INT"), ("op", "STRING"), ("name", "STRING"), ("amount", "DOUBLE"), ("seq", "INT")],
                        "rows": [[2, "U", "beta", 25.0, 1], [3, "D", None, None, 2], [5, "I", "eps", 50.0, 3],
                                 [2, "U", "beta2", 27.0, 4], [5, "U", "epsilon", 55.0, 5], [6, "I", "zeta", 60.0, 6],
                                 [6, "D", None, None, 7]]},
        },
        "hints": ["Keep only the latest change per id: ROW_NUMBER() OVER (PARTITION BY id ORDER BY seq DESC) = 1.",
                  "Untouched base rows: base rows whose id is not in changes.",
                  "Changed rows: latest change where op <> 'D'.", "UNION ALL the two sets."],
        "solution_sql": """
            WITH latest AS (
                SELECT * FROM (
                    SELECT *, ROW_NUMBER() OVER (PARTITION BY id ORDER BY seq DESC) AS rn FROM changes
                ) t WHERE rn = 1
            )
            SELECT b.id, b.name, b.amount FROM base b
            WHERE NOT EXISTS (SELECT 1 FROM latest l WHERE l.id = b.id)
            UNION ALL
            SELECT id, name, amount FROM latest WHERE op <> 'D'
        """,
        "solution_pyspark": """
            w = Window.partitionBy("id").orderBy(F.desc("seq"))
            latest = changes.withColumn("rn", F.row_number().over(w)).filter("rn = 1")
            untouched = base.join(latest.select("id"), "id", "left_anti")
            result = untouched.select("id", "name", "amount").unionByName(
                latest.filter("op <> 'D'").select("id", "name", "amount"))
        """,
        "explanation": "On Delta Lake this is one `MERGE INTO target USING latest ON ... WHEN MATCHED AND op='D' THEN DELETE WHEN MATCHED THEN UPDATE ... WHEN NOT MATCHED AND op<>'D' THEN INSERT`. Deduplicating the source first is essential, otherwise MERGE fails with 'multiple source rows matched'.",
    },
    {
        "id": "h05", "level": "hard", "topic": "Intervals", "title": "Merge overlapping bookings",
        "prompt": "Merge overlapping or touching bookings per room. Return `room`, `start_hr`, `end_hr` for each merged block.",
        "tables": {"bookings": {
            "columns": [("room", "STRING"), ("start_hr", "INT"), ("end_hr", "INT")],
            "rows": [["A", 9, 10], ["A", 10, 12], ["A", 11, 13], ["A", 15, 16], ["A", 17, 18],
                     ["B", 8, 9], ["B", 12, 14], ["B", 13, 15], ["B", 9, 11]],
        }},
        "hints": ["Sort by start. A new block starts when start_hr > the MAX(end_hr) of all earlier rows.",
                  "MAX(end_hr) OVER (... ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING).",
                  "A running SUM of the 'new block' flag gives a block id; then MIN(start), MAX(end) per block."],
        "solution_sql": """
            WITH p AS (
                SELECT *, MAX(end_hr) OVER (PARTITION BY room ORDER BY start_hr, end_hr
                                            ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING) AS prev_end
                FROM bookings
            ),
            f AS (
                SELECT *, SUM(CASE WHEN prev_end IS NULL OR start_hr > prev_end THEN 1 ELSE 0 END)
                          OVER (PARTITION BY room ORDER BY start_hr, end_hr ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS blk
                FROM p
            )
            SELECT room, MIN(start_hr) AS start_hr, MAX(end_hr) AS end_hr FROM f GROUP BY room, blk
        """,
        "solution_pyspark": """
            w = Window.partitionBy("room").orderBy("start_hr", "end_hr")
            p = bookings.withColumn("prev_end", F.max("end_hr").over(w.rowsBetween(Window.unboundedPreceding, -1)))
            f = p.withColumn("blk", F.sum(F.when(F.col("prev_end").isNull() | (F.col("start_hr") > F.col("prev_end")), 1).otherwise(0))
                             .over(w.rowsBetween(Window.unboundedPreceding, 0)))
            result = f.groupBy("room", "blk").agg(F.min("start_hr").alias("start_hr"), F.max("end_hr").alias("end_hr")).drop("blk")
        """,
    },
    {
        "id": "h06", "level": "hard", "topic": "Funnels", "title": "Checkout funnel conversion",
        "prompt": "Steps are `view` → `cart` → `purchase`. A user counts at a step only if they also did **every earlier step** (any time). Return `step`, `users` and `conv_pct` (users / users at previous step × 100, rounded to 2; NULL for view), ordered by funnel position.",
        "tables": {"events": {
            "columns": [("user_id", "INT"), ("event", "STRING")],
            "rows": [[1, "view"], [1, "cart"], [1, "purchase"], [2, "view"], [2, "cart"], [3, "view"],
                     [4, "cart"], [4, "purchase"], [5, "view"], [5, "view"], [5, "cart"], [6, "view"], [6, "purchase"],
                     [7, "view"], [7, "cart"], [7, "purchase"]],
        }},
        "ordered": True,
        "hints": ["Build one row per user with flags: did_view, did_cart, did_purchase (MAX(CASE ...)).",
                  "cart users = did_view AND did_cart; purchase users = all three.",
                  "Union the three counts with a step order column, then LAG for conversion."],
        "solution_sql": """
            WITH u AS (
                SELECT user_id,
                       MAX(CASE WHEN event = 'view' THEN 1 ELSE 0 END) AS v,
                       MAX(CASE WHEN event = 'cart' THEN 1 ELSE 0 END) AS c,
                       MAX(CASE WHEN event = 'purchase' THEN 1 ELSE 0 END) AS p
                FROM events GROUP BY user_id
            ),
            s AS (
                SELECT 1 AS pos, 'view' AS step, SUM(v) AS users FROM u
                UNION ALL SELECT 2, 'cart', SUM(v * c) FROM u
                UNION ALL SELECT 3, 'purchase', SUM(v * c * p) FROM u
            )
            SELECT step, users, ROUND(users * 100.0 / LAG(users) OVER (ORDER BY pos), 2) AS conv_pct
            FROM s ORDER BY pos
        """,
        "solution_pyspark": """
            u = events.groupBy("user_id").agg(
                F.max(F.when(F.col("event") == "view", 1).otherwise(0)).alias("v"),
                F.max(F.when(F.col("event") == "cart", 1).otherwise(0)).alias("c"),
                F.max(F.when(F.col("event") == "purchase", 1).otherwise(0)).alias("p"))
            r = u.agg(F.sum("v").alias("view"), F.sum(F.col("v") * F.col("c")).alias("cart"),
                      F.sum(F.col("v") * F.col("c") * F.col("p")).alias("purchase")).first()
            s = spark.createDataFrame([(1, "view", r["view"]), (2, "cart", r["cart"]), (3, "purchase", r["purchase"])],
                                      "pos int, step string, users long")
            w = Window.orderBy("pos")
            result = (s.withColumn("conv_pct", F.round(F.col("users") * 100.0 / F.lag("users").over(w), 2))
                      .orderBy("pos").select("step", "users", "conv_pct"))
        """,
    },
    {
        "id": "h07", "level": "hard", "topic": "Cohorts", "title": "Monthly cohort retention",
        "prompt": "Cohort = month of a user's first order. Return `cohort_month` (first day of month), `month_offset` (0 = cohort month, 1 = next month …) and `active_users`: distinct users from the cohort ordering in that offset month.",
        "tables": {"orders": {
            "columns": [("user_id", "INT"), ("order_date", "DATE")],
            "rows": [[1, "2024-01-05"], [1, "2024-02-10"], [1, "2024-03-15"], [2, "2024-01-20"], [2, "2024-03-02"],
                     [3, "2024-02-01"], [3, "2024-02-20"], [3, "2024-03-11"], [4, "2024-02-14"], [5, "2024-03-30"],
                     [6, "2024-01-09"]],
        }},
        "hints": ["Month index trick: YEAR(d) * 12 + MONTH(d) turns dates into comparable month numbers.",
                  "First order month per user gives the cohort.", "offset = order month index - cohort month index.",
                  "First day of month: DuckDB `DATE_TRUNC('month', d)`; Spark `TRUNC(d, 'MM')`."],
        "solution_sql": """
            WITH o AS (SELECT user_id, order_date, YEAR(order_date) * 12 + MONTH(order_date) AS m FROM orders),
            c AS (SELECT user_id, MIN(m) AS cm, MIN(order_date) AS first_date FROM o GROUP BY user_id)
            SELECT CAST(DATE_TRUNC('month', c.first_date) AS DATE) AS cohort_month, o.m - c.cm AS month_offset,
                   COUNT(DISTINCT o.user_id) AS active_users
            FROM o JOIN c ON o.user_id = c.user_id
            GROUP BY 1, 2
        """,
        "solution_sql_spark": """
            WITH o AS (SELECT user_id, order_date, YEAR(order_date) * 12 + MONTH(order_date) AS m FROM orders),
            c AS (SELECT user_id, MIN(m) AS cm, MIN(order_date) AS first_date FROM o GROUP BY user_id)
            SELECT TRUNC(c.first_date, 'MM') AS cohort_month, o.m - c.cm AS month_offset,
                   COUNT(DISTINCT o.user_id) AS active_users
            FROM o JOIN c ON o.user_id = c.user_id
            GROUP BY 1, 2
        """,
        "solution_pyspark": """
            o = orders.withColumn("m", F.year("order_date") * 12 + F.month("order_date"))
            c = o.groupBy("user_id").agg(F.min("m").alias("cm"), F.trunc(F.min("order_date"), "MM").alias("cohort_month"))
            result = (o.join(c, "user_id")
                      .groupBy("cohort_month", (F.col("m") - F.col("cm")).alias("month_offset"))
                      .agg(F.countDistinct("user_id").alias("active_users")))
        """,
    },
    {
        "id": "h08", "level": "hard", "topic": "Intervals", "title": "Peak concurrent streams",
        "prompt": "Return a single value `peak`: the maximum number of streams running at the same time. A stream that ends at minute t is **not** concurrent with one that starts at t.",
        "tables": {"streams": {
            "columns": [("stream_id", "INT"), ("start_min", "INT"), ("end_min", "INT")],
            "rows": [[1, 0, 30], [2, 10, 20], [3, 15, 40], [4, 20, 25], [5, 30, 50], [6, 35, 45], [7, 40, 60]],
        }},
        "hints": ["Turn each stream into two events: (+1 at start) and (-1 at end).",
                  "Sort by time, and at equal times put the -1 first.", "The answer is MAX of the running SUM."],
        "solution_sql": """
            WITH e AS (
                SELECT start_min AS t, 1 AS delta FROM streams
                UNION ALL SELECT end_min, -1 FROM streams
            )
            SELECT MAX(running) AS peak FROM (
                SELECT SUM(delta) OVER (ORDER BY t, delta ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS running FROM e
            ) x
        """,
        "solution_pyspark": """
            e = (streams.select(F.col("start_min").alias("t"), F.lit(1).alias("delta"))
                 .union(streams.select(F.col("end_min").alias("t"), F.lit(-1).alias("delta"))))
            w = Window.orderBy("t", "delta").rowsBetween(Window.unboundedPreceding, 0)
            result = e.withColumn("running", F.sum("delta").over(w)).agg(F.max("running").alias("peak"))
        """,
    },
    {
        "id": "h09", "level": "hard", "topic": "Fraud detection", "title": "Same card, two cities, 10 minutes",
        "prompt": "Flag suspicious card use: two transactions on the **same card** in **different cities** within **10 minutes** of each other. Return each pair once as `card_id`, `first_txn`, `second_txn` (txn ids, earlier first).",
        "tables": {"card_txns": {
            "columns": [("txn_id", "INT"), ("card_id", "INT"), ("city", "STRING"), ("txn_time", "TIMESTAMP")],
            "rows": [[1, 100, "Pune", "2024-07-01 10:00:00"], [2, 100, "Delhi", "2024-07-01 10:07:00"],
                     [3, 100, "Delhi", "2024-07-01 10:30:00"], [4, 200, "Goa", "2024-07-01 12:00:00"],
                     [5, 200, "Goa", "2024-07-01 12:05:00"], [6, 300, "Agra", "2024-07-01 09:00:00"],
                     [7, 300, "Jaipur", "2024-07-01 09:11:00"], [8, 300, "Agra", "2024-07-01 09:20:00"]],
        }},
        "hints": ["Self-join on card_id with a.txn_time < b.txn_time and a.city <> b.city.",
                  "Time window: b.txn_time <= a.txn_time + INTERVAL 10 MINUTE.",
                  "Exactly 10 minutes counts as within."],
        "solution_sql": """
            SELECT a.card_id, a.txn_id AS first_txn, b.txn_id AS second_txn
            FROM card_txns a
            JOIN card_txns b
              ON a.card_id = b.card_id AND a.txn_time < b.txn_time
             AND b.txn_time <= a.txn_time + INTERVAL 10 MINUTE
             AND a.city <> b.city
        """,
        "solution_pyspark": """
            a, b = card_txns.alias("a"), card_txns.alias("b")
            cond = ((F.col("a.card_id") == F.col("b.card_id")) & (F.col("a.txn_time") < F.col("b.txn_time"))
                    & (F.col("b.txn_time") <= F.col("a.txn_time") + F.expr("INTERVAL 10 MINUTES"))
                    & (F.col("a.city") != F.col("b.city")))
            result = a.join(b, cond).select(F.col("a.card_id"), F.col("a.txn_id").alias("first_txn"),
                                            F.col("b.txn_id").alias("second_txn"))
        """,
    },
    {
        "id": "h10", "level": "hard", "topic": "Running totals", "title": "When did the account go negative?",
        "prompt": "Credits add and debits subtract. For each account that ever has a **negative running balance**, return `account_id` and `first_negative_date`.",
        "tables": {"txns": TXNS},
        "hints": ["Signed amount: CASE WHEN txn_type = 'DEBIT' THEN -amount ELSE amount END.",
                  "Running SUM per account ordered by date.", "MIN(txn_date) WHERE balance < 0."],
        "solution_sql": """
            WITH b AS (
                SELECT account_id, txn_date,
                       SUM(CASE WHEN txn_type = 'DEBIT' THEN -amount ELSE amount END)
                           OVER (PARTITION BY account_id ORDER BY txn_date ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS balance
                FROM txns
            )
            SELECT account_id, MIN(txn_date) AS first_negative_date FROM b WHERE balance < 0 GROUP BY account_id
        """,
        "solution_pyspark": """
            w = Window.partitionBy("account_id").orderBy("txn_date").rowsBetween(Window.unboundedPreceding, 0)
            signed = F.when(F.col("txn_type") == "DEBIT", -F.col("amount")).otherwise(F.col("amount"))
            result = (txns.withColumn("balance", F.sum(signed).over(w))
                      .filter("balance < 0")
                      .groupBy("account_id").agg(F.min("txn_date").alias("first_negative_date")))
        """,
    },
    {
        "id": "h11", "level": "hard", "topic": "Aggregation", "title": "Median salary per department",
        "prompt": "Return `dept` and `median_salary` for each department (for an even count, the average of the two middle values).",
        "tables": {"emp": {
            "columns": [("emp_id", "INT"), ("dept", "STRING"), ("salary", "INT")],
            "rows": [[1, "Eng", 100], [2, "Eng", 300], [3, "Eng", 200], [4, "Eng", 400], [5, "Ops", 50],
                     [6, "Ops", 70], [7, "Ops", 90], [8, "HR", 80]],
        }},
        "hints": ["DuckDB and Spark 3.4+ both have MEDIAN().",
                  "Without MEDIAN: number rows ascending and descending; the median rows satisfy ABS(asc - desc) <= 1.",
                  "PySpark: `F.median('salary')` (Spark 3.4+) or `F.percentile_approx` (approximate!)."],
        "solution_sql": "SELECT dept, MEDIAN(salary) AS median_salary FROM emp GROUP BY dept",
        "solution_pyspark": "result = emp.groupBy(\"dept\").agg(F.median(\"salary\").alias(\"median_salary\"))",
    },
    {
        "id": "h12", "level": "hard", "topic": "Calendar", "title": "Fill missing days with zero",
        "prompt": "`daily` has gaps. Return one row for **every day** from the first to the last date: `day` and `revenue` (0 when there was no row).",
        "tables": {"daily": {
            "columns": [("day", "DATE"), ("revenue", "DOUBLE")],
            "rows": [["2024-08-01", 10.0], ["2024-08-02", 12.0], ["2024-08-05", 7.0], ["2024-08-06", 3.0], ["2024-08-09", 20.0]],
        }},
        "hints": ["Generate a calendar between MIN(day) and MAX(day), then LEFT JOIN.",
                  "DuckDB: `UNNEST(GENERATE_SERIES(min_d, max_d, INTERVAL 1 DAY))`.",
                  "Spark: `EXPLODE(SEQUENCE(min_d, max_d, INTERVAL 1 DAY))`.",
                  "PySpark: `F.explode(F.sequence(F.min('day'), F.max('day')))`."],
        "solution_sql": """
            WITH cal AS (
                SELECT CAST(UNNEST(GENERATE_SERIES(MIN(day), MAX(day), INTERVAL 1 DAY)) AS DATE) AS day FROM daily
            )
            SELECT c.day, COALESCE(d.revenue, 0) AS revenue
            FROM cal c LEFT JOIN daily d ON c.day = d.day
        """,
        "solution_sql_spark": """
            WITH cal AS (SELECT EXPLODE(SEQUENCE(MIN(day), MAX(day), INTERVAL 1 DAY)) AS day FROM daily)
            SELECT c.day, COALESCE(d.revenue, 0) AS revenue
            FROM cal c LEFT JOIN daily d ON c.day = d.day
        """,
        "solution_pyspark": """
            cal = daily.agg(F.explode(F.sequence(F.min("day"), F.max("day"))).alias("day"))
            result = cal.join(daily, "day", "left").select("day", F.coalesce("revenue", F.lit(0.0)).alias("revenue"))
        """,
    },
    {
        "id": "h13", "level": "hard", "topic": "Window functions", "title": "Best seller each month (with ties)",
        "prompt": "For each month return `month` (1-12), `product` and `units` for the product(s) with the most units sold that month. Return all ties.",
        "tables": {"sales": {
            "columns": [("sale_date", "DATE"), ("product", "STRING"), ("units", "INT")],
            "rows": [["2024-01-03", "A", 5], ["2024-01-09", "B", 3], ["2024-01-15", "A", 2], ["2024-01-20", "C", 7],
                     ["2024-02-01", "B", 4], ["2024-02-11", "C", 4], ["2024-02-20", "A", 1],
                     ["2024-03-05", "A", 6], ["2024-03-09", "B", 9], ["2024-03-30", "A", 2]],
        }},
        "hints": ["Aggregate units per (month, product) first.", "RANK() over month ordered by units DESC, keep rank 1."],
        "solution_sql": """
            WITH m AS (SELECT MONTH(sale_date) AS month, product, SUM(units) AS units FROM sales GROUP BY 1, 2)
            SELECT month, product, units FROM (
                SELECT *, RANK() OVER (PARTITION BY month ORDER BY units DESC) AS r FROM m
            ) t WHERE r = 1
        """,
        "solution_pyspark": """
            m = sales.groupBy(F.month("sale_date").alias("month"), "product").agg(F.sum("units").alias("units"))
            w = Window.partitionBy("month").orderBy(F.desc("units"))
            result = m.withColumn("r", F.rank().over(w)).filter("r = 1").select("month", "product", "units")
        """,
    },
    {
        "id": "h14", "level": "hard", "topic": "Gaps and islands", "title": "Three rising days in a row",
        "prompt": "Return `ticker` and `day` for every day where the closing price was **higher than the day before, for the third (or more) day in a row**.",
        "tables": {"prices": {
            "columns": [("ticker", "STRING"), ("day", "INT"), ("close", "DOUBLE")],
            "rows": [["X", 1, 10.0], ["X", 2, 11.0], ["X", 3, 12.0], ["X", 4, 13.0], ["X", 5, 12.5], ["X", 6, 13.0],
                     ["X", 7, 14.0], ["X", 8, 15.0], ["Y", 1, 5.0], ["Y", 2, 6.0], ["Y", 3, 5.5], ["Y", 4, 6.5], ["Y", 5, 7.0]],
        }},
        "hints": ["Flag rising days with LAG.", "Day d qualifies if it and the two days before it are all rising.",
                  "Use LAG on the flag itself (lag 1 and lag 2), or a streak count via gaps and islands."],
        "solution_sql": """
            WITH r AS (
                SELECT ticker, day,
                       CASE WHEN close > LAG(close) OVER (PARTITION BY ticker ORDER BY day) THEN 1 ELSE 0 END AS up
                FROM prices
            ),
            s AS (
                SELECT *, LAG(up, 1) OVER (PARTITION BY ticker ORDER BY day) AS up1,
                          LAG(up, 2) OVER (PARTITION BY ticker ORDER BY day) AS up2
                FROM r
            )
            SELECT ticker, day FROM s WHERE up = 1 AND up1 = 1 AND up2 = 1
        """,
        "solution_pyspark": """
            w = Window.partitionBy("ticker").orderBy("day")
            r = prices.withColumn("up", F.when(F.col("close") > F.lag("close").over(w), 1).otherwise(0))
            s = r.withColumn("up1", F.lag("up", 1).over(w)).withColumn("up2", F.lag("up", 2).over(w))
            result = s.filter("up = 1 AND up1 = 1 AND up2 = 1").select("ticker", "day")
        """,
    },
    {
        "id": "h15", "level": "hard", "topic": "Hierarchies", "title": "Reporting chain",
        "prompt": "The org chart is at most 4 levels deep. For every employee return `name`, `level` (CEO = 1) and `chain`: names from the CEO down to the employee joined with `' > '`.",
        "tables": {"org": {
            "columns": [("emp_id", "INT"), ("name", "STRING"), ("manager_id", "INT")],
            "rows": [[1, "Zara", None], [2, "Yash", 1], [3, "Xena", 1], [4, "Will", 2], [5, "Vera", 2],
                     [6, "Umar", 4], [7, "Tina", 3]],
        }},
        "hints": ["Spark 3.5 has no recursive CTE, so chain LEFT JOINs: employee → manager → manager's manager → ...",
                  "Build the chain with CONCAT_WS(' > ', top, ..., name); CONCAT_WS skips NULLs.",
                  "In PySpark you can loop: keep joining to find the next manager until none are left."],
        "solution_sql": """
            SELECT e.name,
                   1 + (CASE WHEN m1.emp_id IS NOT NULL THEN 1 ELSE 0 END)
                     + (CASE WHEN m2.emp_id IS NOT NULL THEN 1 ELSE 0 END)
                     + (CASE WHEN m3.emp_id IS NOT NULL THEN 1 ELSE 0 END) AS level,
                   CONCAT_WS(' > ', m3.name, m2.name, m1.name, e.name) AS chain
            FROM org e
            LEFT JOIN org m1 ON e.manager_id = m1.emp_id
            LEFT JOIN org m2 ON m1.manager_id = m2.emp_id
            LEFT JOIN org m3 ON m2.manager_id = m3.emp_id
        """,
        "solution_pyspark": """
            cur = org.select("emp_id", "name", F.col("manager_id").alias("next_mgr"),
                             F.col("name").alias("chain"), F.lit(1).alias("level"))
            mgr = org.select(F.col("emp_id").alias("m_id"), F.col("name").alias("m_name"), F.col("manager_id").alias("m_mgr"))
            for _ in range(5):
                cur = (cur.join(mgr, cur.next_mgr == mgr.m_id, "left")
                       .select("emp_id", "name", F.col("m_mgr").alias("next_mgr"),
                               F.when(F.col("m_name").isNotNull(), F.concat_ws(" > ", "m_name", "chain")).otherwise(F.col("chain")).alias("chain"),
                               (F.col("level") + F.when(F.col("m_id").isNotNull(), 1).otherwise(0)).alias("level")))
            result = cur.select("name", "level", "chain")
        """,
    },
    {
        "id": "h16", "level": "hard", "topic": "Self join", "title": "Frequently bought together",
        "prompt": "Return product pairs that appear in the **same order** at least twice: `product_a`, `product_b` (alphabetically a < b) and `orders_together`.",
        "tables": {"order_lines": {
            "columns": [("order_id", "INT"), ("product", "STRING")],
            "rows": [[1, "bread"], [1, "butter"], [1, "jam"], [2, "bread"], [2, "butter"], [3, "bread"], [3, "jam"],
                     [4, "milk"], [4, "bread"], [5, "butter"], [5, "jam"], [5, "bread"], [6, "milk"], [6, "cereal"]],
        }},
        "hints": ["Self-join order_lines on order_id with a.product < b.product to avoid duplicates and self pairs.",
                  "GROUP BY the pair, HAVING COUNT(*) >= 2."],
        "solution_sql": """
            SELECT a.product AS product_a, b.product AS product_b, COUNT(*) AS orders_together
            FROM order_lines a JOIN order_lines b ON a.order_id = b.order_id AND a.product < b.product
            GROUP BY a.product, b.product
            HAVING COUNT(*) >= 2
        """,
        "solution_pyspark": """
            a, b = order_lines.alias("a"), order_lines.alias("b")
            result = (a.join(b, (F.col("a.order_id") == F.col("b.order_id")) & (F.col("a.product") < F.col("b.product")))
                      .groupBy(F.col("a.product").alias("product_a"), F.col("b.product").alias("product_b"))
                      .agg(F.count("*").alias("orders_together"))
                      .filter("orders_together >= 2"))
        """,
    },
    {
        "id": "h17", "level": "hard", "topic": "Rolling metrics", "title": "Rolling 3-day active users",
        "prompt": "For each day in `activity`, return `day` and `active_3d`: number of **distinct** users active on that day or the 2 days before it.",
        "tables": {"activity": {
            "columns": [("user_id", "INT"), ("day", "DATE")],
            "rows": [[1, "2024-09-01"], [2, "2024-09-01"], [1, "2024-09-02"], [3, "2024-09-03"], [1, "2024-09-04"],
                     [4, "2024-09-05"], [2, "2024-09-05"], [2, "2024-09-06"]],
        }},
        "hints": ["COUNT(DISTINCT) is not allowed as a window function in Spark.",
                  "Self-join each distinct day to activity rows within the 3-day window, then COUNT(DISTINCT user_id).",
                  "DuckDB: `a.day BETWEEN d.day - 2 AND d.day`. Spark: `a.day BETWEEN DATE_SUB(d.day, 2) AND d.day`.",
                  "PySpark alternative: `F.size(F.collect_set('user_id').over(range window))`."],
        "solution_sql": """
            WITH d AS (SELECT DISTINCT day FROM activity)
            SELECT d.day, COUNT(DISTINCT a.user_id) AS active_3d
            FROM d JOIN activity a ON a.day BETWEEN d.day - 2 AND d.day
            GROUP BY d.day
        """,
        "solution_sql_spark": """
            WITH d AS (SELECT DISTINCT day FROM activity)
            SELECT d.day, COUNT(DISTINCT a.user_id) AS active_3d
            FROM d JOIN activity a ON a.day BETWEEN DATE_SUB(d.day, 2) AND d.day
            GROUP BY d.day
        """,
        "solution_pyspark": """
            d = activity.select("day").distinct().alias("d")
            a = activity.alias("a")
            result = (d.join(a, F.col("a.day").between(F.date_sub(F.col("d.day"), 2), F.col("d.day")))
                      .groupBy(F.col("d.day").alias("day"))
                      .agg(F.countDistinct("a.user_id").alias("active_3d")))
        """,
    },
    {
        "id": "h18", "level": "hard", "topic": "Incremental load", "title": "Upsert plan: insert or update?",
        "prompt": "Compare `staging` with `target` (key `id`). Return `id` and `action`: `'INSERT'` for new ids, `'UPDATE'` when any of `name` or `price` differs (NULL-safe), and skip unchanged rows.",
        "tables": {
            "target": {"columns": [("id", "INT"), ("name", "STRING"), ("price", "DOUBLE")],
                       "rows": [[1, "pen", 10.0], [2, "ink", None], [3, "pad", 30.0], [4, "cap", 5.0]]},
            "staging": {"columns": [("id", "INT"), ("name", "STRING"), ("price", "DOUBLE")],
                        "rows": [[1, "pen", 10.0], [2, "ink", 20.0], [3, "notepad", 30.0], [4, "cap", 5.0], [5, "clip", 1.0]]},
        },
        "hints": ["LEFT JOIN staging to target on id.", "No match → INSERT.",
                  "Changed: `s.name IS DISTINCT FROM t.name OR s.price IS DISTINCT FROM t.price` (Spark SQL: `NOT (a <=> b)`).",
                  "In production you'd often compare a hash: `sha2(concat_ws('|', ...), 256)`."],
        "solution_sql": """
            SELECT s.id, CASE WHEN t.id IS NULL THEN 'INSERT' ELSE 'UPDATE' END AS action
            FROM staging s LEFT JOIN target t ON s.id = t.id
            WHERE t.id IS NULL OR s.name IS DISTINCT FROM t.name OR s.price IS DISTINCT FROM t.price
        """,
        "solution_sql_spark": """
            SELECT s.id, CASE WHEN t.id IS NULL THEN 'INSERT' ELSE 'UPDATE' END AS action
            FROM staging s LEFT JOIN target t ON s.id = t.id
            WHERE t.id IS NULL OR NOT (s.name <=> t.name) OR NOT (s.price <=> t.price)
        """,
        "solution_pyspark": """
            s, t = staging.alias("s"), target.alias("t")
            j = s.join(t, F.col("s.id") == F.col("t.id"), "left")
            changed = ~F.col("s.name").eqNullSafe(F.col("t.name")) | ~F.col("s.price").eqNullSafe(F.col("t.price"))
            result = (j.filter(F.col("t.id").isNull() | changed)
                      .select(F.col("s.id").alias("id"),
                              F.when(F.col("t.id").isNull(), "INSERT").otherwise("UPDATE").alias("action")))
        """,
    },
    {
        "id": "h19", "level": "hard", "topic": "Window functions", "title": "Gap to the runner-up",
        "prompt": "For each department return `dept`, `top_salary` and `gap`: how much more the top salary is than the **next distinct** salary in that department (NULL if the department has only one salary level).",
        "tables": {"emp": {
            "columns": [("emp_id", "INT"), ("dept", "STRING"), ("salary", "INT")],
            "rows": [[1, "Eng", 150], [2, "Eng", 150], [3, "Eng", 120], [4, "Eng", 90], [5, "Ops", 80], [6, "Ops", 60],
                     [7, "HR", 70], [8, "HR", 70]],
        }},
        "hints": ["DENSE_RANK salaries per department.", "Pick rank 1 and rank 2 with conditional aggregation: MAX(CASE WHEN r = 2 THEN salary END)."],
        "solution_sql": """
            WITH r AS (SELECT dept, salary, DENSE_RANK() OVER (PARTITION BY dept ORDER BY salary DESC) AS r FROM emp)
            SELECT dept, MAX(CASE WHEN r = 1 THEN salary END) AS top_salary,
                   MAX(CASE WHEN r = 1 THEN salary END) - MAX(CASE WHEN r = 2 THEN salary END) AS gap
            FROM r GROUP BY dept
        """,
        "solution_pyspark": """
            w = Window.partitionBy("dept").orderBy(F.desc("salary"))
            r = emp.withColumn("r", F.dense_rank().over(w))
            top = F.max(F.when(F.col("r") == 1, F.col("salary")))
            second = F.max(F.when(F.col("r") == 2, F.col("salary")))
            result = r.groupBy("dept").agg(top.alias("top_salary"), (top - second).alias("gap"))
        """,
    },
    {
        "id": "h20", "level": "hard", "topic": "Gaps and islands", "title": "Users active 3+ days straight",
        "prompt": "Return the `user_id` of users who logged in on **at least 3 consecutive days** at some point.",
        "tables": {"logins": LOGINS},
        "hints": ["Same trick as the login streak question: group consecutive days.",
                  "Or self-join: a user has day d, d+1 and d+2.", "LEAD(login_date, 2) = login_date + 2 days works on distinct dates."],
        "solution_sql": """
            WITH d AS (SELECT DISTINCT user_id, login_date FROM logins)
            SELECT DISTINCT user_id FROM (
                SELECT user_id, login_date, LEAD(login_date, 2) OVER (PARTITION BY user_id ORDER BY login_date) AS d2
                FROM d
            ) t
            WHERE d2 = login_date + 2
        """,
        "solution_sql_spark": """
            WITH d AS (SELECT DISTINCT user_id, login_date FROM logins)
            SELECT DISTINCT user_id FROM (
                SELECT user_id, login_date, LEAD(login_date, 2) OVER (PARTITION BY user_id ORDER BY login_date) AS d2
                FROM d
            ) t
            WHERE d2 = DATE_ADD(login_date, 2)
        """,
        "solution_pyspark": """
            w = Window.partitionBy("user_id").orderBy("login_date")
            result = (logins.dropDuplicates()
                      .withColumn("d2", F.lead("login_date", 2).over(w))
                      .filter(F.col("d2") == F.date_add("login_date", 2))
                      .select("user_id").distinct())
        """,
    },
    {
        "id": "h21", "level": "hard", "topic": "Attribution", "title": "First and last touch channel",
        "prompt": "For each user who **converted**, return `user_id`, `first_touch` (channel of their earliest touch) and `last_touch` (channel of the latest touch **at or before** their conversion).",
        "tables": {
            "touches": {"columns": [("user_id", "INT"), ("channel", "STRING"), ("touch_time", "TIMESTAMP")],
                        "rows": [[1, "ads", "2024-05-01 10:00:00"], [1, "email", "2024-05-02 09:00:00"],
                                 [1, "seo", "2024-05-05 12:00:00"], [2, "social", "2024-05-01 08:00:00"],
                                 [2, "email", "2024-05-03 08:00:00"], [3, "ads", "2024-05-02 11:00:00"]]},
            "conversions": {"columns": [("user_id", "INT"), ("conv_time", "TIMESTAMP")],
                            "rows": [[1, "2024-05-03 10:00:00"], [2, "2024-05-03 08:00:00"]]},
        },
        "hints": ["Join touches to conversions and keep touch_time <= conv_time.",
                  "ROW_NUMBER ascending → first touch; descending → last touch.", "Then pivot with MAX(CASE ...)."],
        "solution_sql": """
            WITH t AS (
                SELECT t.user_id, t.channel,
                       ROW_NUMBER() OVER (PARTITION BY t.user_id ORDER BY t.touch_time) AS rn_first,
                       ROW_NUMBER() OVER (PARTITION BY t.user_id ORDER BY t.touch_time DESC) AS rn_last
                FROM touches t JOIN conversions c ON t.user_id = c.user_id AND t.touch_time <= c.conv_time
            )
            SELECT user_id, MAX(CASE WHEN rn_first = 1 THEN channel END) AS first_touch,
                   MAX(CASE WHEN rn_last = 1 THEN channel END) AS last_touch
            FROM t GROUP BY user_id
        """,
        "solution_pyspark": """
            t = (touches.join(conversions, "user_id")
                 .filter(F.col("touch_time") <= F.col("conv_time")))
            wa = Window.partitionBy("user_id").orderBy("touch_time")
            wd = Window.partitionBy("user_id").orderBy(F.desc("touch_time"))
            t = t.withColumn("rf", F.row_number().over(wa)).withColumn("rl", F.row_number().over(wd))
            result = t.groupBy("user_id").agg(
                F.max(F.when(F.col("rf") == 1, F.col("channel"))).alias("first_touch"),
                F.max(F.when(F.col("rl") == 1, F.col("channel"))).alias("last_touch"))
        """,
    },
    {
        "id": "h22", "level": "hard", "topic": "Aggregation", "title": "Order value histogram",
        "prompt": "Bucket order amounts into bins of width 100 (`0-99`, `100-199`, …). Return `bin_start` (0, 100, …) and `orders`. Only bins that have orders.",
        "tables": {"orders": {
            "columns": [("order_id", "INT"), ("amount", "DOUBLE")],
            "rows": [[1, 15.0], [2, 99.99], [3, 100.0], [4, 150.5], [5, 210.0], [6, 480.0], [7, 499.0], [8, 120.0]],
        }},
        "hints": ["bin_start = FLOOR(amount / 100) * 100.", "Cast to integer for a clean output."],
        "solution_sql": """
            SELECT CAST(FLOOR(amount / 100) * 100 AS INTEGER) AS bin_start, COUNT(*) AS orders
            FROM orders GROUP BY 1
        """,
        "solution_pyspark": """
            result = (orders.groupBy((F.floor(F.col("amount") / 100) * 100).cast("int").alias("bin_start"))
                      .agg(F.count("*").alias("orders")))
        """,
    },
    {
        "id": "h23", "level": "hard", "topic": "Dates", "title": "Year-over-year by month",
        "prompt": "Return `month` (1-12), `rev_2023`, `rev_2024` and `yoy_pct` (rounded to 2) for months that have revenue in **both** years.",
        "tables": {"revenue": {
            "columns": [("rev_date", "DATE"), ("amount", "DOUBLE")],
            "rows": [["2023-01-10", 100.0], ["2023-01-25", 50.0], ["2023-02-14", 200.0], ["2023-03-03", 80.0],
                     ["2024-01-05", 180.0], ["2024-02-10", 150.0], ["2024-02-20", 70.0], ["2024-04-01", 90.0]],
        }},
        "hints": ["Conditional aggregation by year within GROUP BY MONTH(rev_date).", "Filter months where both sums are non-NULL."],
        "solution_sql": """
            WITH m AS (
                SELECT MONTH(rev_date) AS month,
                       SUM(CASE WHEN YEAR(rev_date) = 2023 THEN amount END) AS rev_2023,
                       SUM(CASE WHEN YEAR(rev_date) = 2024 THEN amount END) AS rev_2024
                FROM revenue GROUP BY MONTH(rev_date)
            )
            SELECT month, rev_2023, rev_2024, ROUND((rev_2024 - rev_2023) * 100.0 / rev_2023, 2) AS yoy_pct
            FROM m WHERE rev_2023 IS NOT NULL AND rev_2024 IS NOT NULL
        """,
        "solution_pyspark": """
            y = F.year("rev_date")
            m = revenue.groupBy(F.month("rev_date").alias("month")).agg(
                F.sum(F.when(y == 2023, F.col("amount"))).alias("rev_2023"),
                F.sum(F.when(y == 2024, F.col("amount"))).alias("rev_2024"))
            result = (m.dropna(subset=["rev_2023", "rev_2024"])
                      .withColumn("yoy_pct", F.round((F.col("rev_2024") - F.col("rev_2023")) * 100.0 / F.col("rev_2023"), 2)))
        """,
    },
    {
        "id": "h24", "level": "hard", "topic": "Gaps and islands", "title": "Missing invoice numbers",
        "prompt": "Invoice numbers should be continuous. Return each gap as `gap_start` and `gap_end` (inclusive range of missing numbers).",
        "tables": {"invoices": {
            "columns": [("invoice_no", "INT")],
            "rows": [[1001], [1002], [1003], [1006], [1007], [1010], [1011], [1012], [1015]],
        }},
        "hints": ["LEAD(invoice_no) gives the next existing number.", "A gap exists when next - current > 1: it spans current+1 to next-1."],
        "solution_sql": """
            SELECT invoice_no + 1 AS gap_start, nxt - 1 AS gap_end
            FROM (SELECT invoice_no, LEAD(invoice_no) OVER (ORDER BY invoice_no) AS nxt FROM invoices) t
            WHERE nxt - invoice_no > 1
        """,
        "solution_pyspark": """
            w = Window.orderBy("invoice_no")
            result = (invoices.withColumn("nxt", F.lead("invoice_no").over(w))
                      .filter(F.col("nxt") - F.col("invoice_no") > 1)
                      .select((F.col("invoice_no") + 1).alias("gap_start"), (F.col("nxt") - 1).alias("gap_end")))
        """,
    },
    {
        "id": "h25", "level": "hard", "topic": "Intervals", "title": "Overlapping subscriptions",
        "prompt": "Return each pair of **overlapping** subscriptions for the same user as `user_id`, `sub_a`, `sub_b` (sub_a < sub_b). Periods are inclusive; ending on the day another starts counts as overlap.",
        "tables": {"subs": {
            "columns": [("sub_id", "INT"), ("user_id", "INT"), ("start_date", "DATE"), ("end_date", "DATE")],
            "rows": [[1, 10, "2024-01-01", "2024-03-31"], [2, 10, "2024-03-31", "2024-06-30"], [3, 10, "2024-08-01", "2024-08-31"],
                     [4, 20, "2024-02-01", "2024-02-28"], [5, 20, "2024-03-01", "2024-03-31"],
                     [6, 30, "2024-01-01", "2024-12-31"], [7, 30, "2024-05-01", "2024-05-31"], [8, 30, "2024-05-15", "2024-06-15"]],
        }},
        "hints": ["Two ranges overlap when a.start <= b.end AND b.start <= a.end.", "Self-join on user_id with a.sub_id < b.sub_id."],
        "solution_sql": """
            SELECT a.user_id, a.sub_id AS sub_a, b.sub_id AS sub_b
            FROM subs a JOIN subs b
              ON a.user_id = b.user_id AND a.sub_id < b.sub_id
             AND a.start_date <= b.end_date AND b.start_date <= a.end_date
        """,
        "solution_pyspark": """
            a, b = subs.alias("a"), subs.alias("b")
            cond = ((F.col("a.user_id") == F.col("b.user_id")) & (F.col("a.sub_id") < F.col("b.sub_id"))
                    & (F.col("a.start_date") <= F.col("b.end_date")) & (F.col("b.start_date") <= F.col("a.end_date")))
            result = a.join(b, cond).select(F.col("a.user_id"), F.col("a.sub_id").alias("sub_a"), F.col("b.sub_id").alias("sub_b"))
        """,
    },
    {
        "id": "h26", "level": "hard", "topic": "Window functions", "title": "Always growing customers",
        "prompt": "Return the `customer_id` of customers with **at least 3 orders** where **every** order amount is larger than their previous order.",
        "tables": {"orders": {
            "columns": [("order_id", "INT"), ("customer_id", "INT"), ("order_date", "DATE"), ("amount", "DOUBLE")],
            "rows": [[1, 1, "2024-01-01", 10.0], [2, 1, "2024-02-01", 20.0], [3, 1, "2024-03-01", 30.0],
                     [4, 2, "2024-01-01", 50.0], [5, 2, "2024-02-01", 40.0], [6, 2, "2024-03-01", 60.0],
                     [7, 3, "2024-01-05", 5.0], [8, 3, "2024-01-09", 6.0], [9, 4, "2024-01-01", 1.0],
                     [10, 4, "2024-01-02", 2.0], [11, 4, "2024-01-03", 3.0], [12, 4, "2024-01-04", 4.0]],
        }},
        "hints": ["Compute amount - LAG(amount) per customer.",
                  "A customer qualifies when COUNT(*) >= 3 and no diff is <= 0 (ignore the NULL first diff).",
                  "HAVING SUM(CASE WHEN diff <= 0 THEN 1 ELSE 0 END) = 0."],
        "solution_sql": """
            WITH d AS (
                SELECT customer_id, amount - LAG(amount) OVER (PARTITION BY customer_id ORDER BY order_date) AS diff
                FROM orders
            )
            SELECT customer_id FROM d GROUP BY customer_id
            HAVING COUNT(*) >= 3 AND SUM(CASE WHEN diff <= 0 THEN 1 ELSE 0 END) = 0
        """,
        "solution_pyspark": """
            w = Window.partitionBy("customer_id").orderBy("order_date")
            d = orders.withColumn("diff", F.col("amount") - F.lag("amount").over(w))
            result = (d.groupBy("customer_id")
                      .agg(F.count("*").alias("n"), F.sum(F.when(F.col("diff") <= 0, 1).otherwise(0)).alias("bad"))
                      .filter("n >= 3 AND bad = 0").select("customer_id"))
        """,
    },
    {
        "id": "h27", "level": "hard", "topic": "Joins", "title": "Second order amount",
        "prompt": "Return **every** customer from `customers` with `second_order_amount`: the amount of their 2nd order by date (NULL if they have fewer than 2 orders).",
        "tables": {
            "customers": {"columns": [("customer_id", "INT"), ("name", "STRING")],
                          "rows": [[1, "Ann"], [2, "Bo"], [3, "Cy"], [4, "Di"]]},
            "orders": {"columns": [("order_id", "INT"), ("customer_id", "INT"), ("order_date", "DATE"), ("amount", "DOUBLE")],
                       "rows": [[1, 1, "2024-01-01", 10.0], [2, 1, "2024-01-05", 25.0], [3, 1, "2024-01-09", 40.0],
                                [4, 2, "2024-02-01", 15.0], [5, 3, "2024-03-03", 70.0], [6, 3, "2024-03-01", 35.0]]},
        },
        "hints": ["ROW_NUMBER orders per customer by date, keep rn = 2.", "LEFT JOIN customers to that result so everyone appears."],
        "solution_sql": """
            WITH r AS (
                SELECT customer_id, amount, ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY order_date) AS rn FROM orders
            )
            SELECT c.customer_id, r.amount AS second_order_amount
            FROM customers c LEFT JOIN r ON c.customer_id = r.customer_id AND r.rn = 2
        """,
        "solution_pyspark": """
            w = Window.partitionBy("customer_id").orderBy("order_date")
            r = orders.withColumn("rn", F.row_number().over(w)).filter("rn = 2").select("customer_id", F.col("amount").alias("second_order_amount"))
            result = customers.join(r, "customer_id", "left").select("customer_id", "second_order_amount")
        """,
    },
    {
        "id": "h28", "level": "hard", "topic": "Running totals", "title": "Stock below reorder level",
        "prompt": "Opening stock is in `products`. `movements` has IN/OUT quantities. Return `product`, `move_date` and `closing_stock` for every movement day where the closing stock drops **below** the product's `reorder_level`.",
        "tables": {
            "products": {"columns": [("product", "STRING"), ("opening_stock", "INT"), ("reorder_level", "INT")],
                         "rows": [["bolt", 100, 40], ["nut", 50, 20], ["gear", 10, 5]]},
            "movements": {"columns": [("product", "STRING"), ("move_date", "DATE"), ("direction", "STRING"), ("qty", "INT")],
                          "rows": [["bolt", "2024-10-01", "OUT", 30], ["bolt", "2024-10-01", "OUT", 10], ["bolt", "2024-10-02", "OUT", 25],
                                   ["bolt", "2024-10-03", "IN", 50], ["bolt", "2024-10-04", "OUT", 60],
                                   ["nut", "2024-10-01", "OUT", 20], ["nut", "2024-10-02", "OUT", 15], ["nut", "2024-10-03", "IN", 40],
                                   ["gear", "2024-10-02", "OUT", 2]]},
        },
        "hints": ["First net the movements per product per day (several movements can happen the same day).",
                  "Running SUM of the daily net, plus opening_stock = closing stock.", "Filter closing_stock < reorder_level."],
        "solution_sql": """
            WITH d AS (
                SELECT product, move_date, SUM(CASE WHEN direction = 'IN' THEN qty ELSE -qty END) AS net
                FROM movements GROUP BY product, move_date
            ),
            c AS (
                SELECT d.product, d.move_date, p.reorder_level,
                       p.opening_stock + SUM(d.net) OVER (PARTITION BY d.product ORDER BY d.move_date
                                                          ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS closing_stock
                FROM d JOIN products p ON d.product = p.product
            )
            SELECT product, move_date, closing_stock FROM c WHERE closing_stock < reorder_level
        """,
        "solution_pyspark": """
            d = (movements.groupBy("product", "move_date")
                 .agg(F.sum(F.when(F.col("direction") == "IN", F.col("qty")).otherwise(-F.col("qty"))).alias("net")))
            w = Window.partitionBy("product").orderBy("move_date").rowsBetween(Window.unboundedPreceding, 0)
            c = d.join(products, "product").withColumn("closing_stock", F.col("opening_stock") + F.sum("net").over(w))
            result = c.filter(F.col("closing_stock") < F.col("reorder_level")).select("product", "move_date", "closing_stock")
        """,
    },
    {
        "id": "h29", "level": "hard", "topic": "Data quality", "title": "Validate rows against rules",
        "prompt": "Return `id` and `error` for every rule a row breaks (a row can appear more than once): `'missing_email'` when email is NULL or blank, `'bad_email'` when a non-blank email has no `@`, `'negative_amount'` when amount < 0, `'future_date'` when txn_date > 2024-12-31.",
        "tables": {"raw": {
            "columns": [("id", "INT"), ("email", "STRING"), ("amount", "DOUBLE"), ("txn_date", "DATE")],
            "rows": [[1, "a@x.com", 10.0, "2024-05-01"], [2, None, 5.0, "2024-05-02"], [3, "bad.email", -3.0, "2024-05-03"],
                     [4, "  ", 7.0, "2025-01-10"], [5, "e@x.com", -1.0, "2025-02-01"], [6, "f@x.com", 0.0, "2024-12-31"]],
        }},
        "hints": ["Write one SELECT per rule and UNION ALL them.",
                  "Blank check: TRIM(email) = ''.", "Has @: email LIKE '%@%'.",
                  "In PySpark you can build an array of error strings with F.array(F.when(...)) and explode it, dropping NULLs."],
        "solution_sql": """
            SELECT id, 'missing_email' AS error FROM raw WHERE email IS NULL OR TRIM(email) = ''
            UNION ALL SELECT id, 'bad_email' FROM raw WHERE TRIM(email) <> '' AND email NOT LIKE '%@%'
            UNION ALL SELECT id, 'negative_amount' FROM raw WHERE amount < 0
            UNION ALL SELECT id, 'future_date' FROM raw WHERE txn_date > DATE '2024-12-31'
        """,
        "solution_pyspark": """
            e = F.col("email")
            checks = F.array(
                F.when(e.isNull() | (F.trim(e) == ""), "missing_email"),
                F.when((F.trim(e) != "") & ~e.contains("@"), "bad_email"),
                F.when(F.col("amount") < 0, "negative_amount"),
                F.when(F.col("txn_date") > F.lit("2024-12-31").cast("date"), "future_date"))
            result = (raw.select("id", F.explode(checks).alias("error"))
                      .filter(F.col("error").isNotNull()))
        """,
    },
    {
        "id": "h30", "level": "hard", "topic": "Window functions", "title": "Total raise from first to latest salary",
        "prompt": "From `salary_history`, return `emp_id`, `first_salary`, `latest_salary` and `raise_pct` (rounded to 2) for employees whose salary changed **more than once** (3+ records).",
        "tables": {"salary_history": {
            "columns": [("emp_id", "INT"), ("effective_date", "DATE"), ("salary", "INT")],
            "rows": [[1, "2021-01-01", 50000], [1, "2022-01-01", 55000], [1, "2023-04-01", 61000],
                     [2, "2020-06-01", 70000], [2, "2023-06-01", 77000],
                     [3, "2019-01-01", 40000], [3, "2020-01-01", 42000], [3, "2021-01-01", 46000], [3, "2024-01-01", 52000]],
        }},
        "hints": ["FIRST_VALUE / LAST_VALUE need the full frame: ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING.",
                  "Or use ROW_NUMBER ascending and descending.", "Filter with COUNT(*) >= 3."],
        "solution_sql": """
            WITH r AS (
                SELECT emp_id, salary,
                       ROW_NUMBER() OVER (PARTITION BY emp_id ORDER BY effective_date) AS a,
                       ROW_NUMBER() OVER (PARTITION BY emp_id ORDER BY effective_date DESC) AS d
                FROM salary_history
            )
            SELECT emp_id, MAX(CASE WHEN a = 1 THEN salary END) AS first_salary,
                   MAX(CASE WHEN d = 1 THEN salary END) AS latest_salary,
                   ROUND((MAX(CASE WHEN d = 1 THEN salary END) - MAX(CASE WHEN a = 1 THEN salary END)) * 100.0
                         / MAX(CASE WHEN a = 1 THEN salary END), 2) AS raise_pct
            FROM r GROUP BY emp_id HAVING COUNT(*) >= 3
        """,
        "solution_pyspark": """
            w = Window.partitionBy("emp_id").orderBy("effective_date").rowsBetween(Window.unboundedPreceding, Window.unboundedFollowing)
            r = (salary_history
                 .withColumn("first_salary", F.first("salary").over(w))
                 .withColumn("latest_salary", F.last("salary").over(w)))
            result = (r.groupBy("emp_id", "first_salary", "latest_salary").agg(F.count("*").alias("n"))
                      .filter("n >= 3")
                      .withColumn("raise_pct", F.round((F.col("latest_salary") - F.col("first_salary")) * 100.0 / F.col("first_salary"), 2))
                      .drop("n"))
        """,
    },
]
