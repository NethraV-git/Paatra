"""Paatra — Scholarship & Government Scheme Eligibility Checker (Flask app).

Run:  python app.py      then open http://127.0.0.1:5000
Student answers are processed per request and never stored.
"""
import os

from flask import Flask, abort, jsonify, redirect, render_template, request, url_for

import db
from eligibility import evaluate_all

app = Flask(__name__)

STATES = ["Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chhattisgarh", "Goa", "Gujarat",
          "Haryana", "Himachal Pradesh", "Jharkhand", "Karnataka", "Kerala", "Madhya Pradesh",
          "Maharashtra", "Manipur", "Meghalaya", "Mizoram", "Nagaland", "Odisha", "Punjab", "Rajasthan",
          "Sikkim", "Tamil Nadu", "Telangana", "Tripura", "Uttar Pradesh", "Uttarakhand", "West Bengal",
          "Andaman and Nicobar Islands", "Chandigarh", "Dadra and Nagar Haveli and Daman and Diu", "Delhi",
          "Jammu and Kashmir", "Ladakh", "Lakshadweep", "Puducherry"]

YN = [("y", "Yes"), ("n", "No")]
LEVELS = [("c8", "Class 8"), ("c9", "Class 9"), ("c10", "Class 10"), ("c11", "Class 11"), ("c12", "Class 12"),
          ("dip", "Diploma / ITI / Polytechnic"), ("ug1", "UG – 1st year"), ("ug2", "UG – 2nd year"),
          ("ug3", "UG – 3rd year or later"), ("pg", "Postgraduate (PG)"), ("phd", "PhD")]

# The form. `show` is a key the browser script uses to hide questions that don't apply.
FIELDS = [
    # step, name, label, type, options, hint, show-condition
    (1, "citizen", "Are you an Indian citizen?", "seg", YN, "", ""),
    (1, "state", "State / UT you live in", "select", [(s, s) for s in STATES], "", ""),
    (1, "gender", "Gender", "seg", [("f", "Female"), ("m", "Male"), ("o", "Other")], "", ""),
    (1, "category", "Category", "select", [("GEN", "General"), ("EWS", "EWS"), ("SC", "SC"), ("ST", "ST"),
                                           ("OBC", "OBC (non-creamy layer)"), ("EBC", "EBC"),
                                           ("DNT", "DNT / Nomadic tribe")], "", ""),
    (1, "religion", "Religion", "select", [("none", "Hindu / other / prefer not to say"), ("muslim", "Muslim"),
                                           ("christian", "Christian"), ("sikh", "Sikh"), ("buddhist", "Buddhist"),
                                           ("jain", "Jain"), ("parsi", "Parsi")],
     "Used only for the minority scholarship.", ""),
    (1, "disability", "Disability %", "number", None, "Enter 0 if none.", ""),
    (1, "udid", "Do you have a UDID card?", "seg", YN, "", "dis40"),
    (1, "esm", "Are you the ward or widow of an ex-serviceman or ex-Coast Guard?", "seg", YN, "", ""),
    (2, "level", "What are you studying now?", "select", LEVELS, "", ""),
    (2, "school", "Type of school", "select", [("gov", "Government"), ("aided", "Government-aided"),
                                               ("private", "Private"), ("central", "KV / JNV / Sainik")], "", "school"),
    (2, "board", "School board", "seg", [("cbse", "CBSE"), ("other", "Other")], "", "senior"),
    (2, "marks", "Marks in your last exam (%)", "number", None,
     "Class 8 students: Class 7 marks. UG students: Class 12 marks.", ""),
    (2, "results_pending", "Are your latest results still pending?", "seg", YN,
     "If yes, mark-based rules are shown as ‘confirm’ instead of failing.", ""),
    (2, "class10", "Class 10 marks (%)", "number", None, "", "senior"),
    (2, "top80", "Were you above the 80th percentile in your Class 12 board stream?", "seg",
     [("y", "Yes"), ("n", "No"), ("u", "Not sure")],
     "Each board publishes its cut-off: it means you scored better than 80% of students who passed.", "ugpg"),
    (2, "institution", "Your institution", "select", [("premier", "Premier (IIT, IIM, AIIMS, NIT, IIIT…)"),
                                                      ("aicte", "AICTE-approved technical college"),
                                                      ("other", "Other college / university")], "", "college"),
    (2, "regular", "Is it a regular, full-time course?", "seg", YN, "", "college"),
    (2, "gap_year", "Did you take a gap year?", "seg", YN,
     "Most central schemes allow a gap, but some ask for a gap certificate.", "college"),
    (2, "other_scholarship", "Are you already getting another scholarship or stipend?", "seg", YN, "", ""),
    (3, "income", "Total family income per year (₹)", "number", None,
     "Parents’/guardians’ income from all sources, as on your income certificate.", ""),
    (3, "only_child", "Are you your parents’ only child?", "seg", YN, "", "female"),
]
STEPS = ["About you", "Your studies", "Family income", "Documents"]
NUMBER_LIMITS = {"disability": (0, 100), "marks": (0, 100), "class10": (0, 100), "income": (0, 10**9)}


