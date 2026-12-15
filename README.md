# ADE Practice App

Interview prep for **Azure Data Engineer** roles, running on your own machine.

- **Practice**: 90 questions (30 easy, 30 medium, 30 hard). Each one shows the input tables and the expected output. Write the answer in **SQL**, then in **PySpark**. Submit and get an instant pass or fail. Pass both to unlock the next question. Hints and reference solutions are there when you need them.
- **Interview Q&A**: a searchable bank of 166 interview questions with answers: Databricks, Spark internals and performance, Delta Lake, ADF, Synapse/ADLS, Unity Catalog, **production issues and fixes**, design scenarios, SQL, PySpark coding and project/behavioral questions. Filter by topic and mark questions as *known* or *revisit*.
- **Progress**: tracks what you've solved, saved locally.

## Install (one command)

macOS (Apple Silicon or Intel) or Linux:

```bash
curl -fsSL https://raw.githubusercontent.com/srikanthsmiles1997-maker/ade-practice-app/main/install.sh | bash
```

That's it. The installer puts everything in `~/ade-practice-app`, including a private Python and, if you don't have Java 17, a private Java runtime. Nothing is installed system-wide and it doesn't need an admin password. It opens the app in your browser when it finishes.

## Start it again later

```bash
~/ade-practice-app/start.sh
```

Then open http://localhost:8765. Stop it with `Ctrl+C`.

## Update

Run the install command again. Your progress (`~/ade-practice-app/userdata/`) is kept.

## How grading works

- SQL runs on **DuckDB** by default (instant). Switch the editor to **Spark SQL** to practise Databricks syntax.
- PySpark runs on a real local Spark 3.5. The input tables are ready as DataFrames with the same names, plus `spark`, `F`, `Window` and `T`. Assign your final DataFrame to `result`.
- Your output is compared with the expected output: same number of columns in the same order and the same rows. Column names don't matter. Row order only matters when the question says so. Numbers are compared to 2 decimal places.

## Adding your own questions

Questions live in `data/practice/*.py` and interview Q&A in `data/interview/*.py`. Copy an existing entry, then check it with:

```bash
cd ~/ade-practice-app && .venv/bin/python -m tests.validate
```
