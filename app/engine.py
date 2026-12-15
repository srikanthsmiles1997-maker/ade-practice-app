"""Execution and grading engine.

SQL answers run on DuckDB (fast, default) or Spark SQL.
PySpark answers run on a local SparkSession and must assign a DataFrame to `result`.
Expected output is computed by running the question's reference SQL on DuckDB.
"""
from __future__ import annotations

import contextlib
import datetime as dt
import decimal
import io
import math
import os
import threading
import time
import traceback

import duckdb

# Keep Python, the JVM and Spark on the same clock so timestamps round-trip exactly.
os.environ["TZ"] = "UTC"
# Spark workers must use the same Python as the app.
import sys as _sys
os.environ.setdefault("PYSPARK_PYTHON", _sys.executable)
os.environ.setdefault("PYSPARK_DRIVER_PYTHON", _sys.executable)
os.environ.setdefault("SPARK_LOCAL_IP", "127.0.0.1")
if hasattr(time, "tzset"):
    time.tzset()

RUN_TIMEOUT_SECONDS = 60
MAX_ROWS_RETURNED = 500

# ----------------------------------------------------------------------------
# Value normalisation and comparison
# ----------------------------------------------------------------------------

def _norm_value(v):
    if v is None:
        return None
    # numpy / pandas scalars
    if hasattr(v, "item") and not isinstance(v, (str, bytes)):
        try:
            v = v.item()
        except Exception:
            pass
    try:
        import pandas as pd  # noqa
        if v is pd.NaT:
            return None
    except Exception:
        pass
    if isinstance(v, bool):
        return v
    if isinstance(v, (int, decimal.Decimal)):
        return round(float(v), 2)
    if isinstance(v, float):
        if math.isnan(v):
            return None
        return round(v, 2)
    if isinstance(v, dt.datetime):
        return v.strftime("%Y-%m-%d %H:%M:%S")
    if isinstance(v, dt.date):
        return v.isoformat()
    if hasattr(v, "to_pydatetime"):
        return v.to_pydatetime().strftime("%Y-%m-%d %H:%M:%S")
    if isinstance(v, (list, tuple)):
        return tuple(_norm_value(x) for x in v)
    return str(v)


def _display_value(v):
    v = _norm_value(v)
    if isinstance(v, float) and v.is_integer():
        return int(v)
    if isinstance(v, tuple):
        return str(list(v))
    return v


def _sort_key(row):
    key = []
    for x in row:
        if x is None:
            key.append((0, "", ""))
        elif isinstance(x, tuple):
            key.append((1, "tuple", repr(x)))
        else:
            key.append((1, type(x).__name__, x))
    return tuple(key)


def _safe_sort(rows):
    try:
        return sorted(rows, key=_sort_key)
    except TypeError:
        return sorted(rows, key=lambda r: repr(r))


def compare(expected_rows, actual_rows, ordered: bool, expected_cols, actual_cols):
    """Return (passed, message)."""
    exp = [tuple(_norm_value(v) for v in r) for r in expected_rows]
    act = [tuple(_norm_value(v) for v in r) for r in actual_rows]
    if len(expected_cols) != len(actual_cols):
        return False, (f"Expected {len(expected_cols)} column(s) {expected_cols}, "
                       f"but your result has {len(actual_cols)} column(s) {actual_cols}.")
    if len(exp) != len(act):
        return False, f"Expected {len(exp)} row(s), but your result has {len(act)} row(s)."
    if ordered:
        for i, (e, a) in enumerate(zip(exp, act)):
            if e != a:
                return False, (f"Row {i + 1} differs (row order matters for this question). "
                               f"Expected {list(map(_display_value, e))}, got {list(map(_display_value, a))}.")
        return True, "Correct! Rows and order match the expected output."
    se, sa = _safe_sort(exp), _safe_sort(act)
    if se == sa:
        return True, "Correct! Your output matches the expected output."
    missing = [r for r in se if r not in sa][:3]
    extra = [r for r in sa if r not in se][:3]
    msg = "Values don't match the expected output."
    if missing:
        msg += f" Missing row(s) like {[list(map(_display_value, r)) for r in missing]}."
    if extra:
        msg += f" Unexpected row(s) like {[list(map(_display_value, r)) for r in extra]}."
    msg += " (Tip: column order matters; column names don't.)"
    return False, msg


# ----------------------------------------------------------------------------
# DuckDB
# ----------------------------------------------------------------------------

