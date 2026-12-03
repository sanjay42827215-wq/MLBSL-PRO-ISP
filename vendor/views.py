"""Views for MLBSL Pro - ISP Branch, Vendor & Invoice Management."""
import csv
from collections import defaultdict
from datetime import date

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView
from django.core.paginator import Paginator
from django.db.models import F, Q, Sum, Count
from django.http import HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse_lazy
from django.views.generic import CreateView, UpdateView, DeleteView

from .forms import BranchForm, VendorForm, VendorTypeForm, InvoiceForm, DocumentForm
from .models import Branch, Vendor, VendorType, Invoice, Document
from .nepali import bs_format, to_bs, current_fiscal_year

# --------------------------------------------------------------------------- #
# Auth
# --------------------------------------------------------------------------- #
class ThemedLoginView(LoginView):
    template_name = "vendor/login.html"
    redirect_authenticated_user = True


# --------------------------------------------------------------------------- #
# Shared helpers
# --------------------------------------------------------------------------- #
def _iso(value):
    """Accept yyyy-mm-dd (or dd/mm/yyyy) posted from the BS date widgets."""
    if not value:
        return None
    value = str(value).strip()
    for sep in ("-", "/"):
        parts = value.split(sep)
        if len(parts) == 3 and len(parts[0]) == 4:
            return "-".join(parts)
    return value or None


def _invoice_filters(request, qs):
    """Apply the register filters (year, branch, type, quarter, dates, search)."""
    params = {
        "year": request.GET.get("year", ""),
        "quarter": request.GET.get("quarter", ""),
        "branch": request.GET.get("branch", ""),
        "vendor_type": request.GET.get("vendor_type", ""),
        "vendor": request.GET.get("vendor", ""),
        "q": request.GET.get("q", ""),
        "status": request.GET.get("status", ""),
        "period_from": _iso(request.GET.get("period_from", "")) or "",
        "period_to": _iso(request.GET.get("period_to", "")) or "",
        "pay_from": _iso(request.GET.get("pay_from", "")) or "",
        "pay_to": _iso(request.GET.get("pay_to", "")) or "",
    }

    if params["year"]:
        qs = qs.filter(fiscal_year=params["year"])
    if params["quarter"]:
        qs = qs.filter(quarter=params["quarter"])
    if params["branch"]:
        qs = qs.filter(branch_id=params["branch"])
    if params["vendor_type"]:
        qs = qs.filter(vendor__vendor_type_id=params["vendor_type"])
    if params["vendor"]:
        qs = qs.filter(vendor_id=params["vendor"])
    if params["q"]:
        qs = qs.filter(
            Q(vendor__name__icontains=params["q"])
            | Q(invoice_no__icontains=params["q"])
            | Q(remark__icontains=params["q"])
            | Q(branch__name__icontains=params["q"])
        )
    if params["period_from"]:
        qs = qs.filter(from_date__gte=params["period_from"])
    if params["period_to"]:
        qs = qs.filter(from_date__lte=params["period_to"])
    if params["pay_from"]:
        qs = qs.filter(pay_date_from__gte=params["pay_from"])
    if params["pay_to"]:
        qs = qs.filter(pay_date_from__lte=params["pay_to"])
    if params["status"] in ("paid", "partial", "unpaid"):
        if params["status"] == "paid":
            qs = qs.filter(pay_amount__gte=F("amount"))
        elif params["status"] == "unpaid":
            qs = qs.filter(pay_amount=0)
        else:
            qs = qs.filter(pay_amount__gt=0).exclude(pay_amount__gte=F("amount"))
    return qs, params


def _filter_options(years=None):
    return {
        "branches": Branch.objects.filter(is_active=True),
        "vendor_types": VendorType.objects.filter(is_active=True),
        "vendor_list": Vendor.objects.filter(is_active=True),
        "quarter_choices": Invoice.QUARTERS,
        "years": years if years is not None else (
            Invoice.objects.exclude(fiscal_year="").order_by("-fiscal_year")
            .values_list("fiscal_year", flat=True).distinct()
        ),
        "today_bs": bs_format(date.today()),
    }


def _totals(qs):
    agg = qs.aggregate(
        amount=Sum("amount"), paid=Sum("pay_amount"), count=Count("id"),
    )
    amount = agg["amount"] or 0
    paid = agg["paid"] or 0
    return {
        "count": agg["count"] or 0,
        "amount": amount,
        "paid": paid,
        "balance": amount - paid,
    }