def get_con():
    if not os.path.exists(db.DB_PATH):
        db.init_db()
    return db.connect()


def schemes():
    con = get_con()
    try:
        return db.load_schemes(con)
    finally:
        con.close()


def read_profile(form):
    profile = {name: (form.get(name) or "").strip() for _, name, *_ in FIELDS}
    errors = []
    for name, (lo, hi) in NUMBER_LIMITS.items():
        v = profile.get(name)
        if v:
            try:
                if not lo <= float(v) <= hi:
                    raise ValueError
            except ValueError:
                errors.append(f"Check the value entered for {name.replace('_', ' ')}.")
    for name in ("citizen", "gender", "category", "level", "income"):
        if not profile.get(name):
            errors.append(f"Please answer: {next(l for _, n, l, *_ in FIELDS if n == name)}")
    return profile, errors


@app.route("/")
def index():
    tag = request.args.get("tag", "All")
    items = [s for s in schemes() if tag == "All" or tag in s["tags"]]
    return render_template("index.html", schemes=items, tag=tag,
                           tags=["All", "School", "Class 11+", "College", "Women"])


@app.route("/scheme/<sid>")
def scheme(sid):
    s = next((x for x in schemes() if x["id"] == sid), None)
    if not s:
        abort(404)
    return render_template("scheme.html", s=s)


@app.route("/check", methods=["GET", "POST"])
def check():
    all_schemes = schemes()
    focus = request.values.get("focus", "")
    if request.method == "GET":
        return render_template("check.html", fields=FIELDS, steps=STEPS, focus=focus, values={},
                               errors=[], schemes=all_schemes, docs=all_docs(all_schemes))
    profile, errors = read_profile(request.form)
    if errors:
        return render_template("check.html", fields=FIELDS, steps=STEPS, focus=focus, values=profile,
                               errors=errors, schemes=all_schemes, docs=all_docs(all_schemes)), 400
    attached = set(request.form.getlist("doc"))
    results = evaluate_all(all_schemes, profile, attached)
    if focus:
        results.sort(key=lambda r: r["scheme"]["id"] != focus)
    return render_template("results.html", results=results, focus=focus, profile=profile,
                           count=sum(r["status"] == "eligible" for r in results),
                           maybe=sum(r["status"] == "check" for r in results))


def all_docs(all_schemes):
    seen = {}
    for s in all_schemes:
        for d in s["documents"]:
            seen[d["id"]] = d["name"]
    return seen


@app.route("/about")
def about():
    con = get_con()
    try:
        audit = db.load_audit(con)
    finally:
        con.close()
    return render_template("about.html", audit=audit)


# --- JSON API (useful for a mobile app or testing) ---
@app.route("/api/schemes")
def api_schemes():
    return jsonify(schemes())


@app.route("/api/check", methods=["POST"])
def api_check():
    data = request.get_json(silent=True) or {}
    profile, errors = read_profile(data)
    if errors:
        return jsonify({"errors": errors}), 400
    results = evaluate_all(schemes(), profile, set(data.get("docs", [])))
    return jsonify([{"scheme": r["scheme"]["id"], "name": r["scheme"]["name"], "status": r["status"],
                     "reasons": r["reasons"], "confirm": r["confirm"]} for r in results])


@app.errorhandler(404)
def not_found(_):
    return redirect(url_for("index"))


if __name__ == "__main__":
    if not os.path.exists(db.DB_PATH):
        db.init_db()
        print("Created database.db")
    app.run(debug=True)
