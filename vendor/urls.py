from django.urls import path

from . import views
from .models import Branch, Document, Vendor, VendorType

app_name = "vendor"

urlpatterns = [
    # auth
    path("login/", views.ThemedLoginView.as_view(), name="login"),
    path("logout/", views.LogoutView.as_view(), name="logout"),

    # dashboard
    path("", views.dashboard, name="dashboard"),

    # invoices / register
    path("invoices/", views.invoice_list, name="invoice_list"),
    path("invoices/add/", views.InvoiceCreateView.as_view(), name="invoice_create"),
    path("invoices/<int:pk>/edit/", views.InvoiceUpdateView.as_view(), name="invoice_update"),
    path("invoices/<int:pk>/delete/", views.InvoiceDeleteView.as_view(), name="invoice_delete"),
    path("invoices/export/", views.invoice_export, name="invoice_export"),

    # report
    path("report/", views.report, name="report"),

    # documents
    path("documents/", views.document_list, name="document_list"),
    path("documents/report/", views.document_report, name="document_report"),
    path("documents/export/", views.document_export, name="document_export"),
    path("documents/add/", views.document_form, name="document_create"),
    path("documents/<int:pk>/edit/", views.document_form, name="document_update"),
    path("documents/<int:pk>/delete/", views.master_delete, {"model": Document}, name="document_delete"),

    # help
    path("docs/", views.docs, name="docs"),

    # master data
    path("branches/", views.branch_list, name="branch_list"),
    path("branches/add/", views.branch_form, name="branch_create"),
    path("branches/<int:pk>/edit/", views.branch_form, name="branch_update"),
    path("branches/<int:pk>/delete/", views.master_delete, {"model": Branch}, name="branch_delete"),

    path("vendor-types/", views.vendor_type_list, name="vendor_type_list"),
    path("vendor-types/add/", views.vendor_type_form, name="vendor_type_create"),
    path("vendor-types/<int:pk>/edit/", views.vendor_type_form, name="vendor_type_update"),
    path("vendor-types/<int:pk>/delete/", views.master_delete, {"model": VendorType}, name="vendor_type_delete"),

    path("vendors/", views.vendor_list, name="vendor_list"),
    path("vendors/add/", views.vendor_form, name="vendor_create"),
    path("vendors/<int:pk>/edit/", views.vendor_form, name="vendor_update"),
    path("vendors/<int:pk>/delete/", views.master_delete, {"model": Vendor}, name="vendor_delete"),
]