DUCK_TYPES = {
    "INT": "INTEGER", "INTEGER": "INTEGER", "BIGINT": "BIGINT", "STRING": "VARCHAR",
    "VARCHAR": "VARCHAR", "DOUBLE": "DOUBLE", "FLOAT": "DOUBLE", "DATE": "DATE",
    "TIMESTAMP": "TIMESTAMP", "BOOLEAN": "BOOLEAN", "DECIMAL": "DECIMAL(18,2)",
}


def _duck_connection(question):
    con = duckdb.connect(":memory:")
    for tname, t in question["tables"].items():
        cols = ", ".join(f'"{c}" {DUCK_TYPES[ty.upper()]}' for c, ty in t["columns"])
        con.execute(f'CREATE TABLE "{tname}" ({cols})')
        if t["rows"]:
            ph = ", ".join(["?"] * len(t["columns"]))
            con.executemany(f'INSERT INTO "{tname}" VALUES ({ph})', t["rows"])
    return con


def run_duckdb(question, sql):
    con = _duck_connection(question)
    timer = threading.Timer(RUN_TIMEOUT_SECONDS, con.interrupt)
    timer.start()
    try:
        rel = con.execute(sql)
        if rel.description is None:
            raise ValueError("Your SQL did not return a result set. End with a SELECT query.")
        cols = [d[0] for d in rel.description]
        rows = rel.fetchall()
        return cols, rows
    finally:
        timer.cancel()
        con.close()


_expected_cache: dict = {}


def expected_output(question):
    key = question["id"]
    if key not in _expected_cache:
        _expected_cache[key] = run_duckdb(question, question["solution_sql"])
    return _expected_cache[key]


# ----------------------------------------------------------------------------
# Spark
# ----------------------------------------------------------------------------

_spark = None
_spark_lock = threading.Lock()
_spark_error = None


def get_spark():
    global _spark, _spark_error
    with _spark_lock:
        if _spark is None:
            try:
                from pyspark.sql import SparkSession
                _spark = (SparkSession.builder
                          .master("local[2]")
                          .appName("ade-practice")
                          .config("spark.sql.shuffle.partitions", "2")
                          .config("spark.ui.enabled", "false")
                          .config("spark.driver.host", "127.0.0.1")
                          .config("spark.driver.bindAddress", "127.0.0.1")
                          .config("spark.ui.showConsoleProgress", "false")
                          .config("spark.driver.memory", "1g")
                          .config("spark.sql.session.timeZone", "UTC")
                          .config("spark.driver.extraJavaOptions", "-Duser.timezone=UTC")
                          .config("spark.sql.ansi.enabled", "false")
                          .getOrCreate())
                _spark.sparkContext.setLogLevel("ERROR")
            except Exception as e:  # pragma: no cover
                _spark_error = str(e)
                raise
        return _spark


def warm_spark_async():
    def _w():
        try:
            get_spark().range(1).count()
        except Exception:
            pass
    threading.Thread(target=_w, daemon=True).start()


def spark_status():
    if _spark is not None:
        return "ready"
    if _spark_error:
        return "error: " + _spark_error
    return "starting"


def _spark_schema(t):
    from pyspark.sql import types as T
    m = {
        "INT": T.IntegerType(), "INTEGER": T.IntegerType(), "BIGINT": T.LongType(),
        "STRING": T.StringType(), "VARCHAR": T.StringType(), "DOUBLE": T.DoubleType(),
        "FLOAT": T.DoubleType(), "DATE": T.DateType(), "TIMESTAMP": T.TimestampType(),
        "BOOLEAN": T.BooleanType(), "DECIMAL": T.DecimalType(18, 2),
    }
    return T.StructType([T.StructField(c, m[ty.upper()], True) for c, ty in t["columns"]])


def _convert_row(row, t):
    out = []
    for v, (_, ty) in zip(row, t["columns"]):
        ty = ty.upper()
        if v is None:
            out.append(None)
        elif ty == "DATE":
            out.append(dt.date.fromisoformat(v))
        elif ty == "TIMESTAMP":
            out.append(dt.datetime.fromisoformat(v))
        elif ty == "DECIMAL":
            out.append(decimal.Decimal(str(v)))
        elif ty in ("DOUBLE", "FLOAT"):
            out.append(float(v))
        else:
            out.append(v)
    return out


def _spark_frames(spark, question):
    frames = {}
    for tname, t in question["tables"].items():
        df = spark.createDataFrame([_convert_row(r, t) for r in t["rows"]], _spark_schema(t))
        df.createOrReplaceTempView(tname)
        frames[tname] = df
    return frames


_run_lock = threading.Lock()


