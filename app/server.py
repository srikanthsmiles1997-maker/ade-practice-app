"""ADE Practice App - local web server."""
from __future__ import annotations

import json
import os
import runpy
import textwrap
import threading
import webbrowser
from pathlib import Path

from flask import Flask, abort, jsonify, request, send_from_directory

from . import engine

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
USERDATA = Path(os.environ.get("ADE_USERDATA", ROOT / "userdata"))
USERDATA.mkdir(parents=True, exist_ok=True)
PROGRESS_FILE = USERDATA / "progress.json"
LEVEL_ORDER = {"easy": 0, "medium": 1, "hard": 2}

app = Flask(__name__, static_folder=str(ROOT / "app" / "static"), static_url_path="/static")
_lock = threading.Lock()


# ---------------------------------------------------------------- data loading

def load_practice():
    qs = []
    for f in sorted((DATA / "practice").glob("*.py")):
        for q in runpy.run_path(str(f))["QUESTIONS"]:
            for k in ("prompt", "solution_sql", "solution_pyspark", "solution_sql_spark", "explanation"):
                if isinstance(q.get(k), str):
                    q[k] = textwrap.dedent(q[k]).strip()
            qs.append(q)
    qs.sort(key=lambda q: (LEVEL_ORDER[q["level"]], q["id"]))
    return qs


def load_interview():
    items = []
    for f in sorted((DATA / "interview").glob("*.py")):
        d = runpy.run_path(str(f))
        for i, it in enumerate(d["ITEMS"], 1):
            items.append({"id": f"{f.stem}-{i:03d}", "topic": d["TOPIC"],
                          **{k: (textwrap.dedent(v).strip() if isinstance(v, str) else v) for k, v in it.items()}})
    return items


PRACTICE = load_practice()
PRACTICE_BY_ID = {q["id"]: q for q in PRACTICE}
INTERVIEW = load_interview()


# ---------------------------------------------------------------- progress

def read_progress():
    if PROGRESS_FILE.exists():
        try:
            return json.loads(PROGRESS_FILE.read_text())
        except Exception:
            pass
    return {"practice": {}, "interview": {}}


def write_progress(p):
    tmp = PROGRESS_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(p, indent=1))
    tmp.replace(PROGRESS_FILE)


def q_state(p, qid):
    return p["practice"].setdefault(qid, {"sql": False, "pyspark": False, "code": {}, "hints": 0,
                                          "solution_viewed": False})


# ---------------------------------------------------------------- routes

@app.get("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


@app.get("/api/status")
def status():
    return jsonify({"spark": engine.spark_status(), "practice_count": len(PRACTICE),
                    "interview_count": len(INTERVIEW)})


@app.get("/api/practice")
def practice_list():
    p = read_progress()
    out = []
    for q in PRACTICE:
        s = p["practice"].get(q["id"], {})
        out.append({"id": q["id"], "level": q["level"], "title": q["title"], "topic": q["topic"],
                    "sql": s.get("sql", False), "pyspark": s.get("pyspark", False)})
    return jsonify(out)


@app.get("/api/practice/<qid>")
def practice_get(qid):
    q = PRACTICE_BY_ID.get(qid) or abort(404)
    p = read_progress()
    s = p["practice"].get(qid, {})
    idx = PRACTICE.index(q)
    nxt = PRACTICE[idx + 1]["id"] if idx + 1 < len(PRACTICE) else None
    prev = PRACTICE[idx - 1]["id"] if idx > 0 else None
    return jsonify({
        "id": q["id"], "level": q["level"], "title": q["title"], "topic": q["topic"],
        "prompt": q["prompt"], "ordered": q.get("ordered", False),
        "tables": engine.table_preview(q), "expected": engine.expected_preview(q),
        "hint_count": len(q.get("hints", [])),
        "hints": q.get("hints", [])[: s.get("hints", 0)],
        "state": {"sql": s.get("sql", False), "pyspark": s.get("pyspark", False),
                  "code": s.get("code", {}), "solution_viewed": s.get("solution_viewed", False)},
        "next": nxt, "prev": prev, "position": idx + 1, "total": len(PRACTICE),
    })


@app.post("/api/practice/<qid>/run")
def practice_run(qid):
    q = PRACTICE_BY_ID.get(qid) or abort(404)
    body = request.get_json(force=True)
    lang = body.get("lang", "sql")
    code = body.get("code", "")
    res = engine.run(q, lang, code)
    with _lock:
        p = read_progress()
        s = q_state(p, qid)
        key = "pyspark" if lang == "pyspark" else "sql"
        s["code"][key] = code
        if body.get("submit") and res["passed"]:
            s[key] = True
        write_progress(p)
        res["state"] = {"sql": s["sql"], "pyspark": s["pyspark"]}
    if not body.get("submit"):
        # A plain run shows the result and whether it would pass.
        res["message"] = ("Looks right. Press Submit to record it." if res["passed"]
                          else res["message"])
    return jsonify(res)


@app.post("/api/practice/<qid>/save")
def practice_save(qid):
    PRACTICE_BY_ID.get(qid) or abort(404)
    body = request.get_json(force=True)
    with _lock:
        p = read_progress()
        s = q_state(p, qid)
        s["code"][body.get("lang", "sql")] = body.get("code", "")
        write_progress(p)
    return jsonify({"ok": True})


@app.post("/api/practice/<qid>/hint")
def practice_hint(qid):
    q = PRACTICE_BY_ID.get(qid) or abort(404)
    with _lock:
        p = read_progress()
        s = q_state(p, qid)
        s["hints"] = min(s.get("hints", 0) + 1, len(q.get("hints", [])))
        write_progress(p)
        return jsonify({"hints": q.get("hints", [])[: s["hints"]], "hint_count": len(q.get("hints", []))})


@app.post("/api/practice/<qid>/solution")
def practice_solution(qid):
    q = PRACTICE_BY_ID.get(qid) or abort(404)
    with _lock:
        p = read_progress()
        q_state(p, qid)["solution_viewed"] = True
        write_progress(p)
    return jsonify({"sql": q["solution_sql"], "pyspark": q["solution_pyspark"],
                    "explanation": q.get("explanation", "")})


@app.post("/api/practice/reset")
def practice_reset():
    with _lock:
        p = read_progress()
        p["practice"] = {}
        write_progress(p)
    return jsonify({"ok": True})


@app.get("/api/interview")
def interview_list():
    p = read_progress()
    marks = p.get("interview", {})
    return jsonify([{**it, "mark": marks.get(it["id"])} for it in INTERVIEW])


@app.post("/api/interview/<iid>/mark")
def interview_mark(iid):
    body = request.get_json(force=True)
    with _lock:
        p = read_progress()
        marks = p.setdefault("interview", {})
        if body.get("mark"):
            marks[iid] = body["mark"]
        else:
            marks.pop(iid, None)
        write_progress(p)
    return jsonify({"ok": True})


def main():
    port = int(os.environ.get("ADE_PORT", "8765"))
    engine.warm_spark_async()
    url = f"http://localhost:{port}"
    print(f"\n  ADE Practice App running at {url}\n  Press Ctrl+C to stop.\n", flush=True)
    if os.environ.get("ADE_NO_BROWSER") != "1":
        threading.Timer(1.2, lambda: webbrowser.open(url)).start()
    app.run(host="127.0.0.1", port=port, debug=False, threaded=True)


if __name__ == "__main__":
    main()