def _paginate(request, qs, per_page=15):
    """Split ``qs`` into a page and a querystring safe for pagination links."""
    paginator = Paginator(qs, per_page)
    page_obj = paginator.get_page(request.GET.get("page"))
    start_index = (page_obj.number - 1) * paginator.per_page

    qd = request.GET.copy()
    qd.pop("page", None)
    return page_obj, start_index, qd.urlencode()


# --------------------------------------------------------------------------- #
# Dashboard
# --------------------------------------------------------------------------- #
@login_required
def dashboard(request):
    fy = request.GET.get("year") or current_fiscal_year()
    base = Invoice.objects.filter_year(fy)
    totals = _totals(base)

    by_quarter = (
        base.values("quarter").annotate(
            amount=Sum("amount"), paid=Sum("pay_amount"), n=Count("id")
        ).order_by("quarter")
    )
    by_branch = (
        base.values("branch__name").annotate(
            amount=Sum("amount"), paid=Sum("pay_amount"), n=Count("id")
        ).order_by("-amount")[:6]
    )
    max_amount = max([row["amount"] or 0 for row in by_branch] + [1])
    recent = Invoice.objects.select_related("branch", "vendor")[:8]

    all_years = (
        Invoice.objects.exclude(fiscal_year="").order_by("-fiscal_year")
        .values_list("fiscal_year", flat=True).distinct()
    )
    context = {
        "fy": fy,
        "years": all_years,
        "totals": totals,
        "by_quarter": by_quarter,
        "by_branch": by_branch,
        "max_amount": max_amount,
        "recent": recent,
        "overdue": Invoice.objects.filter(pay_amount=0).select_related("branch", "vendor")[:6],
        "page": "dashboard",
    }
    return render(request, "vendor/dashboard.html", context)


# --------------------------------------------------------------------------- #
# Invoice CRUD (register)
# --------------------------------------------------------------------------- #
@login_required
def invoice_list(request):
    qs, params = _invoice_filters(request, Invoice.objects.select_related("branch", "vendor", "vendor__vendor_type"))
    totals = _totals(qs)

    page_obj, start_index, base_query = _paginate(request, qs, 15)

    context = {
        "page_obj": page_obj,
        "page": "invoices",
        "filters": params,
        "totals": totals,
        "start_index": start_index,
        "rows": page_obj.object_list,
        "base_query": base_query,
        **_filter_options(),
    }
    return render(request, "vendor/invoice_list.html", context)


class InvoiceCreateView(CreateView):
    model = Invoice
    form_class = InvoiceForm
    template_name = "vendor/invoice_form.html"
    extra_context = {"page": "invoices", "title": "Add Invoice Entry"}

    def form_valid(self, form):
        messages.success(self.request, "Invoice entry saved successfully.")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx.update(_filter_options())
        return ctx


class InvoiceUpdateView(UpdateView):
    model = Invoice
    form_class = InvoiceForm
    template_name = "vendor/invoice_form.html"
    extra_context = {"page": "invoices", "title": "Edit Invoice Entry"}

    def form_valid(self, form):
        messages.success(self.request, "Invoice entry updated successfully.")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx.update(_filter_options())
        ctx["object"] = self.object
        return ctx


class InvoiceDeleteView(DeleteView):
    model = Invoice
    template_name = "vendor/confirm_delete.html"
    extra_context = {"page": "invoices", "title": "Delete Invoice Entry"}
    success_url = reverse_lazy("vendor:invoice_list")

    def form_valid(self, form):
        messages.success(self.request, "Invoice entry deleted.")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["label"] = f"Invoice {self.object.invoice_no or self.object.id} - {self.object.vendor}"
        return ctx


@login_required
def invoice_export(request):
    qs, _ = _invoice_filters(request, Invoice.objects.select_related("branch", "vendor", "vendor__vendor_type"))
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="invoices.csv"'
    writer = csv.writer(response)
    writer.writerow([
        "S.N", "Branch", "Vendor Type", "Vendor Name", "From", "To", "Pay Frequency",
        "Amount", "Invoice No", "Pay Date From", "Pay Date To", "Pay Amount",
        "Balance", "FY", "Quarter", "Upload Invoice", "Remark",
    ])
    for i, inv in enumerate(qs, start=1):
        writer.writerow([
            i, str(inv.branch), str(inv.vendor.vendor_type), inv.vendor.name,
            inv.from_date, inv.to_date, inv.get_pay_frequency_display(),
            inv.amount, inv.invoice_no, inv.pay_date_from or "", inv.pay_date_to or "",
            inv.pay_amount, inv.balance, inv.fiscal_year, inv.quarter,
            inv.upload_invoice.url if inv.upload_invoice else "", inv.remark,
        ])
    return response


