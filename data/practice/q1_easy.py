# Easy practice questions.
# Each question: tables are given as columns [(name, TYPE)] and rows (lists). Dates are ISO strings.
# Expected output = result of solution_sql on DuckDB. solution_pyspark must produce the same values.

EMPLOYEES = {
    "columns": [("emp_id", "INT"), ("name", "STRING"), ("dept_id", "INT"), ("salary", "INT"),
                ("hire_date", "DATE"), ("manager_id", "INT"), ("email", "STRING")],
    "rows": [
        [1, "Asha", 10, 95000, "2019-03-15", None, "asha@corp.com"],
        [2, "Ravi", 10, 72000, "2021-07-01", 1, "ravi@gmail.com"],
        [3, "Meera", 20, 64000, "2023-01-10", 1, "meera@corp.com"],
        [4, "John", 20, 58000, "2022-11-20", 3, "john@gmail.com"],
        [5, "Priya", 30, 81000, "2020-05-05", 1, None],
        [6, "Karan", 30, 47000, "2023-09-18", 5, "karan@yahoo.com"],
        [7, "Sara", 10, 88000, "2018-12-01", 1, "sara@corp.com"],
        [8, "Vikram", 40, 52000, "2024-02-14", 5, "vikram@gmail.com"],
        [9, "Neha", 20, 70000, "2023-06-30", 3, None],
        [10, "Arjun", None, 45000, "2024-08-01", None, "arjun@corp.com"],
    ],
}

DEPARTMENTS = {
    "columns": [("dept_id", "INT"), ("dept_name", "STRING"), ("location", "STRING")],
    "rows": [
        [10, "Engineering", "Bangalore"],
        [20, "Analytics", "Hyderabad"],
        [30, "Sales", "Mumbai"],
        [40, "HR", "Pune"],
        [50, "Legal", "Delhi"],
    ],
}

CUSTOMERS = {
    "columns": [("customer_id", "INT"), ("name", "STRING"), ("city", "STRING"), ("signup_date", "DATE")],
    "rows": [
        [101, "Anil", "Chennai", "2023-01-05"],
        [102, "Bina", "Mumbai", "2023-02-11"],
        [103, "Chetan", "Delhi", "2023-03-19"],
        [104, "Divya", "Chennai", "2023-04-22"],
        [105, "Esha", "Pune", "2023-05-30"],
        [106, "Farhan", "Mumbai", "2023-06-14"],
    ],
}

ORDERS = {
    "columns": [("order_id", "INT"), ("customer_id", "INT"), ("order_date", "DATE"),
                ("amount", "DOUBLE"), ("status", "STRING")],
    "rows": [
        [1, 101, "2024-01-03", 250.0, "DELIVERED"],
        [2, 102, "2024-01-15", 120.5, "DELIVERED"],
        [3, 101, "2024-01-20", 75.0, "CANCELLED"],
        [4, 103, "2024-02-02", 300.0, "DELIVERED"],
        [5, 101, "2024-02-10", 180.0, "SHIPPED"],
        [6, 104, "2024-02-18", 95.25, "DELIVERED"],
        [7, 102, "2024-03-01", 410.0, "DELIVERED"],
        [8, 103, "2024-03-07", 60.0, "RETURNED"],
        [9, 102, "2024-03-22", 220.0, "SHIPPED"],
        [10, 101, "2024-03-28", 99.99, "DELIVERED"],
    ],
}

PRODUCTS = {
    "columns": [("product_id", "INT"), ("product_name", "STRING"), ("category", "STRING"), ("price", "DOUBLE")],
    "rows": [
        [1, "Laptop", "Electronics", 75000.0],
        [2, "Mouse", "Electronics", 800.0],
        [3, "Desk", "Furniture", 12000.0],
        [4, "Chair", "Furniture", 6500.0],
        [5, "Pen", "Stationery", 20.0],
        [6, "Notebook", "Stationery", 60.0],
        [7, "Monitor", "Electronics", 15000.0],
        [8, "Lamp", "Furniture", 1800.0],
    ],
}

