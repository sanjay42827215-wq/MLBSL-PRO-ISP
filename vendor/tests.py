import datetime
import os
import shutil
import tempfile

from django.contrib.auth.models import User
from django.test import TestCase, override_settings

from .models import Branch, Document, Vendor, VendorType, Invoice
from .nepali import to_bs, from_bs, bs_format, fiscal_year_of, quarter_of

# keep test uploads out of the real media/ folder
TEST_MEDIA_ROOT = tempfile.mkdtemp(prefix="mlbsl_test_media_")


def tearDownModule():
    shutil.rmtree(TEST_MEDIA_ROOT, ignore_errors=True)


class NepaliDateTests(TestCase):
    def test_known_anchors(self):
        self.assertEqual(to_bs(datetime.date(2026, 4, 14)), (2083, 1, 1))   # Baisakh 1, 2083
        self.assertEqual(to_bs(datetime.date(2023, 4, 14)), (2080, 1, 1))
        self.assertEqual(to_bs(datetime.date(2026, 10, 14)), (2083, 6, 28))  # Ashwin 28, 2083

    def test_roundtrip(self):
        d = datetime.date(2026, 8, 20)
        y, m, dd = to_bs(d)
        self.assertEqual(from_bs(y, m, dd), d)

    def test_format(self):
        self.assertTrue(bs_format(datetime.date(2026, 4, 14)).startswith("2083-01-01"))

    def test_fiscal_year_and_quarter(self):
        # Baisakh (m=1) .. Chaitra (m=12) all belong to the same FY
        self.assertEqual(fiscal_year_of(datetime.date(2026, 4, 14)), "2083/84")
        self.assertEqual(quarter_of(datetime.date(2026, 4, 14)), "Q1")     # Baisakh
        self.assertEqual(quarter_of(datetime.date(2026, 7, 15)), "Q1")     # Ashar
        self.assertEqual(quarter_of(datetime.date(2026, 8, 15)), "Q2")     # Shrawan
        self.assertEqual(quarter_of(datetime.date(2026, 11, 15)), "Q3")    # Kartik
        self.assertEqual(quarter_of(datetime.date(2027, 2, 15)), "Q4")     # Falgun


class ModelTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.branch = Branch.objects.create(code="T1", name="Test Branch")
        cls.vtype = VendorType.objects.create(name="Bandwidth")
        cls.vendor = Vendor.objects.create(name="Test Vendor", vendor_type=cls.vtype)

    def test_invoice_derives_fy_quarter_and_balance(self):
        inv = Invoice.objects.create(
            branch=self.branch, vendor=self.vendor,
            from_date=datetime.date(2026, 7, 15), to_date=datetime.date(2026, 8, 14),
            amount=1000, pay_amount=400, invoice_no="T-1",
        )
        self.assertEqual(inv.fiscal_year, "2083/84")
        self.assertEqual(inv.quarter, "Q1")
        self.assertEqual(inv.balance, 600)
        self.assertEqual(inv.status, "partial")

    def test_paid_status(self):
        inv = Invoice.objects.create(
            branch=self.branch, vendor=self.vendor,
            from_date=datetime.date(2026, 7, 15), to_date=datetime.date(2026, 8, 14),
            amount=1000, pay_amount=1000,
        )
        self.assertEqual(inv.status, "paid")

    def test_protected_deletion(self):
        Invoice.objects.create(
            branch=self.branch, vendor=self.vendor,
            from_date=datetime.date(2026, 7, 15), to_date=datetime.date(2026, 8, 14),
            amount=10, pay_amount=0,
        )
        from django.db.models import ProtectedError
        with self.assertRaises(ProtectedError):
            self.vendor.delete()


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class DocumentTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        User.objects.create_user("doctest", password="pass12345")
        cls.branch = Branch.objects.create(code="D1", name="Doc Branch")
        cls.vtype = VendorType.objects.create(name="Link")
        cls.vendor = Vendor.objects.create(name="Doc Vendor", vendor_type=cls.vtype)

    def setUp(self):
        self.client.force_login(User.objects.get(username="doctest"))

    def _payload(self, **over):
        from django.core.files.uploadedfile import SimpleUploadedFile
        data = {
            "title": "Test contract", "doc_type": "CONTRACT",
            "branch": self.branch.pk, "vendor": "",
            "doc_date": "2026-08-10", "description": "unit test doc",
            # Django's test client takes file objects inside `data`
            "file": SimpleUploadedFile("contract.txt", b"hello contract"),
        }
        data.update(over)
        return data

    def test_pages_render(self):
        for url in ["/documents/", "/documents/add/", "/docs/"]:
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_create_derives_fiscal_year(self):
        r = self.client.post("/documents/add/", self._payload())
        self.assertEqual(r.status_code, 302)
        doc = Document.objects.get(title="Test contract")
        self.assertEqual(doc.fiscal_year, "2083/84")     # Shrawan 2083
        self.assertEqual(doc.doc_date_bs[:10], "2083-04-25")
        self.assertEqual(doc.uploaded_by.username, "doctest")
        self.assertTrue(doc.file.name.startswith("documents/2026/"))

    def test_requires_branch_or_vendor(self):
        r = self.client.post("/documents/add/",
                             self._payload(branch="", vendor=""))
        self.assertEqual(r.status_code, 200)
        self.assertFalse(Document.objects.filter(title="Test contract").exists())

    def test_requires_file_on_create(self):
        r = self.client.post("/documents/add/", self._payload(file=""))
        self.assertEqual(r.status_code, 200)
        self.assertFalse(Document.objects.filter(title="Test contract").exists())

    def test_year_and_type_filters(self):
        self.client.post("/documents/add/", self._payload())
        doc = Document.objects.get(title="Test contract")

        r = self.client.get(f"/documents/?year={doc.fiscal_year}")
        self.assertContains(r, "Test contract")

        r = self.client.get("/documents/?year=1999/00")
        self.assertNotContains(r, "Test contract")

        r = self.client.get("/documents/?doc_type=LICENSE")
        self.assertNotContains(r, "Test contract")

        r = self.client.get("/documents/?q=contract")
        self.assertContains(r, "Test contract")

    def test_edit_and_delete(self):
        self.client.post("/documents/add/", self._payload())
        doc = Document.objects.get(title="Test contract")

        # edit without a new file -> the original file must be kept
        r = self.client.post(f"/documents/{doc.pk}/edit/",
                             self._payload(title="Renamed", file=""))
        self.assertEqual(r.status_code, 302)
        doc.refresh_from_db()
        self.assertEqual(doc.title, "Renamed")
        self.assertTrue(doc.file.name.endswith(".txt"))   # old file kept

        r = self.client.post(f"/documents/{doc.pk}/delete/")
        self.assertEqual(r.status_code, 302)
        self.assertFalse(Document.objects.filter(pk=doc.pk).exists())


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class DocumentReportTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        User.objects.create_user("rept", password="pass12345")
        cls.branch = Branch.objects.create(code="R1", name="Report Branch")
        cls.vtype = VendorType.objects.create(name="Link")
        cls.vendor = Vendor.objects.create(name="Report Vendor", vendor_type=cls.vtype)

        from django.core.files.base import ContentFile
        samples = [(2083, 1, 5, "CONTRACT"), (2083, 5, 12, "LICENSE"),
                   (2082, 9, 3, "REPORT")]
        for i, (y, m, d, dtype) in enumerate(samples, start=1):
            doc = Document(
                title=f"Report doc {i}", doc_type=dtype,
                branch=cls.branch, vendor=cls.vendor,
                doc_date=from_bs(y, m, d), description=f"report sample {i}",
            )
            doc.file.save(f"rdoc{i}.txt", ContentFile(b"report sample"), save=True)

    def setUp(self):
        self.client.force_login(User.objects.get(username="rept"))

    def test_report_renders_with_summaries(self):
        r = self.client.get("/documents/report/")
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Documents Report")
        self.assertContains(r, "By Document Type")
        self.assertContains(r, "By Fiscal Year")
        self.assertContains(r, "Report doc 1")

    def test_report_year_filter(self):
        r = self.client.get("/documents/report/?year=2083/84")
        self.assertContains(r, "Report doc 1")
        self.assertNotContains(r, "Report doc 3")

        r = self.client.get("/documents/report/?year=2082/83")
        self.assertContains(r, "Report doc 3")
        self.assertNotContains(r, "Report doc 1")

    def test_report_doc_type_filter(self):
        r = self.client.get("/documents/report/?doc_type=LICENSE")
        self.assertContains(r, "Report doc 2")
        self.assertNotContains(r, "Report doc 1")

    def test_print_variant(self):
        r = self.client.get("/documents/report/?print=1")
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Print / Save as PDF")
        self.assertContains(r, "Generated:")

    def test_csv_export(self):
        r = self.client.get("/documents/export/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r["Content-Type"], "text/csv; charset=utf-8")
        lines = r.content.decode("utf-8").splitlines()
        self.assertIn("Title", lines[0])
        self.assertIn("Document Date (BS)", lines[0])
        self.assertIn("Uploaded By", lines[0])
        self.assertEqual(len(lines), 4)          # header + 3 documents

    def test_report_requires_login(self):
        self.client.logout()
        self.assertEqual(self.client.get("/documents/report/").status_code, 302)
        self.assertEqual(self.client.get("/documents/export/").status_code, 302)


class ViewTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        User.objects.create_user("tester", password="pass12345")
        cls.branch = Branch.objects.create(code="V1", name="Branch")
        cls.vtype = VendorType.objects.create(name="Rent")
        cls.vendor = Vendor.objects.create(name="Vendor A", vendor_type=cls.vtype)
        Invoice.objects.create(
            branch=cls.branch, vendor=cls.vendor,
            from_date=datetime.date(2026, 4, 14), to_date=datetime.date(2026, 5, 14),
            amount=500, pay_amount=500, invoice_no="V-1",
        )

    def setUp(self):
        self.client.force_login(User.objects.get(username="tester"))

    def test_login_required(self):
        self.client.logout()
        for url in ["/", "/invoices/", "/report/", "/branches/", "/vendors/"]:
            self.assertEqual(self.client.get(url).status_code, 302)

    def test_pages_render(self):
        for url in ["/", "/invoices/", "/invoices/add/", "/report/",
                    "/branches/", "/vendor-types/", "/vendors/", "/invoices/export/"]:
            expected = 302 if url == "/report/" else 200   # report redirects to add ?year=
            self.assertEqual(self.client.get(url).status_code, expected, url)
        # ...and the redirected report renders fine
        r = self.client.get("/report/?year=2083/84")
        self.assertEqual(r.status_code, 200)

    def test_year_and_quarter_filters(self):
        r = self.client.get("/invoices/?year=2083/84")
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "V-1")
        r = self.client.get("/invoices/?year=2099/00")
        self.assertContains(r, "No invoice entries match the current filters")

        r = self.client.get("/report/?year=2083/84&quarter=Q1")
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "V-1")

    def test_report_defaults_to_current_year(self):
        r = self.client.get("/report/")
        self.assertEqual(r.status_code, 302)
        self.assertIn("year=", r.headers["Location"])

    def test_create_edit_delete(self):
        payload = {
            "branch": self.branch.pk, "vendor": self.vendor.pk,
            "from_date": "2026-08-01", "to_date": "2026-08-31",
            "pay_frequency": "MONTHLY", "amount": "1500", "invoice_no": "NEW-1",
            "pay_date_from": "2026-09-05", "pay_date_to": "2026-09-07",
            "pay_amount": "1500", "remark": "unit test", "quarter": "Q2",
        }
        r = self.client.post("/invoices/add/", payload)
        self.assertEqual(r.status_code, 302)
        inv = Invoice.objects.get(invoice_no="NEW-1")
        self.assertEqual(inv.fiscal_year, "2083/84")
        self.assertEqual(inv.quarter, "Q2")           # derived from the period
        # BS display round-trips back to the stored AD date
        y, m, d = to_bs(inv.from_date)
        self.assertEqual(from_bs(y, m, d), inv.from_date)
        self.assertEqual(inv.from_date_bs[:10], bs_format(inv.from_date)[:10])

        payload["amount"] = "1600"
        r = self.client.post(f"/invoices/{inv.pk}/edit/", payload)
        self.assertEqual(r.status_code, 302)
        inv.refresh_from_db()
        self.assertEqual(str(inv.amount), "1600.00")

        r = self.client.post(f"/invoices/{inv.pk}/delete/")
        self.assertEqual(r.status_code, 302)
        self.assertFalse(Invoice.objects.filter(invoice_no="NEW-1").exists())

    def test_invalid_date_range_rejected(self):
        payload = {
            "branch": self.branch.pk, "vendor": self.vendor.pk,
            "from_date": "2026-08-31", "to_date": "2026-08-01",
            "amount": "10", "pay_amount": "0", "quarter": "Q2",
        }
        r = self.client.post("/invoices/add/", payload)
        self.assertEqual(r.status_code, 200)
        self.assertFalse(Invoice.objects.filter(amount=10).exists())

    def test_csv_export(self):
        r = self.client.get("/invoices/export/")
        self.assertEqual(r["Content-Type"], "text/csv; charset=utf-8")
        head = r.content.decode("utf-8").splitlines()[0]
        for col in ["S.N", "Branch", "Vendor Type", "Vendor Name", "From", "To",
                    "Pay Frequency", "Amount", "Invoice No", "Pay Date From",
                    "Pay Amount", "Upload Invoice", "Remark"]:
            self.assertIn(col, head)

    def test_master_crud(self):
        r = self.client.post("/branches/add/", {"code": "NEW", "name": "New Branch",
                                                "address": "X", "phone": "1"})
        self.assertEqual(r.status_code, 302)
        self.assertTrue(Branch.objects.filter(code="NEW").exists())

        r = self.client.post("/vendor-types/add/", {"name": "Hardware", "description": "d"})
        self.assertEqual(r.status_code, 302)
        self.assertTrue(VendorType.objects.filter(name="Hardware").exists())

        r = self.client.post("/vendors/add/", {
            "name": "New Vendor", "vendor_type": VendorType.objects.first().pk,
            "contact_person": "c", "phone": "p", "email": "", "pan_vat": "",
            "address": "a"})
        self.assertEqual(r.status_code, 302)
        self.assertTrue(Vendor.objects.filter(name="New Vendor").exists())