# --------------------------------------------------------------------------- #
# Documents (contracts, licences, scanned bills ...)
# --------------------------------------------------------------------------- #
def _document_filters(request, qs):
    params = {
        "year": request.GET.get("year", ""),
        "doc_type": request.GET.get("doc_type", ""),
        "branch": request.GET.get("branch", ""),
        "vendor": request.GET.get("vendor", ""),
        "q": request.GET.get("q", ""),
        "date_from": _iso(request.GET.get("date_from", "")) or "",
        "date_to": _iso(request.GET.get("date_to", "")) or "",
    }
    if params["year"]:
        qs = qs.filter(fiscal_year=params["year"])
    if params["doc_type"]:
        qs = qs.filter(doc_type=params["doc_type"])
    if params["branch"]:
        qs = qs.filter(branch_id=params["branch"])
    if params["vendor"]:
        qs = qs.filter(vendor_id=params["vendor"])
    if params["q"]:
        qs = qs.filter(
            Q(title__icontains=params["q"])
            | Q(description__icontains=params["q"])
            | Q(vendor__name__icontains=params["q"])
            | Q(branch__name__icontains=params["q"])
        )
    if params["date_from"]:
        qs = qs.filter(doc_date__gte=params["date_from"])
    if params["date_to"]:
        qs = qs.filter(doc_date__lte=params["date_to"])
    return qs, params


@login_required
def document_list(request):
    qs, params = _document_filters(
        request, Document.objects.select_related("branch", "vendor", "uploaded_by")
    )
    page_obj, start_index, base_query = _paginate(request, qs, 15)

    years = (
        Document.objects.exclude(fiscal_year="").order_by("-fiscal_year")
        .values_list("fiscal_year", flat=True).distinct()
    )
    context = {
        "page": "documents",
        "page_obj": page_obj,
        "start_index": start_index,
        "base_query": base_query,
        "rows": page_obj.object_list,
        "filters": params,
        "count": qs.count(),
        "years": years,
        "doc_types": Document.DOC_TYPES,
        "branches": Branch.objects.filter(is_active=True),
        "vendor_list": Vendor.objects.filter(is_active=True),
        "today_bs": bs_format(date.today()),
    }
    return render(request, "vendor/document_list.html", context)


@login_required
def document_form(request, pk=None):
    return _form_view(
        request, DocumentForm, "vendor/document_form.html",
        "document", "Document", pk=pk,
    )


def _human_size(n):
    """1234 -> '1.2 KB'"""
    size = float(n or 0)
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024 or unit == "GB":
            return f"{size:.0f} {unit}" if unit == "B" else f"{size:.1f} {unit}"
        size /= 1024


@login_required
def document_report(request):
    """Documents report: counts + storage per type, branch, vendor and year."""
    qs, params = _document_filters(
        request, Document.objects.select_related("branch", "vendor", "uploaded_by")
    )
    docs = list(qs)

    type_labels = dict(Document.DOC_TYPES)
    by_type, by_branch, by_vendor, by_year, by_upload_year = (
        defaultdict(lambda: {"n": 0, "size": 0}) for _ in range(5)
    )
    total_size = 0
    linked_vendors, linked_branches, unlinked = set(), set(), 0

    for d in docs:
        size = d.file.size if d.file else 0
        total_size += size

        bucket = by_type[d.doc_type]
        bucket["n"] += 1
        bucket["size"] += size

        if d.branch:
            linked_branches.add(d.branch_id)
            bucket = by_branch[str(d.branch)]
            bucket["n"] += 1
            bucket["size"] += size
        else:
            unlinked += 1

        if d.vendor:
            linked_vendors.add(d.vendor_id)
            bucket = by_vendor[d.vendor.name]
            bucket["n"] += 1
            bucket["size"] += size

        if d.fiscal_year:
            bucket = by_year[d.fiscal_year]
            bucket["n"] += 1
            bucket["size"] += size

        bucket = by_upload_year[str(d.created_at.year)]
        bucket["n"] += 1
        bucket["size"] += size

    type_rows = sorted(
        ({"code": code, "label": label, **by_type.get(code, {"n": 0, "size": 0})}
         for code, label in Document.DOC_TYPES),
        key=lambda r: (-r["n"], r["label"]),
    )
    max_type = max([r["n"] for r in type_rows] or [0])

    def rows_by_name(mapping):
        return sorted(
            ({"name": k, **v} for k, v in mapping.items()),
            key=lambda r: (-r["n"], r["name"]),
        )

    years = (
        Document.objects.exclude(fiscal_year="").order_by("-fiscal_year")
        .values_list("fiscal_year", flat=True).distinct()
    )
    context = {
        "page": "documents_report",
        "filters": params,
        "print": request.GET.get("print") == "1",
        "rows": docs[:300],
        "row_overflow": len(docs) > 300,
        "count": len(docs),
        "total_size": _human_size(total_size),
        "vendors_covered": len(linked_vendors),
        "branches_covered": len(linked_branches),
        "unlinked": unlinked,
        "type_rows": type_rows,
        "max_type": max_type,
        "branch_rows": rows_by_name(by_branch)[:15],
        "vendor_rows": rows_by_name(by_vendor)[:15],
        "year_rows": rows_by_name(by_year),
        "upload_year_rows": rows_by_name(by_upload_year),
        "years": years,
        "doc_types": Document.DOC_TYPES,
        "branches": Branch.objects.filter(is_active=True),
        "vendor_list": Vendor.objects.filter(is_active=True),
        "today_bs": bs_format(date.today()),
    }
    template = ("vendor/document_report_print.html" if context["print"]
                else "vendor/document_report.html")
    return render(request, template, context)