SALES = {
    "columns": [("sale_id", "INT"), ("product_id", "INT"), ("qty", "INT"), ("sale_date", "DATE")],
    "rows": [
        [1, 1, 2, "2024-04-01"], [2, 2, 10, "2024-04-01"], [3, 5, 100, "2024-04-02"],
        [4, 3, 1, "2024-04-03"], [5, 2, 5, "2024-04-05"], [6, 7, 3, "2024-04-06"],
        [7, 5, 50, "2024-04-07"], [8, 4, 4, "2024-04-08"],
    ],
}

QUESTIONS = [
    {
        "id": "e01", "level": "easy", "topic": "Filtering", "title": "Engineering team",
        "prompt": "Return `emp_id`, `name` and `salary` of every employee in department **10**.",
        "tables": {"employees": EMPLOYEES},
        "hints": ["Use a WHERE clause on `dept_id`.", "In PySpark: `employees.filter(F.col('dept_id') == 10)`."],
        "solution_sql": """
            SELECT emp_id, name, salary
            FROM employees
            WHERE dept_id = 10
        """,
        "solution_pyspark": """
            result = (employees
                      .filter(F.col("dept_id") == 10)
                      .select("emp_id", "name", "salary"))
        """,
    },
    {
        "id": "e02", "level": "easy", "topic": "Filtering", "title": "High earners hired after 2020",
        "prompt": "Find the `name` and `salary` of employees earning **more than 60000** who were hired **on or after 2021-01-01**.",
        "tables": {"employees": EMPLOYEES},
        "hints": ["Combine two conditions with AND.", "Dates can be compared with a string literal like `DATE '2021-01-01'`.",
                  "In PySpark combine conditions with `&` and wrap each in brackets."],
        "solution_sql": """
            SELECT name, salary
            FROM employees
            WHERE salary > 60000 AND hire_date >= DATE '2021-01-01'
        """,
        "solution_pyspark": """
            result = (employees
                      .filter((F.col("salary") > 60000) & (F.col("hire_date") >= F.lit("2021-01-01").cast("date")))
                      .select("name", "salary"))
        """,
    },
    {
        "id": "e03", "level": "easy", "topic": "Distinct", "title": "Cities with customers",
        "prompt": "List each distinct `city` that has at least one customer.",
        "tables": {"customers": CUSTOMERS},
        "hints": ["SELECT DISTINCT removes duplicates.", "PySpark: `.select('city').distinct()`."],
        "solution_sql": "SELECT DISTINCT city FROM customers",
        "solution_pyspark": "result = customers.select(\"city\").distinct()",
    },
    {
        "id": "e04", "level": "easy", "topic": "Aggregation", "title": "Headcount per department",
        "prompt": "Count employees in each `dept_id`. Return `dept_id` and `headcount`. Include the group for employees with no department (NULL).",
        "tables": {"employees": EMPLOYEES},
        "hints": ["GROUP BY dept_id with COUNT(*).", "NULL keys form their own group automatically.",
                  "PySpark: `.groupBy('dept_id').agg(F.count('*').alias('headcount'))`."],
        "solution_sql": """
            SELECT dept_id, COUNT(*) AS headcount
            FROM employees
            GROUP BY dept_id
        """,
        "solution_pyspark": """
            result = employees.groupBy("dept_id").agg(F.count("*").alias("headcount"))
        """,
    },
    {
        "id": "e05", "level": "easy", "topic": "Aggregation", "title": "Average salary by department",
        "prompt": "For every department that has employees (ignore NULL `dept_id`), return `dept_id` and the average salary rounded to 2 decimals as `avg_salary`.",
        "tables": {"employees": EMPLOYEES},
        "hints": ["Filter out NULL dept_id first: `WHERE dept_id IS NOT NULL`.", "Use ROUND(AVG(salary), 2)."],
        "solution_sql": """
            SELECT dept_id, ROUND(AVG(salary), 2) AS avg_salary
            FROM employees
            WHERE dept_id IS NOT NULL
            GROUP BY dept_id
        """,
        "solution_pyspark": """
            result = (employees
                      .filter(F.col("dept_id").isNotNull())
                      .groupBy("dept_id")
                      .agg(F.round(F.avg("salary"), 2).alias("avg_salary")))
        """,
    },
    {
        "id": "e06", "level": "easy", "topic": "Dates", "title": "Hired in 2023",
        "prompt": "Return `name` and `hire_date` of employees hired in the year **2023**.",
        "tables": {"employees": EMPLOYEES},
        "hints": ["YEAR(hire_date) extracts the year.", "PySpark: `F.year('hire_date') == 2023`."],
        "solution_sql": """
            SELECT name, hire_date
            FROM employees
            WHERE YEAR(hire_date) = 2023
        """,
        "solution_pyspark": """
            result = employees.filter(F.year("hire_date") == 2023).select("name", "hire_date")
        """,
    },
    {
        "id": "e07", "level": "easy", "topic": "NULL handling", "title": "Top of the org chart",
        "prompt": "Find the `name` of employees who have **no manager** (`manager_id` is NULL).",
        "tables": {"employees": EMPLOYEES},
        "hints": ["`= NULL` never matches. Use `IS NULL`.", "PySpark: `F.col('manager_id').isNull()`."],
        "solution_sql": "SELECT name FROM employees WHERE manager_id IS NULL",
        "solution_pyspark": "result = employees.filter(F.col(\"manager_id\").isNull()).select(\"name\")",
    },
    {
        "id": "e08", "level": "easy", "topic": "NULL handling", "title": "Fill missing emails",
        "prompt": "Return `emp_id` and `email` for all employees, replacing a missing email with the text `'not provided'`.",
        "tables": {"employees": EMPLOYEES},
        "hints": ["COALESCE returns the first non-NULL argument.", "PySpark: `F.coalesce(F.col('email'), F.lit('not provided'))` or `.fillna()`."],
        "solution_sql": """
            SELECT emp_id, COALESCE(email, 'not provided') AS email
            FROM employees
        """,
        "solution_pyspark": """
            result = employees.select("emp_id", F.coalesce("email", F.lit("not provided")).alias("email"))
        """,
    },
    {
        "id": "e09", "level": "easy", "topic": "Sorting", "title": "Top 3 salaries",
        "prompt": "Return the `name` and `salary` of the **3 highest-paid** employees, highest first.",
        "tables": {"employees": EMPLOYEES}, "ordered": True,
        "hints": ["ORDER BY salary DESC then LIMIT 3.", "PySpark: `.orderBy(F.desc('salary')).limit(3)`."],
        "solution_sql": """
            SELECT name, salary
            FROM employees
            ORDER BY salary DESC
            LIMIT 3
        """,
        "solution_pyspark": """
            result = employees.orderBy(F.desc("salary")).limit(3).select("name", "salary")
        """,
    },
    {
        "id": "e10", "level": "easy", "topic": "Joins", "title": "Employee with department name",
        "prompt": "Return each employee's `name` with their `dept_name`. Only include employees whose department exists in `departments`.",
        "tables": {"employees": EMPLOYEES, "departments": DEPARTMENTS},
        "hints": ["An INNER JOIN keeps only matching rows.", "PySpark: `employees.join(departments, 'dept_id')`."],
        "solution_sql": """
            SELECT e.name, d.dept_name
            FROM employees e
            JOIN departments d ON e.dept_id = d.dept_id
        """,
        "solution_pyspark": """
            result = employees.join(departments, "dept_id").select("name", "dept_name")
        """,
    },
    {
        "id": "e11", "level": "easy", "topic": "Joins", "title": "Customers who never ordered",
        "prompt": "Return `customer_id` and `name` of customers who have **never placed an order**.",
        "tables": {"customers": CUSTOMERS, "orders": ORDERS},
        "hints": ["LEFT JOIN orders and keep rows where the order side is NULL.", "Or use NOT EXISTS.",
                  "PySpark has a `left_anti` join that does exactly this."],
        "solution_sql": """
            SELECT c.customer_id, c.name
            FROM customers c
            LEFT JOIN orders o ON c.customer_id = o.customer_id
            WHERE o.order_id IS NULL
        """,
        "solution_pyspark": """
            result = customers.join(orders, "customer_id", "left_anti").select("customer_id", "name")
        """,
    },
    {
        "id": "e12", "level": "easy", "topic": "Aggregation", "title": "Total spend per customer",
        "prompt": "For each customer who placed orders, return `customer_id`, `total_amount` (sum of `amount`, all statuses) and `order_count`.",
        "tables": {"orders": ORDERS},
        "hints": ["GROUP BY customer_id with SUM and COUNT.", "PySpark: `.agg(F.sum('amount'), F.count('*'))` with aliases."],
        "solution_sql": """
            SELECT customer_id, SUM(amount) AS total_amount, COUNT(*) AS order_count
            FROM orders
            GROUP BY customer_id
        """,
        "solution_pyspark": """
            result = orders.groupBy("customer_id").agg(
                F.sum("amount").alias("total_amount"),
                F.count("*").alias("order_count"))
        """,
    },
    {
        "id": "e13", "level": "easy", "topic": "Aggregation", "title": "Repeat customers",
        "prompt": "Return the `customer_id` of customers with **more than 2 orders**, plus their `order_count`.",
        "tables": {"orders": ORDERS},
        "hints": ["Filter groups with HAVING, not WHERE.", "PySpark: aggregate first, then `.filter()` on the aggregated column."],
        "solution_sql": """
            SELECT customer_id, COUNT(*) AS order_count
            FROM orders
            GROUP BY customer_id
            HAVING COUNT(*) > 2
        """,
        "solution_pyspark": """
            result = (orders.groupBy("customer_id")
                      .agg(F.count("*").alias("order_count"))
                      .filter(F.col("order_count") > 2))
        """,
    },
    {
        "id": "e14", "level": "easy", "topic": "CASE WHEN", "title": "Salary bands",
        "prompt": "Return `name`, `salary` and `band` where band is `'High'` for salary ≥ 80000, `'Medium'` for 60000 to 79999, otherwise `'Low'`.",
        "tables": {"employees": EMPLOYEES},
        "hints": ["CASE WHEN ... THEN ... ELSE ... END.", "PySpark: `F.when(cond, 'High').when(cond2, 'Medium').otherwise('Low')`."],
        "solution_sql": """
            SELECT name, salary,
                   CASE WHEN salary >= 80000 THEN 'High'
                        WHEN salary >= 60000 THEN 'Medium'
                        ELSE 'Low' END AS band
            FROM employees
        """,
        "solution_pyspark": """
            result = employees.select(
                "name", "salary",
                F.when(F.col("salary") >= 80000, "High")
                 .when(F.col("salary") >= 60000, "Medium")
                 .otherwise("Low").alias("band"))
        """,
    },
    {
        "id": "e15", "level": "easy", "topic": "Strings", "title": "Shout the names",
        "prompt": "Return each employee's name in **upper case** as `name_upper` and the number of characters in the name as `name_len`.",
        "tables": {"employees": EMPLOYEES},
        "hints": ["UPPER() and LENGTH().", "PySpark: `F.upper`, `F.length`."],
        "solution_sql": "SELECT UPPER(name) AS name_upper, LENGTH(name) AS name_len FROM employees",
        "solution_pyspark": """
            result = employees.select(F.upper("name").alias("name_upper"), F.length("name").alias("name_len"))
        """,
    },
    {
        "id": "e16", "level": "easy", "topic": "Strings", "title": "Gmail users",
        "prompt": "Return `name` and `email` of employees whose email ends with **`@gmail.com`**.",
        "tables": {"employees": EMPLOYEES},
        "hints": ["LIKE '%@gmail.com'.", "PySpark: `F.col('email').endswith('@gmail.com')` or `.like()`."],
        "solution_sql": "SELECT name, email FROM employees WHERE email LIKE '%@gmail.com'",
        "solution_pyspark": "result = employees.filter(F.col(\"email\").endswith(\"@gmail.com\")).select(\"name\", \"email\")",
    },
    {
        "id": "e17", "level": "easy", "topic": "Dates", "title": "February orders",
        "prompt": "Return `order_id`, `order_date` and `amount` of orders placed **between 2024-02-01 and 2024-02-29** (inclusive).",
        "tables": {"orders": ORDERS},
        "hints": ["BETWEEN is inclusive on both ends.", "PySpark: `F.col('order_date').between('2024-02-01', '2024-02-29')`."],
        "solution_sql": """
            SELECT order_id, order_date, amount
            FROM orders
            WHERE order_date BETWEEN DATE '2024-02-01' AND DATE '2024-02-29'
        """,
        "solution_pyspark": """
            result = (orders.filter(F.col("order_date").between("2024-02-01", "2024-02-29"))
                      .select("order_id", "order_date", "amount"))
        """,
    },
    {
        "id": "e18", "level": "easy", "topic": "Filtering", "title": "Office supplies",
        "prompt": "Return `product_name` and `price` of products in the **Furniture** or **Stationery** categories that cost **less than 5000**.",
        "tables": {"products": PRODUCTS},
        "hints": ["Use IN ('Furniture', 'Stationery').", "PySpark: `F.col('category').isin('Furniture', 'Stationery')`."],
        "solution_sql": """
            SELECT product_name, price
            FROM products
            WHERE category IN ('Furniture', 'Stationery') AND price < 5000
        """,
        "solution_pyspark": """
            result = (products
                      .filter(F.col("category").isin("Furniture", "Stationery") & (F.col("price") < 5000))
                      .select("product_name", "price"))
        """,
    },
    {
        "id": "e19", "level": "easy", "topic": "Aggregation", "title": "Price range per category",
        "prompt": "For each `category`, return the cheapest price as `min_price`, the most expensive as `max_price`, and the number of products as `products`.",
        "tables": {"products": PRODUCTS},
        "hints": ["MIN, MAX and COUNT in one GROUP BY."],
        "solution_sql": """
            SELECT category, MIN(price) AS min_price, MAX(price) AS max_price, COUNT(*) AS products
            FROM products
            GROUP BY category
        """,
        "solution_pyspark": """
            result = products.groupBy("category").agg(
                F.min("price").alias("min_price"), F.max("price").alias("max_price"), F.count("*").alias("products"))
        """,
    },
    {
        "id": "e20", "level": "easy", "topic": "Dates", "title": "Monthly order summary",
        "prompt": "For each month of 2024 that has orders, return `order_month` (1 to 12), the number of orders as `orders`, and the number of **distinct** customers as `customers`.",
        "tables": {"orders": ORDERS},
        "hints": ["MONTH(order_date) gives the month number.", "COUNT(DISTINCT customer_id).",
                  "PySpark: `F.countDistinct('customer_id')`."],
        "solution_sql": """
            SELECT MONTH(order_date) AS order_month, COUNT(*) AS orders, COUNT(DISTINCT customer_id) AS customers
            FROM orders
            GROUP BY MONTH(order_date)
        """,
        "solution_pyspark": """
            result = (orders.groupBy(F.month("order_date").alias("order_month"))
                      .agg(F.count("*").alias("orders"), F.countDistinct("customer_id").alias("customers")))
        """,
    },
    {
        "id": "e21", "level": "easy", "topic": "Set operations", "title": "All office cities",
        "prompt": "Return one column `city` with every distinct city that appears either in `customers.city` or in `departments.location`.",
        "tables": {"customers": CUSTOMERS, "departments": DEPARTMENTS},
        "hints": ["UNION removes duplicates; UNION ALL keeps them.", "PySpark: `.union(...)` keeps duplicates, so add `.distinct()`."],
        "solution_sql": """
            SELECT city FROM customers
            UNION
            SELECT location FROM departments
        """,
        "solution_pyspark": """
            result = (customers.select("city")
                      .union(departments.select(F.col("location").alias("city")))
                      .distinct())
        """,
    },
    {
        "id": "e22", "level": "easy", "topic": "Aggregation", "title": "Orders by status",
        "prompt": "Return each order `status` with the number of orders (`order_count`) and the total amount rounded to 2 decimals (`total_amount`).",
        "tables": {"orders": ORDERS},
        "hints": ["GROUP BY status.", "ROUND(SUM(amount), 2)."],
        "solution_sql": """
            SELECT status, COUNT(*) AS order_count, ROUND(SUM(amount), 2) AS total_amount
            FROM orders
            GROUP BY status
        """,
        "solution_pyspark": """
            result = orders.groupBy("status").agg(
                F.count("*").alias("order_count"), F.round(F.sum("amount"), 2).alias("total_amount"))
        """,
    },
    {
        "id": "e23", "level": "easy", "topic": "Sorting", "title": "Sort by department then salary",
        "prompt": "Return `dept_id`, `name`, `salary` for employees that have a department, sorted by `dept_id` ascending and then `salary` **descending**.",
        "tables": {"employees": EMPLOYEES}, "ordered": True,
        "hints": ["ORDER BY accepts several columns, each with its own direction.", "PySpark: `.orderBy('dept_id', F.desc('salary'))`."],
        "solution_sql": """
            SELECT dept_id, name, salary
            FROM employees
            WHERE dept_id IS NOT NULL
            ORDER BY dept_id ASC, salary DESC
        """,
        "solution_pyspark": """
            result = (employees.filter(F.col("dept_id").isNotNull())
                      .orderBy("dept_id", F.desc("salary"))
                      .select("dept_id", "name", "salary"))
        """,
    },
    {
        "id": "e24", "level": "easy", "topic": "Joins", "title": "Products never sold",
        "prompt": "Return `product_id` and `product_name` of products that **do not appear** in `sales`.",
        "tables": {"products": PRODUCTS, "sales": SALES},
        "hints": ["NOT EXISTS or LEFT JOIN ... IS NULL.", "Beware `NOT IN` when the subquery can contain NULLs.", "PySpark: `left_anti` join."],
        "solution_sql": """
            SELECT p.product_id, p.product_name
            FROM products p
            WHERE NOT EXISTS (SELECT 1 FROM sales s WHERE s.product_id = p.product_id)
        """,
        "solution_pyspark": """
            result = products.join(sales, "product_id", "left_anti").select("product_id", "product_name")
        """,
    },
    {
        "id": "e25", "level": "easy", "topic": "Subqueries", "title": "Above the company average",
        "prompt": "Return `name` and `salary` of employees who earn **more than the average salary** of all employees.",
        "tables": {"employees": EMPLOYEES},
        "hints": ["Compare against a scalar subquery: `(SELECT AVG(salary) FROM employees)`.",
                  "PySpark: compute the average with `.first()[0]` or crossJoin an aggregated DataFrame."],
        "solution_sql": """
            SELECT name, salary
            FROM employees
            WHERE salary > (SELECT AVG(salary) FROM employees)
        """,
        "solution_pyspark": """
            avg_sal = employees.agg(F.avg("salary")).first()[0]
            result = employees.filter(F.col("salary") > avg_sal).select("name", "salary")
        """,
    },
    {
        "id": "e26", "level": "easy", "topic": "Strings", "title": "Employee labels",
        "prompt": "Return a single column `label` in the format `name (emp_id)`, for example `Asha (1)`.",
        "tables": {"employees": EMPLOYEES},
        "hints": ["CONCAT(name, ' (', emp_id, ')').", "PySpark: `F.concat(F.col('name'), F.lit(' ('), F.col('emp_id').cast('string'), F.lit(')'))`."],
        "solution_sql": "SELECT CONCAT(name, ' (', CAST(emp_id AS VARCHAR), ')') AS label FROM employees",
        "solution_sql_spark": "SELECT CONCAT(name, ' (', CAST(emp_id AS STRING), ')') AS label FROM employees",
        "solution_pyspark": """
            result = employees.select(
                F.concat(F.col("name"), F.lit(" ("), F.col("emp_id").cast("string"), F.lit(")")).alias("label"))
        """,
    },
    {
        "id": "e27", "level": "easy", "topic": "Joins", "title": "Sales revenue per product",
        "prompt": "Return `product_name` and `revenue` (sum of `qty * price`) for every product that has sales.",
        "tables": {"products": PRODUCTS, "sales": SALES},
        "hints": ["Join sales to products on product_id, then GROUP BY product_name.", "SUM(s.qty * p.price)."],
        "solution_sql": """
            SELECT p.product_name, SUM(s.qty * p.price) AS revenue
            FROM sales s
            JOIN products p ON s.product_id = p.product_id
            GROUP BY p.product_name
        """,
        "solution_pyspark": """
            result = (sales.join(products, "product_id")
                      .groupBy("product_name")
                      .agg(F.sum(F.col("qty") * F.col("price")).alias("revenue")))
        """,
    },
    {
        "id": "e28", "level": "easy", "topic": "Joins", "title": "Headcount including empty departments",
        "prompt": "Return **every** department's `dept_name` with its `headcount`. Departments with no employees should show 0.",
        "tables": {"employees": EMPLOYEES, "departments": DEPARTMENTS},
        "hints": ["Start FROM departments and LEFT JOIN employees.", "COUNT(e.emp_id) counts only non-NULL matches, so empty departments get 0."],
        "solution_sql": """
            SELECT d.dept_name, COUNT(e.emp_id) AS headcount
            FROM departments d
            LEFT JOIN employees e ON e.dept_id = d.dept_id
            GROUP BY d.dept_name
        """,
        "solution_pyspark": """
            result = (departments.join(employees, "dept_id", "left")
                      .groupBy("dept_name")
                      .agg(F.count("emp_id").alias("headcount")))
        """,
    },
    {
        "id": "e29", "level": "easy", "topic": "Filtering", "title": "Delivered or big orders",
        "prompt": "Return `order_id`, `status`, `amount` for orders that are **DELIVERED with amount over 100**, or any order with amount **over 400**.",
        "tables": {"orders": ORDERS},
        "hints": ["Use brackets to group the AND inside the OR.", "PySpark: `(a & b) | c`."],
        "solution_sql": """
            SELECT order_id, status, amount
            FROM orders
            WHERE (status = 'DELIVERED' AND amount > 100) OR amount > 400
        """,
        "solution_pyspark": """
            result = (orders.filter(((F.col("status") == "DELIVERED") & (F.col("amount") > 100)) | (F.col("amount") > 400))
                      .select("order_id", "status", "amount"))
        """,
    },
    {
        "id": "e30", "level": "easy", "topic": "Deduplication", "title": "Remove exact duplicate rows",
        "prompt": "The `raw_events` table was loaded twice by mistake. Return the rows with exact duplicates removed (all three columns).",
        "tables": {"raw_events": {
            "columns": [("event_id", "INT"), ("user_id", "INT"), ("event_type", "STRING")],
            "rows": [[1, 7, "click"], [2, 7, "view"], [1, 7, "click"], [3, 8, "click"],
                     [2, 7, "view"], [4, 9, "purchase"], [3, 8, "click"]],
        }},
        "hints": ["SELECT DISTINCT * works across all columns.", "PySpark: `.distinct()` or `.dropDuplicates()`."],
        "solution_sql": "SELECT DISTINCT event_id, user_id, event_type FROM raw_events",
        "solution_pyspark": "result = raw_events.dropDuplicates()",
    },
]
