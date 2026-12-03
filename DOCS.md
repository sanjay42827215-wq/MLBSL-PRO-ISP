# MLBSL Pro — Full Documentation

**ISP Branch, Vendor & Invoice Management** — Django 5.2 application with a
Nepali (Bikram Sambat) calendar, light/dark theme, fiscal-year filtering,
quarterly entry & reporting, a documents library and CSV/print output.

---

## Table of contents

1. [Installation & run](#1-installation--run)
2. [Screen guide](#2-screen-guide)
3. [Invoice register — field reference](#3-invoice-register--field-reference)
4. [Filters](#4-filters)
5. [Nepali (Bikram Sambat) calendar](#5-nepali-bikram-sambat-calendar)
6. [Fiscal year & quarters](#6-fiscal-year--quarters)
7. [Quarterly report, print & CSV](#7-quarterly-report-print--csv)
8. [Documents library](#8-documents-library)
9. [Theme & display toggles](#9-theme--display-toggles)
10. [Architecture & file map](#10-architecture--file-map)
11. [Commands reference](#11-commands-reference)
12. [Tests](#12-tests)
13. [FAQ / troubleshooting](#13-faq--troubleshooting)

> An in-app version of this manual lives at **`/docs/`** (sidebar → *Help & Docs*).

---

## 1. Installation & run

```bash
pip install -r requirements.txt        # Django 5.2, bikram-sambat

python manage.py migrate               # SQLite database
python manage.py generate_bs_calendar  # offline Nepali calendar table
python manage.py seed_demo             # demo data + admin user

python manage.py runserver             # http://127.0.0.1:8000
```

| | |
|---|---|
| URL | `http://127.0.0.1:8000` |
| Login | `admin` / `admin@123` (created by `seed_demo`) |
| Admin | `http://127.0.0.1:8000/admin/` (same credentials) |
| Database | `db.sqlite3` |
| Time zone | `Asia/Kathmandu` |

---

## 2. Screen guide

| Menu | Purpose |
|---|---|
| **Dashboard** `/` | KPIs for the chosen fiscal year (entries, billed, paid, balance), quarter cards, branch-wise bars, latest entries, unpaid list. |
| **Invoice Register** `/invoices/` | The main list: add / edit / delete entries, all filters, CSV export, pagination. |
| **Quarterly Report** `/report/` | Quarter, branch, vendor-type and pay-frequency summaries + vendor-wise statement; print and CSV. |
| **Documents** `/documents/` | Upload contracts, licences, scanned bills and certificates; filter by year/type/branch/vendor/date. |
| **Documents Report** `/documents/report/` | Counts + storage by doc type, branch, vendor, fiscal year and upload year; print/PDF and CSV export. |
| **Branches** `/branches/` | CRUD for ISP branches (`code`, name, address, phone, active). |
| **Vendors** `/vendors/` | CRUD for suppliers (type, contact, PAN/VAT, address) with entry count and total billed. |
| **Vendor Types** `/vendor-types/` | CRUD for vendor categories (Bandwidth, Rent, Maintenance…). |
| **Help & Docs** `/docs/` | This manual, inside the app. |
| **Django Admin** `/admin/` | Power-user backend. |

**Top bar controls:** ☰ sidebar toggle · **Date: BS + AD / BS only / AD only** · **◐ theme toggle** · user chip · Logout.

---

## 3. Invoice register — field reference

| Field | Rules |
|---|---|
| **S.N** | Running number of the current page/filter (stable while paging). |
| **Branch** | Required. ISP office that booked the expense. |
| **Vendor Type** | Filter control on the form — narrows the *Vendor Name* list. |
| **Vendor Name** | Required. Supplier being paid. |
| **From / To** | Service period, entered in the **Nepali calendar**. `To` auto-fills to the end of the selected BS month. Validation: `To ≥ From`. |
| **Quarter Entry** | Auto-set from `From` (see §6); can be overridden manually. |
| **Pay Frequency** | Monthly · Quarterly · Half Yearly · Yearly · One Time. |
| **Amount** | Invoiced amount, 2 decimals. |
| **Invoice No** | Vendor's invoice number; searchable. |
| **Pay Date From → To** | Payment window in BS; displayed as one "Pay Date" column. |
| **Pay Amount** | Amount actually paid. `Balance = Amount − Pay Amount`. Status: **Paid** (pay ≥ amount) / **Partial** / **Unpaid**. |
| **Upload Invoice** | PDF/image → `media/invoices/<year>/`, opened with the 📎 link. |
| **Remark** | Free note, shown truncated and searchable. |
| **FY / Quarter** | Derived on save from the `From` date — never typed. |

---

## 4. Filters

Available on the register (report shares year/quarter/branch/vendor type/vendor/search):

| Filter | Matches |
|---|---|
| **Filter Year** | `fiscal_year` label, e.g. `2083/84` — “All Years” shows everything |
| **Quarter** | Q1–Q4 |
| **Branch** / **Vendor Type** / **Vendor** | exact record |
| **Search** | vendor name, invoice no, branch name, remark |
| **Period From / To** | on the service-period **From** date |
| **Pay Date From / To** | on **Pay Date From** |
| **Status** | paid / partial / unpaid |

* Selects auto-submit; typing + Enter submits; **Reset** clears everything.
* Active filters appear as chips above the table.
* The **summary strip** always shows: Records · Total Amount · Pay Amount · Balance.
* **⤓ Export CSV** exports the *current* filter (all columns incl. FY, quarter, balance).
* **◫ Quarterly Report** carries the filters over.

---

## 5. Nepali (Bikram Sambat) calendar

* **Entry:** click **🗓** next to any date field, or type `yyyy-mm-dd` **in BS** and press Tab/Enter.
* **Live hint:** `AD: 2026-10-14` under the field; for the *From* date it also shows `FY 2083/84 · Q2`.
* **Display:** tables show both systems; the top-bar **Date** button cycles *BS + AD → BS only → AD only* (remembered).
* **Storage:** Gregorian `DateField`s — sorting/filtering/reporting stay standard; BS is presentation.
* **Tables:**
  * Browser: `static/vendor/js/bs-data.js`, generated by `python manage.py generate_bs_calendar --from 1990 --to 2110`
  * Server: `vendor/nepali.py` → `to_bs()`, `from_bs()`, `bs_format()`
  * Engine: `static/vendor/js/bs-calendar.js` (`window.BSCal`) — BS⇄AD, picker, fiscal-year/quarter fill
  * Source of truth: `bikram-sambat` package (data for 1901–2199 BS)
* **Today** is shown in the sidebar as `आजको मिति (BS)`.

---

## 6. Fiscal year & quarters

FY = **Baisakh 1 → Chaitra end** in the same BS year → `2083-04-14 … 2027-03` is **2083/84**.

| Quarter | BS months | Approx. AD |
|---|---|---|
| Q1 | Baisakh – Ashar | mid-Apr → mid-Jul |
| Q2 | Shrawan – Ashwin | mid-Jul → mid-Oct |
| Q3 | Kartik – Poush | mid-Oct → mid-Jan |
| Q4 | Magh – Chaitra | mid-Jan → mid-Mar |

Derived in `vendor/nepali.py::fiscal_year_of()` / `quarter_of()` and written by
`Invoice.save()` / `Document.save()`. The current quarter is highlighted on the
dashboard and report. Manual overrides on an entry are preserved.

---

## 7. Quarterly report, print & CSV

`/report/?year=2083/84&quarter=Q1&branch=…&vendor_type=…&pay_frequency=…&q=…`

* Defaults to the running fiscal year (redirects to add `?year=` if missing → shareable URLs).
* Contents: KPI cards · quarter cards · branch totals · vendor-type totals ·
  pay-frequency totals · vendor-wise statement (amount, paid, balance, paid %) · detail table.
* **🖨 Print / Save as PDF** → `/report/?…&print=1` (clean layout, `@media print` CSS).
* **⤓ Export CSV** → `/invoices/export/?…` with the same filter.

---

## 8. Documents library

`/documents/` — contracts, licences, invoice copies, PAN/VAT certificates, reports, memos.

| Field | Rules |
|---|---|
| Title | required |
| Document Type | Contract / License / Invoice Copy / PAN-VAT / Report / Memo / Other |
| Branch **or** Vendor | at least one is required |
| Document Date | optional BS date → derives the fiscal year |
| File | required on create (PDF, image, DOCX…) → `media/documents/<year>/` |
| Description | free note, searchable |
| Uploaded by / at | set automatically from the logged-in user |

Filters: fiscal year · doc type · branch · vendor · BS date range · keyword.
List shows size (`filesizeformat`), uploader and timestamp; open/edit/delete per row.
Files survive an edit unless you replace them.

### Documents report & export

| URL | Purpose |
|---|---|
| `/documents/report/` | Report screen — KPIs (documents, storage, vendors/branches covered, unlinked) plus counts **and file size** by document type, branch, vendor, fiscal year and upload year, and a full detail table |
| `/documents/report/?print=1` | Clean print layout (type & FY summaries + detail) → Print / Save as PDF |
| `/documents/export/?year=…&doc_type=…` | CSV of the current filter: S.N, title, type, branch, vendor, date (AD + BS), FY, description, file, size, uploader, timestamp, file URL |

Same filter parameters as the library (`year`, `doc_type`, `branch`, `vendor`, `q`,
`date_from`, `date_to`); the fiscal-year rows in the report are clickable links.
The detail table is capped at 300 rows on screen — use the CSV for the full list.

---

## 9. Theme & display toggles

| Control | Behaviour |
|---|---|
| **◐ theme** | light ⇄ dark; saved in `localStorage` (`mlbsl-theme`), defaults to the OS preference; no flash on load |
| **Date mode** | `bs` / `ad` / `both` stored as `mlbsl-datemode`; CSS class on `<body>` hides `.ad-part` or `.bs-part` |
| **☰ sidebar** | collapse/expand, stored as `mlbsl-sidebar` |
| **Alerts** | success/info messages auto-dismiss after 4.5 s |

Theme colours are CSS variables in `static/vendor/css/app.css`
(`:root` for light, `html[data-theme="dark"]` for dark).

---

## 10. Architecture & file map

```
manage.py
config/
  settings.py          # apps, TEMPLATES (+ vendor.context_processors), media, tz
  urls.py              # /admin/ + vendor app + media serving (DEBUG)
vendor/
  models.py            # Branch, VendorType, Vendor, Invoice, Document
  nepali.py            # BS conversion, fiscal_year_of(), quarter_of(), bs_format()
  forms.py             # InvoiceForm, DocumentForm, Branch/Vendor/Type forms (BS = hidden AD input)
  views.py             # dashboard, register+filters, report, CSV, documents, docs, master CRUD
  urls.py  admin.py  context_processors.py  tests.py (21 tests)
  templatetags/vendor_extras.py   # percentage_of, subtract, get_item
  management/commands/
    generate_bs_calendar.py       # → static/vendor/js/bs-data.js
    seed_demo.py                  # demo branches/vendors/invoices/documents + admin
templates/vendor/
  base.html login.html dashboard.html
  invoice_list.html invoice_form.html
  report.html report_print.html
  document_list.html document_form.html
  document_report.html document_report_print.html docs.html
  branch_*.html vendor_*.html vendortype_*.html confirm_delete.html
  partials/ (bs_field.html, filters.html, pagination.html, status_badge.html)
static/vendor/
  css/app.css          # design system, themes, print styles
  js/theme.js          # theme + date-mode + sidebar persistence
  js/bs-calendar.js    # BS engine, picker, FY/quarter auto-fill
  js/bs-data.js        # generated calendar table
media/invoices/<year>/   media/documents/<year>/
```

**Request flow:** `form` posts hidden ISO-AD dates → model stores `DateField` →
`save()` derives `fiscal_year`/`quarter` → views filter on those columns →
templates render both AD and BS (`bs_format` / JS `BSCal`).

---

## 11. Commands reference

| Command | Purpose |
|---|---|
| `python manage.py runserver [0.0.0.0:8080]` | start the server |
| `python manage.py migrate` | apply migrations |
| `python manage.py makemigrations vendor` | create migrations after model changes |
| `python manage.py generate_bs_calendar --from 1990 --to 2110` | rebuild the BS table |
| `python manage.py seed_demo [--clear] [--user X --password Y]` | demo data (documents included) |
| `python manage.py test vendor` | run the test suite |
| `python manage.py createsuperuser` | add an admin user |
| `python manage.py collectstatic` | build `staticfiles/` for production |
| `python manage.py check` | system checks |

---

## 12. Tests

```bash
python manage.py test vendor
```

27 tests covering:

* BS conversion anchors (`2026-04-14 → 2083-01-01`, `2026-10-14 → 2083-06-28`), round-trips
* fiscal-year / quarter derivation, balance & status maths, `ProtectedError` on referenced deletes
* login required on every page, all pages render (incl. `?print=1`)
* register filters (year, quarter, search), report default-year redirect
* full invoice create → edit → delete, invalid date range rejected, CSV headers
* document create (FY derivation, uploader, storage path), branch/vendor requirement,
  year/type/keyword filters, edit keeps the file, delete
* documents report (summaries render, year & type filters, print variant, CSV headers
  and row count, login required)
* master-data CRUD for branches, vendor types and vendors

---

## 13. FAQ / troubleshooting

| Symptom | Fix |
|---|---|
| Date won't type | Use BS `yyyy-mm-dd` or the 🗓 picker; check the `AD:` hint |
| Quarter looks wrong | It follows the **From** date; changing the date re-computes it |
| Can't delete branch/vendor | It still has invoices/documents — remove them first (FK protection) |
| Invoice/document won't open | Confirm the file exists under `media/…` and `DEBUG=True` (media served in dev) |
| Calendar shows the wrong range | Re-run `generate_bs_calendar --from 1990 --to 2110` |
| Add another admin | `python manage.py createsuperuser` |
| Production | `DEBUG=False`, set `SECRET_KEY`, `ALLOWED_HOSTS`, run `collectstatic` behind a web server |
