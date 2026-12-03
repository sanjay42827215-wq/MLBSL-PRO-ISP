from django.contrib import admin

from .models import Branch, Document, Vendor, VendorType, Invoice


@admin.register(Branch)
class BranchAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "address", "phone", "is_active")
    list_filter = ("is_active",)
    search_fields = ("code", "name")


@admin.register(VendorType)
class VendorTypeAdmin(admin.ModelAdmin):
    list_display = ("name", "description", "is_active")
    search_fields = ("name",)


@admin.register(Vendor)
class VendorAdmin(admin.ModelAdmin):
    list_display = ("name", "vendor_type", "contact_person", "phone", "pan_vat", "is_active")
    list_filter = ("vendor_type", "is_active")
    search_fields = ("name", "contact_person", "pan_vat")


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = (
        "invoice_no", "branch", "vendor", "from_date", "to_date",
        "pay_frequency", "amount", "pay_amount", "fiscal_year", "quarter",
    )
    list_filter = ("fiscal_year", "quarter", "pay_frequency", "branch", "vendor__vendor_type")
    search_fields = ("invoice_no", "vendor__name", "remark")
    date_hierarchy = "from_date"
    raw_id_fields = ("vendor",)


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ("title", "doc_type", "branch", "vendor", "doc_date",
                    "fiscal_year", "uploaded_by", "created_at")
    list_filter = ("doc_type", "fiscal_year", "branch")
    search_fields = ("title", "description")
    raw_id_fields = ("vendor", "branch")
