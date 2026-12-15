# Medium practice questions: window functions, CTEs, self joins, conditional aggregation.

EMP = {
    "columns": [("emp_id", "INT"), ("name", "STRING"), ("dept", "STRING"), ("salary", "INT"),
                ("manager_id", "INT"), ("hire_date", "DATE")],
    "rows": [
        [1, "Asha", "Engineering", 120000, None, "2016-04-01"],
        [2, "Ravi", "Engineering", 95000, 1, "2019-07-15"],
        [3, "Sara", "Engineering", 95000, 1, "2020-01-20"],
        [4, "Kiran", "Engineering", 80000, 2, "2022-03-10"],
        [5, "Meera", "Analytics", 105000, 1, "2017-09-01"],
        [6, "John", "Analytics", 70000, 5, "2021-05-25"],
        [7, "Neha", "Analytics", 110000, 5, "2023-02-01"],
        [8, "Priya", "Sales", 65000, 1, "2018-11-11"],
        [9, "Karan", "Sales", 72000, 8, "2020-06-30"],
        [10, "Vikram", "Sales", 58000, 8, "2024-01-08"],
        [11, "Arjun", "Sales", 72000, 8, "2022-08-19"],
    ],
}

DAILY_SALES = {
    "columns": [("store", "STRING"), ("sale_date", "DATE"), ("revenue", "DOUBLE")],
    "rows": [
        ["S1", "2024-05-01", 100.0], ["S1", "2024-05-02", 150.0], ["S1", "2024-05-03", 90.0],
        ["S1", "2024-05-04", 200.0], ["S1", "2024-05-05", 170.0],
        ["S2", "2024-05-01", 300.0], ["S2", "2024-05-02", 280.0], ["S2", "2024-05-03", 310.0],
        ["S2", "2024-05-04", 260.0], ["S2", "2024-05-05", 330.0],
    ],
}

MONTHLY = {
    "columns": [("month", "DATE"), ("revenue", "DOUBLE")],
    "rows": [["2024-01-01", 1000.0], ["2024-02-01", 1200.0], ["2024-03-01", 900.0],
             ["2024-04-01", 1350.0], ["2024-05-01", 1350.0], ["2024-06-01", 1620.0]],
}

CUSTOMER_UPDATES = {
    "columns": [("customer_id", "INT"), ("email", "STRING"), ("city", "STRING"), ("updated_at", "TIMESTAMP")],
    "rows": [
        [1, "a@x.com", "Pune", "2024-01-01 10:00:00"],
        [1, "a@x.com", "Mumbai", "2024-03-05 09:30:00"],
        [2, "b@x.com", "Delhi", "2024-02-10 12:00:00"],
        [3, "c@x.com", "Chennai", "2024-01-15 08:00:00"],
        [3, "c.new@x.com", "Chennai", "2024-02-20 18:45:00"],
        [3, "c.new@x.com", "Bangalore", "2024-04-01 07:15:00"],
        [4, "d@x.com", "Kolkata", "2024-03-03 11:11:00"],
    ],
}

ORDERS = {
    "columns": [("order_id", "INT"), ("customer_id", "INT"), ("order_date", "DATE"), ("amount", "DOUBLE")],
    "rows": [
        [1, 1, "2024-01-05", 120.0], [2, 1, "2024-01-20", 80.0], [3, 1, "2024-02-11", 200.0],
        [4, 2, "2024-01-07", 50.0], [5, 2, "2024-03-15", 75.0],
        [6, 3, "2024-02-02", 300.0], [7, 3, "2024-02-25", 40.0], [8, 3, "2024-03-30", 60.0],
        [9, 4, "2024-03-01", 500.0], [10, 1, "2024-03-18", 90.0],
    ],
}

ORDER_ITEMS = {
    "columns": [("order_id", "INT"), ("product", "STRING"), ("category", "STRING"), ("qty", "INT"), ("unit_price", "DOUBLE")],
    "rows": [
        [1, "Milk", "Dairy", 2, 30.0], [1, "Bread", "Bakery", 1, 40.0], [2, "Milk", "Dairy", 1, 30.0],
        [3, "Cheese", "Dairy", 1, 200.0], [4, "Bread", "Bakery", 2, 40.0], [5, "Eggs", "Dairy", 12, 6.0],
        [6, "Cake", "Bakery", 1, 300.0], [7, "Milk", "Dairy", 1, 30.0], [7, "Bread", "Bakery", 1, 40.0],
        [8, "Eggs", "Dairy", 6, 6.0], [9, "Cheese", "Dairy", 2, 200.0], [9, "Cake", "Bakery", 1, 100.0],
    ],
}

SCORES = {
    "columns": [("student", "STRING"), ("subject", "STRING"), ("score", "INT")],
    "rows": [
        ["Anu", "Math", 91], ["Anu", "Science", 78], ["Anu", "English", 85],
        ["Ben", "Math", 67], ["Ben", "Science", 88], ["Ben", "English", 72],
        ["Cia", "Math", 91], ["Cia", "Science", 95], ["Cia", "English", 60],
        ["Dev", "Math", 55], ["Dev", "Science", 70], ["Dev", "English", 90],
    ],
}

