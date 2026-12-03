"""Models for MLBSL Pro - ISP Branch, Vendor & Invoice Management."""
from django.db import models
from django.urls import reverse

from .nepali import bs_format, fiscal_year_of, quarter_of


class Branch(models.Model):
    """ISP branch / office."""

    code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=120)
    address = models.CharField(max_length=255, blank=True)
    phone = models.CharField(max_length=30, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"{self.code} - {self.name}"

    def get_absolute_url(self):
        return reverse("vendor:branch_list")


class VendorType(models.Model):
    """Category of vendor (Bandwidth/Link, Rent, Electricity, Maintenance ...)."""

    name = models.CharField(max_length=80, unique=True)
    description = models.CharField(max_length=255, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "vendor types"

    def __str__(self):
        return self.name


class Vendor(models.Model):
    """Vendor / supplier of an ISP."""

    name = models.CharField(max_length=150)
    vendor_type = models.ForeignKey(
        VendorType, on_delete=models.PROTECT, related_name="vendors"
    )
    contact_person = models.CharField(max_length=100, blank=True)
    phone = models.CharField(max_length=30, blank=True)
    email = models.EmailField(blank=True)
    pan_vat = models.CharField(max_length=30, blank=True, verbose_name="PAN/VAT")
    address = models.CharField(max_length=255, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("vendor:vendor_list")


class InvoiceQuerySet(models.QuerySet):
    def filter_year(self, year):
        if year:
            return self.filter(fiscal_year=year)
        return self

    def filter_quarter(self, quarter):
        if quarter:
            return self.filter(quarter=quarter)
        return self


class Invoice(models.Model):
    """The main register row: branch / vendor / period / invoice / payment."""

    PAY_FREQUENCIES = [
        ("MONTHLY", "Monthly"),
        ("QUARTERLY", "Quarterly"),
        ("HALF_YEARLY", "Half Yearly"),
        ("YEARLY", "Yearly"),
        ("ONE_TIME", "One Time"),
    ]
    QUARTERS = [
        ("Q1", "Q1 (Baisakh - Ashar)"),
        ("Q2", "Q2 (Shrawan - Ashwin)"),
        ("Q3", "Q3 (Kartik - Poush)"),
        ("Q4", "Q4 (Magh - Chaitra)"),
    ]

    branch = models.ForeignKey(Branch, on_delete=models.PROTECT, related_name="invoices")
    vendor = models.ForeignKey(Vendor, on_delete=models.PROTECT, related_name="invoices")

    from_date = models.DateField(verbose_name="From")
    to_date = models.DateField(verbose_name="To")

    pay_frequency = models.CharField(
        max_length=20, choices=PAY_FREQUENCIES, default="MONTHLY"
    )
    amount = models.DecimalField(max_digits=14, decimal_places=2, default=0)

    invoice_no = models.CharField(max_length=60, blank=True, verbose_name="Invoice No")
    pay_date_from = models.DateField(null=True, blank=True, verbose_name="Pay Date From")
    pay_date_to = models.DateField(null=True, blank=True, verbose_name="Pay Date To")
    pay_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0)

    upload_invoice = models.FileField(
        upload_to="invoices/%Y/", blank=True, null=True, verbose_name="Upload Invoice"
    )
    remark = models.CharField(max_length=255, blank=True)

    fiscal_year = models.CharField(max_length=9, db_index=True, editable=False)
    quarter = models.CharField(max_length=2, choices=QUARTERS, default="Q1", db_index=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = InvoiceQuerySet.as_manager()

    class Meta:
        ordering = ["-from_date", "-id"]

    def __str__(self):
        return f"{self.invoice_no or 'INV'} | {self.vendor} | {self.branch}"

    def get_absolute_url(self):
        return reverse("vendor:invoice_list")

    def save(self, *args, **kwargs):
        # Fiscal year + quarter are always derived from the service period start.
        if self.from_date:
            self.fiscal_year = fiscal_year_of(self.from_date)
            self.quarter = quarter_of(self.from_date)
        super().save(*args, **kwargs)

    # ---- display helpers -------------------------------------------------
    @property
    def balance(self):
        return (self.amount or 0) - (self.pay_amount or 0)

    @property
    def from_date_bs(self):
        return bs_format(self.from_date)

    @property
    def to_date_bs(self):
        return bs_format(self.to_date)

    @property
    def pay_date_from_bs(self):
        return bs_format(self.pay_date_from)

    @property
    def pay_date_to_bs(self):
        return bs_format(self.pay_date_to)

    @property
    def status(self):
        if not self.pay_amount:
            return "unpaid"
        if self.pay_amount >= self.amount:
            return "paid"
        return "partial"

    @property
    def period(self):
        return f"{self.from_date:%Y-%m-%d} to {self.to_date:%Y-%m-%d}"


class Document(models.Model):
    """Supporting documents: contracts, licences, scanned bills, certificates..."""

    DOC_TYPES = [
        ("CONTRACT", "Contract / Agreement"),
        ("LICENSE", "License / Registration"),
        ("INVOICE", "Invoice Copy"),
        ("PAN_VAT", "PAN / VAT Certificate"),
        ("REPORT", "Report"),
        ("MEMO", "Memo / Letter"),
        ("OTHER", "Other"),
    ]

    title = models.CharField(max_length=160)
    doc_type = models.CharField(max_length=20, choices=DOC_TYPES, default="OTHER")
    branch = models.ForeignKey(
        Branch, on_delete=models.SET_NULL, null=True, blank=True, related_name="documents"
    )
    vendor = models.ForeignKey(
        Vendor, on_delete=models.SET_NULL, null=True, blank=True, related_name="documents"
    )
    doc_date = models.DateField(null=True, blank=True, verbose_name="Document Date")
    file = models.FileField(upload_to="documents/%Y/", verbose_name="File")
    description = models.CharField(max_length=255, blank=True)
    fiscal_year = models.CharField(max_length=9, blank=True, default="", db_index=True, editable=False)
    uploaded_by = models.ForeignKey(
        "auth.User", null=True, blank=True, on_delete=models.SET_NULL, related_name="documents"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        verbose_name_plural = "documents"

    def __str__(self):
        return f"{self.title} ({self.get_doc_type_display()})"

    def get_absolute_url(self):
        return reverse("vendor:document_list")

    def save(self, *args, **kwargs):
        self.fiscal_year = fiscal_year_of(self.doc_date) if self.doc_date else ""
        super().save(*args, **kwargs)

    # ---- display helpers -------------------------------------------------
    @property
    def doc_date_bs(self):
        return bs_format(self.doc_date)

    @property
    def link(self):
        """Where the document points: a vendor, a branch, or neither."""
        if self.vendor:
            return str(self.vendor)
        if self.branch:
            return str(self.branch)
        return "—"
