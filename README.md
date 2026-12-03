# MLBSL Pro — ISP Branch, Vendor & Invoice Management

A full Django CRUD application for managing ISP branches, vendors and their invoices,
with a **Nepali (Bikram Sambat) calendar**, **light/dark theme toggle**, **fiscal-year
filtering**, **quarterly entry & reporting**, invoice uploads and CSV export.

---

## Quick start

```bash
pip install -r requirements.txt      # Django 5.2 + bikram-sambat

python manage.py migrate             # create the SQLite database
python manage.py generate_bs_calendar  # build the offline Nepali calendar (static/vendor/js/bs-data.js)
python manage.py seed_demo           # demo branches/vendors/invoices + admin user

python manage.py runserver            # http://127.0.0.1:8000
```

**Login:** `admin` / `admin@123` (created by `seed_demo`; Django admin at `/admin/`)

> `seed_demo --clear` re-seeds from scratch, `--user` / `--password` change the admin login.

## Vercel deployment

SQLite is used for local development only; Vercel's function filesystem is not a
persistent database. Configure a managed PostgreSQL database and set these
environment variables in the Vercel project:

* `DATABASE_URL` — the database provider's PostgreSQL connection URL
* `SECRET_KEY` — a long, randomly generated Django secret
* `DEBUG` — `false`

Run `python manage.py migrate` against that same database before using the app,
then create an admin user with `python manage.py createsuperuser`. The app will
keep using local SQLite when `DATABASE_URL` is unset outside Vercel.

---

## Features

| Area | What you get |
|------|--------------|
| **Dashboard** | KPIs (entries, billed, paid, balance), quarter summary, branch-wise bars, recent entries, fiscal-year switch |
| **Invoice register** | Full CRUD with the register columns: S.N, Branch, Vendor Type, Vendor Name, From, To, Pay Frequency, Amount, Invoice No, Pay Date From (From → To), Pay Amount, Upload Invoice, Remark |
| **Filters** | **Filter Year (FY)**, Quarter, Branch, Vendor Type, Vendor, free-text search, Period From/To, Pay Date From/To, payment status |
| **Nepali calendar** | Every date is entered in **BS** via a popup calendar (offline table 1990–2110 BS) and stored internally as AD; both dates are shown in tables |
| **Theme toggle** | Light / dark mode (persisted, follows system preference), plus a **Date: BS + AD / BS only / AD only** display toggle |
| **Quarterly entry** | Fiscal year + quarter are auto-derived from the period start (Q1 Baisakh–Ashar … Q4 Magh–Chaitra) and stay editable |
| **Quarterly report** | Quarter cards, branch / vendor-type / frequency breakdowns, vendor-wise statement (amount, paid, balance, %), printable & CSV export |
| **Master data** | CRUD for Branches, Vendors and Vendor Types (protected against deletion while invoices exist) |
| **Documents** | Upload & manage contracts, licences, scanned bills and certificates — linked to a branch or vendor, with fiscal-year/type/branch/vendor/date-range filters, file size, uploader and timestamp |
| **Documents Report** | Counts + storage by document type, branch, vendor, fiscal year and upload year, with print/PDF and CSV export (`/documents/report/`) |
| **Docs** | Full in-app user manual at `/docs/` (plus `DOCS.md` in the project root) |
| **Uploads** | Invoice PDF/image uploads served from `media/invoices/<year>/` |
| **Auth** | Login required for every page; themed login screen |

### Nepali calendar logic

* `vendor/nepali.py` — server-side AD ⇄ BS conversion, `fiscal_year_of()`, `quarter_of()` (uses `bikram-sambat`).
* `static/vendor/js/bs-data.js` — generated table used by the browser (`python manage.py generate_bs_calendar`).
* `static/vendor/js/bs-calendar.js` — conversion engine, date-picker popup, auto quarter/fiscal-year fill, "To" date defaults to the end of the selected BS month.
* Dates are always stored as Gregorian `DateField`s; BS values are presentation only, so Django filtering/ordering keeps working.

### Fiscal year & quarters

The Nepali fiscal year runs **Baisakh 1 → Chaitra end** inside the same BS year
(`2083-04-14 … 2027-03` = **2083/84**), split into:

| Quarter | BS months | Approx. AD |
|---------|-----------|------------|
| Q1 | Baisakh – Ashar | mid-Apr – mid-Jul |
| Q2 | Shrawan – Ashwin | mid-Jul – mid-Oct |
| Q3 | Kartik – Poush | mid-Oct – mid-Jan |
| Q4 | Magh – Chaitra | mid-Jan – mid-Mar |

---

## Project layout

```
manage.py
config/                 # settings, urls
vendor/
  models.py             # Branch, VendorType, Vendor, Invoice, Document
  nepali.py             # BS date helpers, FY + quarter derivation
  forms.py              # forms (BS date fields rendered as hidden AD inputs)
  views.py              # dashboard, register + filters, report, CSV, documents, documents report, docs, master CRUD
  urls.py
  admin.py
  context_processors.py # global stats + Nepali today
  templatetags/vendor_extras.py
  management/commands/
    generate_bs_calendar.py
    seed_demo.py
  tests.py              # 27 unit/integration tests
templates/vendor/       # pages + partials (filters, BS date field, pagination)
static/vendor/           # app.css (theme), bs-data.js, bs-calendar.js, theme.js, app.js
media/invoices/          # uploaded invoices
media/documents/         # uploaded documents
DOCS.md                  # full documentation (also at /docs/)
```

## Useful URLs

| URL | Page |
|-----|------|
| `/` | Dashboard (FY filter) |
| `/invoices/` | Invoice register (all filters) |
| `/invoices/add/`, `/invoices/<id>/edit/`, `/invoices/<id>/delete/` | CRUD |
| `/invoices/export/` | CSV export of the current filter |
| `/report/?year=2083/84&quarter=Q1` | Quarterly report (+ `&print=1`) |
| `/documents/` | Documents library (upload, filter, download) |
| `/documents/report/` | Documents report (+ `&print=1`, `/documents/export/` for CSV) |
| `/docs/` | In-app help & documentation |
| `/branches/`, `/vendors/`, `/vendor-types/` | Master data CRUD |
| `/admin/` | Django admin |

## Documentation

* **In-app manual:** `http://127.0.0.1:8000/docs/` (sidebar → *Help & Docs*)
* **Full docs:** [`DOCS.md`](DOCS.md) — setup, field reference, filters, Nepali calendar,
  fiscal year/quarters, report & CSV, documents module, architecture, commands, tests, FAQ

## Tests

```bash
python manage.py test vendor
```

Covers BS conversion anchors, fiscal-year/quarter derivation, protected deletes,
login redirects, filters, report defaults, CSV headers, full CRUD and the
documents module (upload, requirement rules, filters, edit/delete) and the\ndocuments report (summaries, year/type filters, print variant, CSV export).
