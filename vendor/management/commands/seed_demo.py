"""
Seed the database with MLBSL demo branches, vendor types, vendors and invoices.

Run:  python manage.py seed_demo [--clear] [--user] [--password PASS]
"""
from datetime import date, timedelta
from decimal import Decimal
import random

from django.contrib.auth.models import User
from django.conf import settings
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand

from vendor.models import Branch, Document, Vendor, VendorType, Invoice
from vendor.nepali import from_bs, to_bs


class Command(BaseCommand):
    help = "Seed demo branches, vendors and invoices for MLBSL Pro."

    def add_arguments(self, parser):
        parser.add_argument("--clear", action="store_true", help="Delete existing data first.")
        parser.add_argument("--user", default="admin", help="Superuser username.")
        parser.add_argument("--password", default="admin@123", help="Superuser password.")

    def handle(self, *args, **options):
        if options["clear"]:
            Document.objects.all().delete()
            Invoice.objects.all().delete()
            Vendor.objects.all().delete()
            VendorType.objects.all().delete()
            Branch.objects.all().delete()
            self.stdout.write("Cleared existing data.")

        branches = [
            ("KTM-01", "Kathmandu Head Office", "Putalisadak, Kathmandu", "01-4221100"),
            ("POK-02", "Pokhara Branch", "Lakeside, Kaski", "061-460100"),
            ("BIR-03", "Biratnagar Branch", "Bhadgaon Road, Morang", "021-470200"),
            ("BHW-04", "Bharatpur Branch", "Narayangarh, Chitwan", "056-520300"),
            ("DLK-05", "Dhangadhi Branch", "Attariya Road, Kailali", "091-450400"),
        ]
        type_names = [
            ("Bandwidth / IP Link", "Upstream bandwidth & transit"),
            ("Equipment & Hardware", "Routers, ONUs, switches, spares"),
            ("Office Rent & Utility", "Rent, electricity, water"),
            ("Maintenance & AMC", "Fibre, power and AMC contracts"),
            ("Services & Others", "Consultancy, marketing, misc.")
        ]
        vendor_names = {
            "Bandwidth / IP Link": ["WorldLink ISP", "Subisu Netlink", "Broadlink Telecom", "Loop Networks"],
            "Equipment & Hardware": ["Cisco Nepal", "Huawei Technologies", "TP-Link Distributor", "FiberHome Nepal"],
            "Office Rent & Utility": ["Himalaya Estate Pvt Ltd", "Nepal Electricity Authority", "Kathmandu Metropolitan"],
            "Maintenance & AMC": ["Everest Fiber Solution", "PowerGuard UPS Services", "TechMaintain AMC"],
            "Services & Others": ["Prabhu Media House", "Himalayan Consultancy", "Sagarmatha Advertising"],
        }

        type_objs, vendor_objs = {}, []
        for name, desc in type_names:
            t = VendorType.objects.create(name=name, description=desc)
            type_objs[name] = t
            for i, v in enumerate(vendor_names[name], start=1):
                vendor_objs.append(Vendor.objects.create(
                    name=v, vendor_type=t,
                    contact_person=f"Contact Person {i}",
                    phone=f"98{random.randint(1000000, 9999999)}",
                    pan_vat=f"{random.randint(100000000, 999999999)}",
                    address="Kathmandu, Nepal",
                ))

        branch_objs = [Branch.objects.create(code=c, name=n, address=a, phone=p)
                       for c, n, a, p in branches]

        frequencies = ["MONTHLY", "QUARTERLY", "HALF_YEARLY", "YEARLY", "ONE_TIME"]
        remarks = [
            "Paid via bank transfer", "Pending approval", "Payment in progress",
            "Cleared by cheque", "Partially paid - balance next month", "",
        ]

        # two fiscal years of entries, starting Baisakh 2082 (mid-Apr 2025)
        start = from_bs(2082, 1, 1)
        created = 0
        for m in range(0, 24):
            month_start = start + timedelta(days=30 * m)
            month_end = month_start + timedelta(days=29)
            for _ in range(4):
                vendor = random.choice(vendor_objs)
                branch = random.choice(branch_objs)
                amount = Decimal(random.choice([15000, 25000, 40000, 65000, 90000, 125000, 250000]))
                paid = random.choice([amount, amount, amount / 2, Decimal("0")])
                pay_from = month_end + timedelta(days=random.randint(3, 12)) if paid else None
                Invoice.objects.create(
                    branch=branch,
                    vendor=vendor,
                    from_date=month_start,
                    to_date=month_end,
                    pay_frequency=random.choice(frequencies),
                    amount=amount,
                    invoice_no=f"INV-{month_start:%y}-{created + 1:04d}",
                    pay_date_from=pay_from,
                    pay_date_to=(pay_from + timedelta(days=3)) if pay_from else None,
                    pay_amount=paid,
                    remark=random.choice(remarks),
                )
                created += 1

        # superuser
        if not User.objects.filter(username=options["user"]).exists():
            User.objects.create_superuser(options["user"], "admin@mlbsl.com", options["password"])
            self.stdout.write(self.style.SUCCESS(
                f"Superuser created -> username: {options['user']}  password: {options['password']}"
            ))

        # demo documents (skip if any already exist)
        docs_created = 0
        if not Document.objects.exists():
            manager = User.objects.filter(username=options["user"]).first()
            samples = [
                ("Bandwidth / IP transit agreement 2083/84", "CONTRACT", 1, 1, from_bs(2083, 1, 15),
                 "1 Gbps dedicated link, 24x7 NOC support, 99.9% uptime SLA."),
                ("WorldLink VAT registration certificate", "PAN_VAT", 1, 1, from_bs(2083, 2, 5),
                 "PAN/VAT copy for TDS deduction."),
                ("Pokhara office rent contract", "CONTRACT", 2, 9, from_bs(2082, 1, 12),
                 "12-month lease, renewal due Baisakh 2083."),
                ("March electricity bill - Kathmandu", "INVOICE", 1, 10, from_bs(2083, 12, 20),
                 "NEA bill for the head office rack room."),
                ("NTA ISP licence renewal", "LICENSE", 1, None, from_bs(2083, 6, 2),
                 "Class licence renewal acknowledgement from NTA."),
                ("AMC certificate - fibre spares", "REPORT", 3, 10, from_bs(2083, 7, 8),
                 "Annual maintenance contract completion report."),
            ]
            for title, dtype, bidx, vidx, doc_date, desc in samples:
                branch = branch_objs[bidx - 1] if bidx else None
                vendor = vendor_objs[vidx - 1] if vidx else None
                bs = to_bs(doc_date)
                body = (
                    f"{title}\n{'=' * 60}\n\n"
                    f"MLBSL Pro - demo document\n"
                    f"Type: {dict(Document.DOC_TYPES)[dtype]}\n"
                    f"Branch: {branch}\nVendor: {vendor}\n"
                    f"Date (BS): {bs[0]:04d}-{bs[1]:02d}-{bs[2]:02d}\n\n{desc}\n"
                ).encode("utf-8")
                doc = Document(
                    title=title, doc_type=dtype, branch=branch, vendor=vendor,
                    doc_date=doc_date, description=desc, uploaded_by=manager,
                )
                doc.file.save(f"{dtype.lower()}-{docs_created + 1}.txt", ContentFile(body), save=True)
                docs_created += 1

        self.stdout.write(self.style.SUCCESS(
            f"Seeded {len(branch_objs)} branches, {len(vendor_objs)} vendors, {created} invoices, "
            f"{docs_created} documents."
        ))