@login_required
def document_export(request):
    """CSV export of the currently filtered documents."""
    qs, _ = _document_filters(
        request, Document.objects.select_related("branch", "vendor", "uploaded_by")
    )
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="documents.csv"'
    writer = csv.writer(response)
    writer.writerow([
        "S.N", "Title", "Doc Type", "Branch", "Vendor", "Document Date",
        "Document Date (BS)", "FY", "Description", "File", "File Size",
        "Uploaded By", "Uploaded At", "File URL",
    ])
    for i, doc in enumerate(qs, start=1):
        writer.writerow([
            i, doc.title, doc.get_doc_type_display(),
            str(doc.branch) if doc.branch else "",
            str(doc.vendor) if doc.vendor else "",
            doc.doc_date or "", bs_format(doc.doc_date) if doc.doc_date else "",
            doc.fiscal_year, doc.description,
            doc.file.name if doc.file else "",
            doc.file.size if doc.file else "",
            doc.uploaded_by.username if doc.uploaded_by else "",
            doc.created_at.strftime("%Y-%m-%d %H:%M"),
            doc.file.url if doc.file else "",
        ])
    return response


# --------------------------------------------------------------------------- #
# Quarterly / yearly report
# --------------------------------------------------------------------------- #
@login_required
def report(request):
    # Default the report to the running fiscal year so the visible
    # "Filter Year" select always matches the data being shown.
    if not request.GET.get("year"):
        q = request.GET.copy()
        q["year"] = current_fiscal_year()
        q["page"] = "1"
        return redirect(f"{request.path}?{q.urlencode()}")

    params = {
        "year": request.GET.get("year"),
        "pay_frequency": request.GET.get("pay_frequency", ""),
    }
    qs = Invoice.objects.select_related("branch", "vendor", "vendor__vendor_type")
    qs, shared = _invoice_filters(request, qs)
    params.update(shared)
    if params["pay_frequency"]:
        qs = qs.filter(pay_frequency=params["pay_frequency"])

    totals = _totals(qs)
    by_quarter = list(
        qs.values("quarter").annotate(
            amount=Sum("amount"), paid=Sum("pay_amount"), n=Count("id")
        ).order_by("quarter")
    )
    by_branch = list(
        qs.values("branch__name").annotate(
            amount=Sum("amount"), paid=Sum("pay_amount"), n=Count("id")
        ).order_by("-amount")
    )
    by_vendor_type = list(
        qs.values("vendor__vendor_type__name").annotate(
            amount=Sum("amount"), paid=Sum("pay_amount"), n=Count("id")
        ).order_by("-amount")
    )
    by_vendor = list(
        qs.values("vendor__name", "vendor__vendor_type__name").annotate(
            amount=Sum("amount"), paid=Sum("pay_amount"), n=Count("id")
        ).order_by("-amount")[:40]
    )
    by_frequency = list(
        qs.values("pay_frequency").annotate(
            amount=Sum("amount"), paid=Sum("pay_amount"), n=Count("id")
        ).order_by("pay_frequency")
    )
    max_branch = max([r["amount"] or 0 for r in by_branch] + [1])

    all_years = (
        Invoice.objects.exclude(fiscal_year="").order_by("-fiscal_year")
        .values_list("fiscal_year", flat=True).distinct()
    )
    print_fmt = request.GET.get("print") == "1"

    context = {
        "page": "report",
        "filters": params,
        "years": all_years,
        "totals": totals,
        "by_quarter": by_quarter,
        "by_branch": by_branch,
        "by_vendor_type": by_vendor_type,
        "by_vendor": by_vendor,
        "by_frequency": by_frequency,
        "max_branch": max_branch,
        "rows": qs[:500],
        "print": print_fmt,
        "frequency_choices": Invoice.PAY_FREQUENCIES,
        **_filter_options(all_years),
    }
    template = "vendor/report_print.html" if print_fmt else "vendor/report.html"
    return render(request, template, context)


