# JobTrail
Students share hiring links; everyone can search them and track applications
(saved → applied → interview → offer) with a live stats chart.

**Stack:** Flask + SQLite (REST API) · vanilla JS (fetch, debounce, canvas chart) · HTML/CSS (responsive, dark mode)

## Run
    pip install -r requirements.txt
    python app.py        # http://127.0.0.1:5000
    pytest               # API tests

## API
| Method | Route | Purpose |
|---|---|---|
| GET | /api/jobs?q=&type=&page= | search + filter + pagination |
| POST | /api/jobs | share a link (validated, duplicate-safe) |
| PATCH | /api/jobs/<id>/status | track an application |
| GET | /api/tracker, /api/stats | board + funnel stats |

## Design notes
App-factory pattern, parameterized SQL (no injection), output escaping (no XSS),
UNIQUE constraint on links, proper status codes (400/404/409).
