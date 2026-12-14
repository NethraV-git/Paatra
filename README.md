# Paatra: Scholarship & Government Scheme Eligibility Checker

A web app where students enter details about their education, background and family income and see which of 10 central government scholarships they may qualify for. Every scheme gets a verdict, and each "not eligible" comes with the reason.

Built to the project synopsis: HTML/CSS/JavaScript frontend, Python + Flask backend, SQLite database.

## Run it

```bash
pip install -r requirements.txt
python init_db.py        # builds database.db (app.py also does this on first run)
python app.py            # open http://127.0.0.1:5000
python -m pytest         # runs the sample-profile tests
```

## Project structure

```
paatra/
├── app.py              Flask routes: home, scheme page, check form, results, about, JSON API
├── eligibility.py      Rule engine: profile + stored criteria → eligible / confirm / not eligible
├── db.py               SQLite connection, database build, scheme loading
├── init_db.py          Rebuilds database.db
├── schema.sql          Tables: schemes, criteria, documents, scheme_documents, rule_audit
├── seed_data.py        The 10 scholarships and their rules (edit here, then run init_db.py)
├── templates/          base, index, scheme, check, results, about (Jinja2)
├── static/style.css    Styles (light + dark mode, mobile friendly)
├── static/form.js      4-step form, hides questions that don't apply, document checklist
└── tests/              Sample student profiles and expected results (test data only)
```

## The 10 schemes

| # | Scheme | For |
|---|--------|-----|
| 1 | Central Sector Scholarship (PM-USP CSSS) | UG/PG, top 20% in Class 12 |
| 2 | NMMSS | Class 8, govt/aided schools |
| 3 | Post-Matric Scholarship for SC | Class 11+ |
| 4 | PM-YASASVI Pre-Matric | OBC/EBC/DNT, Class 9–10 |
| 5 | PM-YASASVI Top Class College | OBC/EBC/DNT at premier institutes |
| 6 | Post-Matric Scholarship for Minorities | Class 11+ |
| 7 | Post-Matric Scholarship for Students with Disabilities | Class 11 to PG |
| 8 | PM's Scholarship Scheme | Wards/widows of ex-servicemen |
| 9 | AICTE Pragati | **Women** in technical degrees |
| 10 | CBSE Single Girl Child | **Women**, Class 11–12 |

## How it answers the limitations in the synopsis

| Limitation (synopsis §2) | What Paatra does |
|---|---|
| Limited eligibility matching (no reasons) | Each failed rule has its own message, and all reasons are shown per scheme |
| Limited coverage | Schemes are data, not code: add a row in `seed_data.py` (state schemes via the `states` column) |
| Lack of source verification | Every scheme stores an official `source_url`, `apply_url` and `last_verified` date, shown on every page |
| Data privacy risks | Answers are never stored. Uploaded documents are read only by the browser (to tick off the checklist) and are never sent to the server |
| Rigid input forms | "Not sure" answers and "results pending" give a **Confirm** verdict instead of a wrong "no"; gap year is asked for college students |
| Lack of application guidance | Documents needed (with attached/missing status), usual deadline window, renewal rules and an Apply link per scheme |
| Lack of auditability | `rule_version` per scheme and a `rule_audit` table, shown on the About page |

## How a rule is stored

Each eligibility condition is one row in `criteria`:

| field | op | value | message |
|---|---|---|---|
| income | lte | 450000 | Family income must be ₹4.5 lakh a year or less |
| marks | gte | {"default":55,"SC":50,"ST":50} | Needs 55% in Class 7 (50% for SC/ST) |

Operators: `eq`, `neq`, `in`, `not_in`, `lte`, `lt`, `gte`, `gt`. A JSON object as the value gives category-wise relaxation.

**When a rule changes:** edit `seed_data.py`, raise `rule_version`, add a `rule_audit` entry with the date and source, then run `python init_db.py`.

## Important

Rules were checked against official sources on 3 Dec 2026. Income limits and amounts change (for example, the SC post-matric income limit may rise to ₹4.5 lakh), so re-verify before real use. The app helps students discover schemes. It doesn't guarantee approval or replace the official application. The profiles in `tests/` are sample data, not real students.