# --------------------------------------------------------------------------- #
# Generic CRUD for Branch / Vendor Type / Vendor
# --------------------------------------------------------------------------- #
@login_required
def docs(request):
    """In-app user manual."""
    return render(request, "vendor/docs.html", {
        "page": "docs",
        "quarters": Invoice.QUARTERS,
        "frequencies": Invoice.PAY_FREQUENCIES,
        "doc_types": Document.DOC_TYPES,
    })


@login_required
def branch_list(request):
    rows = Branch.objects.annotate(n=Count("invoices")).order_by("name")
    q = request.GET.get("q", "")
    if q:
        rows = rows.filter(name__icontains=q) | rows.filter(code__icontains=q)
    return render(request, "vendor/branch_list.html", {
        "page": "branches", "title": "Branches", "rows": rows, "filters": {"q": q},
    })


@login_required
def vendor_type_list(request):
    rows = VendorType.objects.annotate(n=Count("vendors")).order_by("name")
    return render(request, "vendor/vendortype_list.html", {
        "page": "vendor_types", "title": "Vendor Types", "rows": rows, "filters": {"q": ""},
    })


@login_required
def vendor_list(request):
    rows = Vendor.objects.select_related("vendor_type").annotate(
        n=Count("invoices"), total=Sum("invoices__amount")
    ).order_by("name")
    q = request.GET.get("q", "")
    if q:
        rows = rows.filter(name__icontains=q)
    types = VendorType.objects.filter(is_active=True)
    vt = request.GET.get("vendor_type", "")
    if vt:
        rows = rows.filter(vendor_type_id=vt)
    return render(request, "vendor/vendor_list.html", {
        "page": "vendors", "title": "Vendors", "rows": rows,
        "filters": {"q": q, "vendor_type": vt}, "vendor_types": types,
    })


def _form_view(request, form_class, template, page, title, instance=None, pk=None):
    obj = instance
    if pk is not None and obj is None:
        obj = get_object_or_404(form_class._meta.model, pk=pk)
    if request.method == "POST":
        form = form_class(request.POST, request.FILES, instance=obj)
        if form.is_valid():
            obj = form.save(commit=False)
            # remember who created the record (documents)
            if not obj.pk and hasattr(obj, "uploaded_by") and request.user.is_authenticated:
                obj.uploaded_by = request.user
            obj.save()
            form.save_m2m()
            verb = "updated" if pk else "created"
            messages.success(request, f"{title} {verb} successfully.")
            return redirect(request.POST.get("next") or f"vendor:{page}_list")
    else:
        form = form_class(instance=obj)
    return render(request, template, {
        "form": form, "page": page, "title": title, "object": obj,
        "next": request.POST.get("next", "") or request.GET.get("next", ""),
    })


@login_required
def branch_form(request, pk=None):
    return _form_view(request, BranchForm, "vendor/branch_form.html", "branch", "Branch", pk=pk)


@login_required
def vendor_type_form(request, pk=None):
    return _form_view(request, VendorTypeForm, "vendor/vendortype_form.html", "vendor_type", "Vendor Type", pk=pk)


@login_required
def vendor_form(request, pk=None):
    return _form_view(request, VendorForm, "vendor/vendor_form.html", "vendor", "Vendor", pk=pk)


@login_required
def master_delete(request, model, pk):
    obj = get_object_or_404(model, pk=pk)
    page = {Branch: "branch", VendorType: "vendor_type", Vendor: "vendor",
            Document: "document"}[model]
    label = str(obj)
    if request.method == "POST":
        try:
            obj.delete()
            messages.success(request, f"{label} deleted.")
        except Exception as exc:  # protected by FK (PROTECT)
            messages.error(request, f"Cannot delete {label}: it is used by existing invoices. ({exc})")
        return redirect(f"vendor:{page}_list")
    return render(request, "vendor/confirm_delete.html", {
        "object": obj, "label": label, "page": page + "s", "title": "Delete",
    })
