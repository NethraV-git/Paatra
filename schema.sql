-- Paatra: scholarship & government scheme eligibility checker
-- SQLite schema. Every eligibility rule is a row, so rules can be changed,
-- versioned and audited without touching Python code.

DROP TABLE IF EXISTS rule_audit;
DROP TABLE IF EXISTS scheme_documents;
DROP TABLE IF EXISTS criteria;
DROP TABLE IF EXISTS schemes;
DROP TABLE IF EXISTS documents;

CREATE TABLE schemes (
    id             TEXT PRIMARY KEY,          -- short slug, e.g. 'csss'
    name           TEXT NOT NULL,
    ministry       TEXT NOT NULL,
    tags           TEXT NOT NULL,             -- comma separated: School, College, Women...
    states         TEXT NOT NULL DEFAULT 'ALL', -- 'ALL' or comma separated state names
    who            TEXT NOT NULL,             -- one-line summary of who it is for
    benefit        TEXT NOT NULL,
    deadline_note  TEXT NOT NULL,             -- usual application window (always verify)
    renewal_note   TEXT NOT NULL,
    apply_url      TEXT NOT NULL,             -- where to apply
    source_url     TEXT NOT NULL,             -- official guideline / scheme page
    rule_version   INTEGER NOT NULL DEFAULT 1,
    last_verified  TEXT NOT NULL,             -- YYYY-MM-DD the rules were last checked
    is_sample      INTEGER NOT NULL DEFAULT 0 -- 1 = test/sample record, hide before real use
);

-- One row per eligibility condition.
-- op: eq | neq | in | not_in | lte | lt | gte | gt
-- value: JSON. For gte/lte a JSON object keyed by category gives
--        category-wise relaxation, e.g. {"default":55,"SC":50,"ST":50}
-- kind:  'marks' rules turn into "confirm" (not fail) when results are pending.
CREATE TABLE criteria (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    scheme_id  TEXT NOT NULL REFERENCES schemes(id) ON DELETE CASCADE,
    field      TEXT NOT NULL,
    op         TEXT NOT NULL,
    value      TEXT NOT NULL,
    message    TEXT NOT NULL,   -- shown to the student when this rule fails
    label      TEXT NOT NULL,   -- shown on the scheme page as a criterion
    kind       TEXT NOT NULL DEFAULT 'general'
);

CREATE TABLE documents (
    id    TEXT PRIMARY KEY,
    name  TEXT NOT NULL
);

CREATE TABLE scheme_documents (
    scheme_id   TEXT NOT NULL REFERENCES schemes(id) ON DELETE CASCADE,
    document_id TEXT NOT NULL REFERENCES documents(id),
    PRIMARY KEY (scheme_id, document_id)
);

-- Change log so outdated rules and wrong decisions can be traced.
CREATE TABLE rule_audit (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    scheme_id  TEXT NOT NULL,
    version    INTEGER NOT NULL,
    changed_on TEXT NOT NULL,
    change     TEXT NOT NULL,
    source_url TEXT NOT NULL
);