def _with_spark_timeout(spark, fn):
    sc = spark.sparkContext
    group = f"run-{threading.get_ident()}-{os.urandom(4).hex()}"
    sc.setJobGroup(group, "user code", interruptOnCancel=True)
    timer = threading.Timer(RUN_TIMEOUT_SECONDS, lambda: sc.cancelJobGroup(group))
    timer.start()
    try:
        return fn()
    finally:
        timer.cancel()


def _collect(df):
    cols = df.columns
    rows = [tuple(r) for r in df.limit(100000).collect()]
    return cols, rows


def run_spark_sql(question, sql):
    with _run_lock:
        spark = get_spark()
        _spark_frames(spark, question)
        stmts = [s for s in sql.strip().rstrip(";").split(";") if s.strip()]
        if not stmts:
            raise ValueError("Write a SQL query first.")
        def go():
            df = None
            for s in stmts:
                df = spark.sql(s)
            return _collect(df)
        return _with_spark_timeout(spark, go)


def run_pyspark(question, code):
    with _run_lock:
        spark = get_spark()
        frames = _spark_frames(spark, question)
        from pyspark.sql import functions as F, Window, types as T, DataFrame
        ns = {"spark": spark, "F": F, "Window": Window, "T": T, "DataFrame": DataFrame}
        ns.update(frames)
        buf = io.StringIO()

        def go():
            with contextlib.redirect_stdout(buf):
                exec(compile(code, "<your code>", "exec"), ns)
            res = ns.get("result")
            if res is None:
                raise ValueError("Assign your final DataFrame to a variable named `result`.")
            if not isinstance(res, DataFrame):
                raise ValueError(f"`result` must be a Spark DataFrame, got {type(res).__name__}.")
            return _collect(res)

        cols, rows = _with_spark_timeout(spark, go)
        return cols, rows, buf.getvalue()


# ----------------------------------------------------------------------------
# Public API
# ----------------------------------------------------------------------------

def _clean_error(e: Exception) -> str:
    msg = str(e)
    # PySpark analysis errors are long; keep the useful head.
    if "JVM stacktrace" in msg:
        msg = msg.split("JVM stacktrace")[0]
    lines = [l for l in msg.strip().splitlines() if not l.lstrip().startswith("at ")]
    # Prefer the Python-side exception if Spark wrapped one.
    for i, l in enumerate(lines):
        if "Error:" in l and ("pyspark.errors" in l or l.startswith(("ValueError", "TypeError", "NameError"))):
            lines = lines[i:]
            break
    if len(lines) > 25:
        lines = lines[:25] + ["..."]
    return "\n".join(lines) or e.__class__.__name__


def _user_traceback(e: Exception) -> str:
    tb = traceback.extract_tb(e.__traceback__)
    user = [f for f in tb if f.filename == "<your code>"]
    loc = f" (line {user[-1].lineno})" if user else ""
    return f"{e.__class__.__name__}{loc}: {_clean_error(e)}"


def run(question, lang: str, code: str):
    """Run user code and grade it. lang in {'sql', 'sql_spark', 'pyspark'}."""
    out = {"ok": False, "columns": [], "rows": [], "stdout": "", "error": None,
           "passed": False, "message": ""}
    if not code or not code.strip():
        out["error"] = "Write some code first."
        return out
    try:
        if lang == "sql":
            cols, rows = run_duckdb(question, code)
        elif lang == "sql_spark":
            cols, rows = run_spark_sql(question, code)
        elif lang == "pyspark":
            cols, rows, stdout = run_pyspark(question, code)
            out["stdout"] = stdout[-5000:]
        else:
            raise ValueError(f"Unknown language {lang}")
    except Exception as e:
        out["error"] = _user_traceback(e) if lang == "pyspark" else _clean_error(e)
        return out
    out["ok"] = True
    out["columns"] = list(cols)
    out["rows"] = [[_display_value(v) for v in r] for r in rows[:MAX_ROWS_RETURNED]]
    out["row_count"] = len(rows)
    ecols, erows = expected_output(question)
    out["passed"], out["message"] = compare(erows, rows, question.get("ordered", False), list(ecols), list(cols))
    return out


def table_preview(question):
    tables = []
    for tname, t in question["tables"].items():
        tables.append({"name": tname,
                       "columns": [{"name": c, "type": ty.upper()} for c, ty in t["columns"]],
                       "rows": t["rows"]})
    return tables


def expected_preview(question):
    cols, rows = expected_output(question)
    if not question.get("ordered"):
        rows = _safe_sort([tuple(_norm_value(v) for v in r) for r in rows])
    return {"columns": list(cols), "rows": [[_display_value(v) for v in r] for r in rows]}
