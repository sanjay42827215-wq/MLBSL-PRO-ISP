from datetime import date

from django.db.models import Sum

from .models import Branch, Vendor, VendorType, Invoice, Document
from .nepali import bs_format, BS_MONTHS_EN, BS_MONTHS_NE, current_fiscal_year, bs_today, quarter_of


def nepali_context(request):
    """Everything the base layout needs: totals, quick stats, Nepali today."""
    invoices = Invoice.objects.all()
    return {
        "fy_current": current_fiscal_year(),
        "bs_today": bs_format(date.today()),
        "bs_today_ne": bs_format(date.today(), nepali_month=True),
        "bs_months": BS_MONTHS_EN,
        "bs_months_ne": BS_MONTHS_NE,
        "stat_branches": Branch.objects.filter(is_active=True).count(),
        "stat_vendors": Vendor.objects.filter(is_active=True).count(),
        "stat_invoices": invoices.count(),
        "stat_documents": Document.objects.count(),
        "stat_amount": invoices.aggregate(v=Sum("amount"))["v"] or 0,
        "stat_paid": invoices.aggregate(v=Sum("pay_amount"))["v"] or 0,
        "current_quarter": quarter_of(date.today()),
    }