USERS = {
    "columns": [("user_id", "INT"), ("email", "STRING"), ("created_at", "DATE")],
    "rows": [
        [1, "amy@mail.com", "2024-01-01"], [2, "BOB@mail.com", "2024-01-03"], [3, "amy@mail.com", "2024-02-11"],
        [4, "cat@mail.com", "2024-02-15"], [5, "bob@mail.com", "2024-03-01"], [6, "dan@mail.com", "2024-03-09"],
        [7, " cat@mail.com", "2024-04-02"],
    ],
}

QUESTIONS = [
    {
        "id": "m01", "level": "medium", "topic": "Window functions", "title": "Rank salaries within department",
        "prompt": "Return `dept`, `name`, `salary` and `rnk`: the salary rank inside the department (highest = 1). Equal salaries share a rank and **no ranks are skipped** afterwards.",
        "tables": {"emp": EMP},
        "hints": ["You need DENSE_RANK(), not RANK() or ROW_NUMBER().", "DENSE_RANK() OVER (PARTITION BY dept ORDER BY salary DESC).",
                  "PySpark: `F.dense_rank().over(Window.partitionBy('dept').orderBy(F.desc('salary')))`."],
        "solution_sql": """
            SELECT dept, name, salary,
                   DENSE_RANK() OVER (PARTITION BY dept ORDER BY salary DESC) AS rnk
            FROM emp
        """,
        "solution_pyspark": """
            w = Window.partitionBy("dept").orderBy(F.desc("salary"))
            result = emp.select("dept", "name", "salary", F.dense_rank().over(w).alias("rnk"))
        """,
        "explanation": "ROW_NUMBER gives 1,2,3 even for ties, RANK gives 1,2,2,4, DENSE_RANK gives 1,2,2,3. Interviewers love asking for the difference.",
    },
    {
        "id": "m02", "level": "medium", "topic": "Window functions", "title": "Top 2 earners per department",
        "prompt": "Return `dept`, `name`, `salary` for the **top 2 distinct salary levels** in every department (ties at a level are all included).",
        "tables": {"emp": EMP},
        "hints": ["Compute DENSE_RANK in a CTE or subquery, then filter rank <= 2.", "You cannot filter a window function in the same SELECT's WHERE clause."],
        "solution_sql": """
            WITH ranked AS (
                SELECT dept, name, salary,
                       DENSE_RANK() OVER (PARTITION BY dept ORDER BY salary DESC) AS rnk
                FROM emp
            )
            SELECT dept, name, salary FROM ranked WHERE rnk <= 2
        """,
        "solution_pyspark": """
            w = Window.partitionBy("dept").orderBy(F.desc("salary"))
            result = (emp.withColumn("rnk", F.dense_rank().over(w))
                      .filter("rnk <= 2")
                      .select("dept", "name", "salary"))
        """,
    },
    {
        "id": "m03", "level": "medium", "topic": "Window functions", "title": "Running revenue per store",
        "prompt": "For each store and day return `store`, `sale_date`, `revenue` and `running_total`: cumulative revenue for that store up to and including that day.",
        "tables": {"daily_sales": DAILY_SALES},
        "hints": ["SUM(revenue) OVER (PARTITION BY store ORDER BY sale_date).",
                  "Spell out the frame to be safe: ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW.",
                  "PySpark: `Window.partitionBy('store').orderBy('sale_date').rowsBetween(Window.unboundedPreceding, Window.currentRow)`."],
        "solution_sql": """
            SELECT store, sale_date, revenue,
                   SUM(revenue) OVER (PARTITION BY store ORDER BY sale_date
                                      ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS running_total
            FROM daily_sales
        """,
        "solution_pyspark": """
            w = (Window.partitionBy("store").orderBy("sale_date")
                 .rowsBetween(Window.unboundedPreceding, Window.currentRow))
            result = daily_sales.withColumn("running_total", F.sum("revenue").over(w))
        """,
    },
    {
        "id": "m04", "level": "medium", "topic": "Window functions", "title": "Day-over-day change",
        "prompt": "Return `store`, `sale_date`, `revenue`, and `change`: revenue minus the **previous day's** revenue for the same store (NULL on the first day).",
        "tables": {"daily_sales": DAILY_SALES},
        "hints": ["LAG(revenue) gives the previous row's value.", "PySpark: `F.lag('revenue').over(w)`."],
        "solution_sql": """
            SELECT store, sale_date, revenue,
                   revenue - LAG(revenue) OVER (PARTITION BY store ORDER BY sale_date) AS change
            FROM daily_sales
        """,
        "solution_pyspark": """
            w = Window.partitionBy("store").orderBy("sale_date")
            result = daily_sales.withColumn("change", F.col("revenue") - F.lag("revenue").over(w))
        """,
    },
    {
        "id": "m05", "level": "medium", "topic": "Window functions", "title": "Month-over-month growth %",
        "prompt": "Return `month`, `revenue` and `growth_pct`: percentage change vs the previous month, rounded to 2 decimals (NULL for the first month).",
        "tables": {"monthly": MONTHLY}, "ordered": False,
        "hints": ["(revenue - prev) / prev * 100.", "Get prev with LAG(revenue) OVER (ORDER BY month)."],
        "solution_sql": """
            SELECT month, revenue,
                   ROUND((revenue - LAG(revenue) OVER (ORDER BY month)) * 100.0
                         / LAG(revenue) OVER (ORDER BY month), 2) AS growth_pct
            FROM monthly
        """,
        "solution_pyspark": """
            w = Window.orderBy("month")
            prev = F.lag("revenue").over(w)
            result = monthly.withColumn("growth_pct", F.round((F.col("revenue") - prev) * 100.0 / prev, 2))
        """,
    },
    {
        "id": "m06", "level": "medium", "topic": "Deduplication", "title": "Latest record per customer",
        "prompt": "`customer_updates` holds every change made to a customer. Return the **latest** row per customer: `customer_id`, `email`, `city`, `updated_at`.",
        "tables": {"customer_updates": CUSTOMER_UPDATES},
        "hints": ["ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY updated_at DESC).", "Keep rows where the row number is 1.",
                  "This is the classic dedupe pattern before a MERGE into a Delta table."],
        "solution_sql": """
            SELECT customer_id, email, city, updated_at
            FROM (
                SELECT *, ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY updated_at DESC) AS rn
                FROM customer_updates
            ) t
            WHERE rn = 1
        """,
        "solution_pyspark": """
            w = Window.partitionBy("customer_id").orderBy(F.desc("updated_at"))
            result = (customer_updates.withColumn("rn", F.row_number().over(w))
                      .filter("rn = 1").drop("rn"))
        """,
    },
    {
        "id": "m07", "level": "medium", "topic": "Self join", "title": "Earning more than the manager",
        "prompt": "Return `employee`, `employee_salary`, `manager`, `manager_salary` for employees who earn **more than their manager**.",
        "tables": {"emp": EMP},
        "hints": ["Join emp to itself: e.manager_id = m.emp_id.", "PySpark: alias the DataFrames, e.g. `emp.alias('e')` and `emp.alias('m')`."],
        "solution_sql": """
            SELECT e.name AS employee, e.salary AS employee_salary, m.name AS manager, m.salary AS manager_salary
            FROM emp e
            JOIN emp m ON e.manager_id = m.emp_id
            WHERE e.salary > m.salary
        """,
        "solution_pyspark": """
            e, m = emp.alias("e"), emp.alias("m")
            result = (e.join(m, F.col("e.manager_id") == F.col("m.emp_id"))
                      .filter(F.col("e.salary") > F.col("m.salary"))
                      .select(F.col("e.name").alias("employee"), F.col("e.salary").alias("employee_salary"),
                              F.col("m.name").alias("manager"), F.col("m.salary").alias("manager_salary")))
        """,
    },
    {
        "id": "m08", "level": "medium", "topic": "Subqueries", "title": "Second highest salary",
        "prompt": "Return a single value `second_highest`: the second highest **distinct** salary in the company.",
        "tables": {"emp": EMP},
        "hints": ["MAX(salary) WHERE salary < (SELECT MAX(salary) ...) works.", "Or DENSE_RANK and pick rank 2."],
        "solution_sql": """
            SELECT MAX(salary) AS second_highest
            FROM emp
            WHERE salary < (SELECT MAX(salary) FROM emp)
        """,
        "solution_pyspark": """
            w = Window.orderBy(F.desc("salary"))
            result = (emp.select("salary").distinct()
                      .withColumn("r", F.dense_rank().over(w))
                      .filter("r = 2")
                      .select(F.col("salary").alias("second_highest")))
        """,
    },
    {
        "id": "m09", "level": "medium", "topic": "Subqueries", "title": "Above department average",
        "prompt": "Return `name`, `dept`, `salary` of employees earning **more than the average of their own department**.",
        "tables": {"emp": EMP},
        "hints": ["Compute AVG(salary) OVER (PARTITION BY dept) as a column, then filter.", "A correlated subquery works too."],
        "solution_sql": """
            SELECT name, dept, salary
            FROM (SELECT *, AVG(salary) OVER (PARTITION BY dept) AS dept_avg FROM emp) t
            WHERE salary > dept_avg
        """,
        "solution_pyspark": """
            w = Window.partitionBy("dept")
            result = (emp.withColumn("dept_avg", F.avg("salary").over(w))
                      .filter(F.col("salary") > F.col("dept_avg"))
                      .select("name", "dept", "salary"))
        """,
    },
    {
        "id": "m10", "level": "medium", "topic": "Pivot", "title": "Scores as columns",
        "prompt": "Pivot `scores` to one row per student with columns `student`, `math`, `science`, `english`.",
        "tables": {"scores": SCORES},
        "hints": ["Conditional aggregation: MAX(CASE WHEN subject = 'Math' THEN score END).",
                  "PySpark: `.groupBy('student').pivot('subject', ['Math','Science','English']).agg(F.first('score'))`."],
        "solution_sql": """
            SELECT student,
                   MAX(CASE WHEN subject = 'Math' THEN score END) AS math,
                   MAX(CASE WHEN subject = 'Science' THEN score END) AS science,
                   MAX(CASE WHEN subject = 'English' THEN score END) AS english
            FROM scores
            GROUP BY student
        """,
        "solution_pyspark": """
            result = (scores.groupBy("student")
                      .pivot("subject", ["Math", "Science", "English"])
                      .agg(F.max("score"))
                      .toDF("student", "math", "science", "english"))
        """,
    },
    {
        "id": "m11", "level": "medium", "topic": "Unpivot", "title": "Wide to long",
        "prompt": "`quarterly` has one column per quarter. Turn it into rows with columns `region`, `quarter` (`'Q1'`..`'Q4'`) and `sales`.",
        "tables": {"quarterly": {
            "columns": [("region", "STRING"), ("q1", "INT"), ("q2", "INT"), ("q3", "INT"), ("q4", "INT")],
            "rows": [["North", 100, 120, 130, 90], ["South", 80, 95, 110, 140], ["West", 60, 70, 65, 75]],
        }},
        "hints": ["UNION ALL four SELECTs, one per quarter.",
                  "PySpark: `F.expr(\"stack(4, 'Q1', q1, 'Q2', q2, 'Q3', q3, 'Q4', q4) as (quarter, sales)\")`.",
                  "Spark 3.4+ also has `DataFrame.unpivot()`."],
        "solution_sql": """
            SELECT region, 'Q1' AS quarter, q1 AS sales FROM quarterly
            UNION ALL SELECT region, 'Q2', q2 FROM quarterly
            UNION ALL SELECT region, 'Q3', q3 FROM quarterly
            UNION ALL SELECT region, 'Q4', q4 FROM quarterly
        """,
        "solution_pyspark": """
            result = quarterly.select(
                "region", F.expr("stack(4, 'Q1', q1, 'Q2', q2, 'Q3', q3, 'Q4', q4) as (quarter, sales)"))
        """,
    },
    {
        "id": "m12", "level": "medium", "topic": "Aggregation", "title": "Share of category revenue",
        "prompt": "For every product return `category`, `product`, `revenue` (sum of qty × unit_price) and `pct_of_category`: its share of the category's revenue in percent, rounded to 2 decimals.",
        "tables": {"order_items": ORDER_ITEMS},
        "hints": ["First aggregate revenue per product.", "Then divide by SUM(revenue) OVER (PARTITION BY category)."],
        "solution_sql": """
            WITH p AS (
                SELECT category, product, SUM(qty * unit_price) AS revenue
                FROM order_items
                GROUP BY category, product
            )
            SELECT category, product, revenue,
                   ROUND(revenue * 100.0 / SUM(revenue) OVER (PARTITION BY category), 2) AS pct_of_category
            FROM p
        """,
        "solution_pyspark": """
            p = (order_items.groupBy("category", "product")
                 .agg(F.sum(F.col("qty") * F.col("unit_price")).alias("revenue")))
            w = Window.partitionBy("category")
            result = p.withColumn("pct_of_category", F.round(F.col("revenue") * 100.0 / F.sum("revenue").over(w), 2))
        """,
    },
    {
        "id": "m13", "level": "medium", "topic": "Window functions", "title": "First and latest order",
        "prompt": "For each customer return `customer_id`, `first_order_date`, `last_order_date` and `first_order_amount` (the amount of their earliest order).",
        "tables": {"orders": ORDERS},
        "hints": ["MIN/MAX give the dates; the first amount needs ROW_NUMBER or FIRST_VALUE.",
                  "Join the per-customer min date back to orders, or rank orders by date."],
        "solution_sql": """
            WITH r AS (
                SELECT *, ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY order_date) AS rn,
                       MIN(order_date) OVER (PARTITION BY customer_id) AS first_order_date,
                       MAX(order_date) OVER (PARTITION BY customer_id) AS last_order_date
                FROM orders
            )
            SELECT customer_id, first_order_date, last_order_date, amount AS first_order_amount
            FROM r WHERE rn = 1
        """,
        "solution_pyspark": """
            w = Window.partitionBy("customer_id").orderBy("order_date")
            wall = Window.partitionBy("customer_id")
            result = (orders
                      .withColumn("rn", F.row_number().over(w))
                      .withColumn("first_order_date", F.min("order_date").over(wall))
                      .withColumn("last_order_date", F.max("order_date").over(wall))
                      .filter("rn = 1")
                      .select("customer_id", "first_order_date", "last_order_date",
                              F.col("amount").alias("first_order_amount")))
        """,
    },
    {
        "id": "m14", "level": "medium", "topic": "Joins", "title": "Bought both Milk and Bread",
        "prompt": "Return the `customer_id` of customers who have bought **both** Milk and Bread (in any orders).",
        "tables": {"orders": ORDERS, "order_items": ORDER_ITEMS},
        "hints": ["Join orders to order_items, filter product IN ('Milk','Bread').", "GROUP BY customer_id HAVING COUNT(DISTINCT product) = 2."],
        "solution_sql": """
            SELECT o.customer_id
            FROM orders o
            JOIN order_items i ON o.order_id = i.order_id
            WHERE i.product IN ('Milk', 'Bread')
            GROUP BY o.customer_id
            HAVING COUNT(DISTINCT i.product) = 2
        """,
        "solution_pyspark": """
            result = (orders.join(order_items, "order_id")
                      .filter(F.col("product").isin("Milk", "Bread"))
                      .groupBy("customer_id")
                      .agg(F.countDistinct("product").alias("n"))
                      .filter("n = 2")
                      .select("customer_id"))
        """,
    },
    {
        "id": "m15", "level": "medium", "topic": "Window functions", "title": "3-day moving average",
        "prompt": "Return `store`, `sale_date` and `moving_avg_3d`: average revenue of the current day and the **2 previous days** for that store, rounded to 2 decimals.",
        "tables": {"daily_sales": DAILY_SALES},
        "hints": ["ROWS BETWEEN 2 PRECEDING AND CURRENT ROW.", "PySpark: `.rowsBetween(-2, 0)`."],
        "solution_sql": """
            SELECT store, sale_date,
                   ROUND(AVG(revenue) OVER (PARTITION BY store ORDER BY sale_date
                                            ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 2) AS moving_avg_3d
            FROM daily_sales
        """,
        "solution_pyspark": """
            w = Window.partitionBy("store").orderBy("sale_date").rowsBetween(-2, 0)
            result = daily_sales.select("store", "sale_date", F.round(F.avg("revenue").over(w), 2).alias("moving_avg_3d"))
        """,
    },
    {
        "id": "m16", "level": "medium", "topic": "Data quality", "title": "Duplicate emails (dirty data)",
        "prompt": "Emails were typed inconsistently (case and spaces). After **trimming and lower-casing**, return each `email` that belongs to more than one user, with `user_count`.",
        "tables": {"users": USERS},
        "hints": ["Normalise with LOWER(TRIM(email)) before grouping.", "Then HAVING COUNT(*) > 1."],
        "solution_sql": """
            SELECT LOWER(TRIM(email)) AS email, COUNT(*) AS user_count
            FROM users
            GROUP BY LOWER(TRIM(email))
            HAVING COUNT(*) > 1
        """,
        "solution_pyspark": """
            result = (users.groupBy(F.lower(F.trim("email")).alias("email"))
                      .agg(F.count("*").alias("user_count"))
                      .filter("user_count > 1"))
        """,
    },
    {
        "id": "m17", "level": "medium", "topic": "Window functions", "title": "Salary quartiles",
        "prompt": "Split all employees into 4 salary buckets with NTILE (bucket 1 = highest salaries). Return `name`, `salary`, `quartile`. Break salary ties by `emp_id`.",
        "tables": {"emp": EMP},
        "hints": ["NTILE(4) OVER (ORDER BY salary DESC, emp_id).", "With 11 rows the first 3 buckets get 3 rows and the last gets 2."],
        "solution_sql": """
            SELECT name, salary, NTILE(4) OVER (ORDER BY salary DESC, emp_id) AS quartile
            FROM emp
        """,
        "solution_pyspark": """
            w = Window.orderBy(F.desc("salary"), "emp_id")
            result = emp.select("name", "salary", F.ntile(4).over(w).alias("quartile"))
        """,
    },
    {
        "id": "m18", "level": "medium", "topic": "CTEs", "title": "Customers above average spend",
        "prompt": "Return `customer_id` and `total_spent` for customers whose total spend is **above the average customer's total spend**.",
        "tables": {"orders": ORDERS},
        "hints": ["CTE 1: total per customer. Then compare with (SELECT AVG(total_spent) FROM cte)."],
        "solution_sql": """
            WITH t AS (SELECT customer_id, SUM(amount) AS total_spent FROM orders GROUP BY customer_id)
            SELECT customer_id, total_spent
            FROM t
            WHERE total_spent > (SELECT AVG(total_spent) FROM t)
        """,
        "solution_pyspark": """
            t = orders.groupBy("customer_id").agg(F.sum("amount").alias("total_spent"))
            avg_total = t.agg(F.avg("total_spent")).first()[0]
            result = t.filter(F.col("total_spent") > avg_total)
        """,
    },
    {
        "id": "m19", "level": "medium", "topic": "Dates", "title": "Days between orders",
        "prompt": "For each order return `customer_id`, `order_id`, `order_date` and `days_since_prev`: days since that customer's previous order (NULL for their first).",
        "tables": {"orders": ORDERS},
        "hints": ["Get the previous date with LAG(order_date).",
                  "DuckDB: `DATE_DIFF('day', prev, order_date)`. Spark SQL: `DATEDIFF(order_date, prev)`.",
                  "PySpark: `F.datediff('order_date', F.lag('order_date').over(w))`."],
        "solution_sql": """
            SELECT customer_id, order_id, order_date,
                   DATE_DIFF('day', LAG(order_date) OVER (PARTITION BY customer_id ORDER BY order_date), order_date) AS days_since_prev
            FROM orders
        """,
        "solution_sql_spark": """
            SELECT customer_id, order_id, order_date,
                   DATEDIFF(order_date, LAG(order_date) OVER (PARTITION BY customer_id ORDER BY order_date)) AS days_since_prev
            FROM orders
        """,
        "solution_pyspark": """
            w = Window.partitionBy("customer_id").orderBy("order_date")
            result = orders.select("customer_id", "order_id", "order_date",
                                   F.datediff("order_date", F.lag("order_date").over(w)).alias("days_since_prev"))
        """,
    },
    {
        "id": "m20", "level": "medium", "topic": "Aggregation", "title": "Top category per customer",
        "prompt": "For each customer, return `customer_id` and the `category` they spent the most on (qty × unit_price), with `spend`. Every customer here has a single clear winner.",
        "tables": {"orders": ORDERS, "order_items": ORDER_ITEMS},
        "hints": ["Aggregate spend per (customer, category) first.", "Then ROW_NUMBER over customer ordered by spend DESC and keep 1."],
        "solution_sql": """
            WITH s AS (
                SELECT o.customer_id, i.category, SUM(i.qty * i.unit_price) AS spend
                FROM orders o JOIN order_items i ON o.order_id = i.order_id
                GROUP BY o.customer_id, i.category
            )
            SELECT customer_id, category, spend
            FROM (SELECT *, ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY spend DESC) AS rn FROM s) t
            WHERE rn = 1
        """,
        "solution_pyspark": """
            s = (orders.join(order_items, "order_id")
                 .groupBy("customer_id", "category")
                 .agg(F.sum(F.col("qty") * F.col("unit_price")).alias("spend")))
            w = Window.partitionBy("customer_id").orderBy(F.desc("spend"))
            result = s.withColumn("rn", F.row_number().over(w)).filter("rn = 1").select("customer_id", "category", "spend")
        """,
    },
    {
        "id": "m21", "level": "medium", "topic": "Strings", "title": "Explode comma-separated skills",
        "prompt": "`profiles.skills` holds comma-separated values. Return one row per (`user_id`, `skill`), with the skill trimmed.",
        "tables": {"profiles": {
            "columns": [("user_id", "INT"), ("skills", "STRING")],
            "rows": [[1, "sql, python,spark"], [2, "excel"], [3, "spark , scala"], [4, "python,sql"]],
        }},
        "hints": ["DuckDB: `UNNEST(STRING_SPLIT(skills, ','))`. Spark SQL: `EXPLODE(SPLIT(skills, ','))`.",
                  "Remember to TRIM each piece.", "PySpark: `F.explode(F.split('skills', ','))`."],
        "solution_sql": """
            SELECT user_id, TRIM(s) AS skill
            FROM (SELECT user_id, UNNEST(STRING_SPLIT(skills, ',')) AS s FROM profiles) t
        """,
        "solution_sql_spark": """
            SELECT user_id, TRIM(s) AS skill
            FROM (SELECT user_id, EXPLODE(SPLIT(skills, ',')) AS s FROM profiles) t
        """,
        "solution_pyspark": """
            result = (profiles.select("user_id", F.explode(F.split("skills", ",")).alias("skill"))
                      .withColumn("skill", F.trim("skill")))
        """,
    },
    {
        "id": "m22", "level": "medium", "topic": "Aggregation", "title": "Collect skills back into a list",
        "prompt": "Reverse of an explode: from `user_skills` return `user_id` and `skills`: a comma-separated string of that user's skills in **alphabetical order** (no spaces).",
        "tables": {"user_skills": {
            "columns": [("user_id", "INT"), ("skill", "STRING")],
            "rows": [[1, "spark"], [1, "sql"], [1, "python"], [2, "excel"], [3, "scala"], [3, "spark"]],
        }},
        "hints": ["DuckDB: `STRING_AGG(skill, ',' ORDER BY skill)`.",
                  "Spark SQL: `CONCAT_WS(',', ARRAY_SORT(COLLECT_LIST(skill)))`.",
                  "PySpark: `F.concat_ws(',', F.array_sort(F.collect_list('skill')))`."],
        "solution_sql": """
            SELECT user_id, STRING_AGG(skill, ',' ORDER BY skill) AS skills
            FROM user_skills GROUP BY user_id
        """,
        "solution_sql_spark": """
            SELECT user_id, CONCAT_WS(',', ARRAY_SORT(COLLECT_LIST(skill))) AS skills
            FROM user_skills GROUP BY user_id
        """,
        "solution_pyspark": """
            result = (user_skills.groupBy("user_id")
                      .agg(F.concat_ws(",", F.array_sort(F.collect_list("skill"))).alias("skills")))
        """,
    },
    {
        "id": "m23", "level": "medium", "topic": "Window functions", "title": "Students' best subject",
        "prompt": "For each student return `student`, `subject`, `score` for their highest-scoring subject. If a student ties, return all tied subjects.",
        "tables": {"scores": SCORES},
        "hints": ["RANK() OVER (PARTITION BY student ORDER BY score DESC) = 1 keeps ties.", "Or compare with MAX(score) OVER (PARTITION BY student)."],
        "solution_sql": """
            SELECT student, subject, score
            FROM (SELECT *, MAX(score) OVER (PARTITION BY student) AS best FROM scores) t
            WHERE score = best
        """,
        "solution_pyspark": """
            w = Window.partitionBy("student")
            result = (scores.withColumn("best", F.max("score").over(w))
                      .filter(F.col("score") == F.col("best"))
                      .select("student", "subject", "score"))
        """,
    },
    {
        "id": "m24", "level": "medium", "topic": "Window functions", "title": "Subject toppers",
        "prompt": "For each `subject`, return the `student`(s) with the top score and the `score`. Ties must all be returned.",
        "tables": {"scores": SCORES},
        "hints": ["Same pattern as before, partitioned by subject instead of student."],
        "solution_sql": """
            SELECT subject, student, score
            FROM (SELECT *, RANK() OVER (PARTITION BY subject ORDER BY score DESC) AS r FROM scores) t
            WHERE r = 1
        """,
        "solution_pyspark": """
            w = Window.partitionBy("subject").orderBy(F.desc("score"))
            result = scores.withColumn("r", F.rank().over(w)).filter("r = 1").select("subject", "student", "score")
        """,
    },
    {
        "id": "m25", "level": "medium", "topic": "Joins", "title": "Monthly active customers vs new",
        "prompt": "For each month (`month` as 1-12) return `active_customers` (distinct customers ordering that month) and `new_customers` (customers whose **first ever** order is in that month).",
        "tables": {"orders": ORDERS},
        "hints": ["Find each customer's first order month in a CTE.", "Count distinct active customers per month, and separately count first-order customers per month, then join."],
        "solution_sql": """
            WITH firsts AS (
                SELECT customer_id, MONTH(MIN(order_date)) AS first_month FROM orders GROUP BY customer_id
            ),
            active AS (
                SELECT MONTH(order_date) AS month, COUNT(DISTINCT customer_id) AS active_customers
                FROM orders GROUP BY MONTH(order_date)
            )
            SELECT a.month, a.active_customers, COUNT(f.customer_id) AS new_customers
            FROM active a LEFT JOIN firsts f ON f.first_month = a.month
            GROUP BY a.month, a.active_customers
        """,
        "solution_pyspark": """
            firsts = orders.groupBy("customer_id").agg(F.month(F.min("order_date")).alias("month"))
            new = firsts.groupBy("month").agg(F.count("*").alias("new_customers"))
            active = (orders.groupBy(F.month("order_date").alias("month"))
                      .agg(F.countDistinct("customer_id").alias("active_customers")))
            result = (active.join(new, "month", "left")
                      .select("month", "active_customers", F.coalesce("new_customers", F.lit(0)).alias("new_customers")))
        """,
    },
    {
        "id": "m26", "level": "medium", "topic": "CASE WHEN", "title": "Order size buckets per customer",
        "prompt": "For each customer return `customer_id`, `small` (orders < 100), `medium` (100 to 250 inclusive) and `large` (> 250) order counts.",
        "tables": {"orders": ORDERS},
        "hints": ["SUM(CASE WHEN amount < 100 THEN 1 ELSE 0 END).", "PySpark: `F.sum(F.when(cond, 1).otherwise(0))`."],
        "solution_sql": """
            SELECT customer_id,
                   SUM(CASE WHEN amount < 100 THEN 1 ELSE 0 END) AS small,
                   SUM(CASE WHEN amount BETWEEN 100 AND 250 THEN 1 ELSE 0 END) AS medium,
                   SUM(CASE WHEN amount > 250 THEN 1 ELSE 0 END) AS large
            FROM orders GROUP BY customer_id
        """,
        "solution_pyspark": """
            a = F.col("amount")
            result = orders.groupBy("customer_id").agg(
                F.sum(F.when(a < 100, 1).otherwise(0)).alias("small"),
                F.sum(F.when(a.between(100, 250), 1).otherwise(0)).alias("medium"),
                F.sum(F.when(a > 250, 1).otherwise(0)).alias("large"))
        """,
    },
    {
        "id": "m27", "level": "medium", "topic": "Window functions", "title": "Hire order within department",
        "prompt": "Return `dept`, `name`, `hire_date` and `prev_hire`: the name of the person hired **just before** them in the same department (NULL for the first hire).",
        "tables": {"emp": EMP},
        "hints": ["LAG(name) OVER (PARTITION BY dept ORDER BY hire_date)."],
        "solution_sql": """
            SELECT dept, name, hire_date, LAG(name) OVER (PARTITION BY dept ORDER BY hire_date) AS prev_hire
            FROM emp
        """,
        "solution_pyspark": """
            w = Window.partitionBy("dept").orderBy("hire_date")
            result = emp.select("dept", "name", "hire_date", F.lag("name").over(w).alias("prev_hire"))
        """,
    },
    {
        "id": "m28", "level": "medium", "topic": "Joins", "title": "Reconcile source vs target",
        "prompt": "A pipeline copied `source` to `target`. Return `id` and `issue` for every problem: `'missing_in_target'`, `'extra_in_target'`, or `'value_mismatch'` (same id, different amount).",
        "tables": {
            "source": {"columns": [("id", "INT"), ("amount", "DOUBLE")],
                       "rows": [[1, 100.0], [2, 200.0], [3, 300.0], [4, 400.0], [5, 500.0]]},
            "target": {"columns": [("id", "INT"), ("amount", "DOUBLE")],
                       "rows": [[1, 100.0], [2, 250.0], [4, 400.0], [6, 600.0]]},
        },
        "hints": ["A FULL OUTER JOIN on id shows all three cases.", "Use CASE on which side is NULL.",
                  "PySpark: `source.alias('s').join(target.alias('t'), 'id', 'full')`."],
        "solution_sql": """
            SELECT COALESCE(s.id, t.id) AS id,
                   CASE WHEN t.id IS NULL THEN 'missing_in_target'
                        WHEN s.id IS NULL THEN 'extra_in_target'
                        ELSE 'value_mismatch' END AS issue
            FROM source s FULL OUTER JOIN target t ON s.id = t.id
            WHERE s.id IS NULL OR t.id IS NULL OR s.amount <> t.amount
        """,
        "solution_pyspark": """
            s, t = source.alias("s"), target.alias("t")
            j = s.join(t, F.col("s.id") == F.col("t.id"), "full")
            result = (j.filter(F.col("s.id").isNull() | F.col("t.id").isNull() | (F.col("s.amount") != F.col("t.amount")))
                      .select(F.coalesce("s.id", "t.id").alias("id"),
                              F.when(F.col("t.id").isNull(), "missing_in_target")
                               .when(F.col("s.id").isNull(), "extra_in_target")
                               .otherwise("value_mismatch").alias("issue")))
        """,
    },
    {
        "id": "m29", "level": "medium", "topic": "Window functions", "title": "Cumulative share of revenue",
        "prompt": "Rank customers by total spend (highest first). Return `customer_id`, `total_spent` and `cum_pct`: running share of all revenue in percent, rounded to 2 decimals.",
        "tables": {"orders": ORDERS}, "ordered": True,
        "hints": ["Aggregate per customer, then SUM(total) OVER (ORDER BY total DESC) / SUM(total) OVER ().",
                  "Order the final output by total_spent DESC."],
        "solution_sql": """
            WITH t AS (SELECT customer_id, SUM(amount) AS total_spent FROM orders GROUP BY customer_id)
            SELECT customer_id, total_spent,
                   ROUND(SUM(total_spent) OVER (ORDER BY total_spent DESC ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) * 100.0
                         / SUM(total_spent) OVER (), 2) AS cum_pct
            FROM t
            ORDER BY total_spent DESC
        """,
        "solution_pyspark": """
            t = orders.groupBy("customer_id").agg(F.sum("amount").alias("total_spent"))
            w = Window.orderBy(F.desc("total_spent")).rowsBetween(Window.unboundedPreceding, 0)
            total = t.agg(F.sum("total_spent")).first()[0]
            result = (t.withColumn("cum_pct", F.round(F.sum("total_spent").over(w) * 100.0 / total, 2))
                      .orderBy(F.desc("total_spent")))
        """,
    },
    {
        "id": "m30", "level": "medium", "topic": "NULL handling", "title": "Null-safe comparison",
        "prompt": "Compare yesterday's and today's snapshot of `config`. Return `key` for every key whose `value` **changed**, treating NULL → NULL as unchanged and NULL → value (or value → NULL) as changed.",
        "tables": {
            "config_yesterday": {"columns": [("key", "STRING"), ("value", "STRING")],
                                 "rows": [["a", "1"], ["b", None], ["c", "3"], ["d", None], ["e", "5"]]},
            "config_today": {"columns": [("key", "STRING"), ("value", "STRING")],
                             "rows": [["a", "1"], ["b", None], ["c", None], ["d", "4"], ["e", "6"]]},
        },
        "hints": ["`<>` returns NULL when either side is NULL, so those rows disappear.",
                  "Use `IS DISTINCT FROM` (SQL) or `NOT (a <=> b)` (Spark SQL).",
                  "PySpark: `~F.col('y.value').eqNullSafe(F.col('t.value'))`."],
        "solution_sql": """
            SELECT y.key
            FROM config_yesterday y JOIN config_today t ON y.key = t.key
            WHERE y.value IS DISTINCT FROM t.value
        """,
        "solution_sql_spark": """
            SELECT y.key
            FROM config_yesterday y JOIN config_today t ON y.key = t.key
            WHERE NOT (y.value <=> t.value)
        """,
        "solution_pyspark": """
            y, t = config_yesterday.alias("y"), config_today.alias("t")
            result = (y.join(t, "key")
                      .filter(~F.col("y.value").eqNullSafe(F.col("t.value")))
                      .select("key"))
        """,
    },
]
