"""Forms for MLBSL Pro."""
from django import forms
from django.forms import DateTimeInput, DateInput

from .models import Branch, Vendor, VendorType, Invoice, Document

BS_INPUT_CLASS = "bs-date-input"
HIDDEN = forms.HiddenInput(attrs={"class": "bs-date-value"})


class InvoiceForm(forms.ModelForm):
    class Meta:
        model = Invoice
        fields = [
            "branch", "vendor", "from_date", "to_date", "pay_frequency", "amount",
            "invoice_no", "pay_date_from", "pay_date_to", "pay_amount",
            "upload_invoice", "remark", "quarter",
        ]
        widgets = {
            "branch": forms.Select(attrs={"class": "form-control"}),
            "vendor": forms.Select(attrs={"class": "form-control"}),
            "from_date": HIDDEN,
            "to_date": HIDDEN,
            "pay_frequency": forms.Select(attrs={"class": "form-control"}),
            "amount": forms.NumberInput(attrs={"class": "form-control", "step": "0.01", "min": "0"}),
            "invoice_no": forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g. INV-2083-001"}),
            "pay_date_from": HIDDEN,
            "pay_date_to": HIDDEN,
            "pay_amount": forms.NumberInput(attrs={"class": "form-control", "step": "0.01", "min": "0"}),
            "upload_invoice": forms.ClearableFileInput(attrs={"class": "form-control"}),
            "remark": forms.TextInput(attrs={"class": "form-control", "placeholder": "Optional remark"}),
            "quarter": forms.Select(attrs={"class": "form-control", "id": "id_quarter"}),
        }

    def clean(self):
        cleaned = super().clean()
        f, t = cleaned.get("from_date"), cleaned.get("to_date")
        if f and t and t < f:
            raise forms.ValidationError("The 'To' date must be after the 'From' date.")
        pf, pt = cleaned.get("pay_date_from"), cleaned.get("pay_date_to")
        if pf and pt and pt < pf:
            raise forms.ValidationError("Pay Date To must be after Pay Date From.")
        return cleaned


class DocumentForm(forms.ModelForm):
    class Meta:
        model = Document
        fields = [
            "title", "doc_type", "branch", "vendor", "doc_date",
            "file", "description",
        ]
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g. Bandwidth agreement 2083/84"}),
            "doc_type": forms.Select(attrs={"class": "form-control"}),
            "branch": forms.Select(attrs={"class": "form-control"}),
            "vendor": forms.Select(attrs={"class": "form-control"}),
            "doc_date": HIDDEN,
            "file": forms.ClearableFileInput(attrs={"class": "form-control"}),
            "description": forms.TextInput(attrs={"class": "form-control", "placeholder": "Optional note"}),
        }

    def clean(self):
        cleaned = super().clean()
        # a document must be reachable from a branch or a vendor
        if not cleaned.get("branch") and not cleaned.get("vendor"):
            self.add_error("__all__",
                "Link the document to at least one Branch or Vendor.")
        return cleaned


class BranchForm(forms.ModelForm):
    class Meta:
        model = Branch
        fields = ["code", "name", "address", "phone", "is_active"]
        widgets = {
            "code": forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g. KTM-01"}),
            "name": forms.TextInput(attrs={"class": "form-control", "placeholder": "Branch name"}),
            "address": forms.TextInput(attrs={"class": "form-control", "placeholder": "Address"}),
            "phone": forms.TextInput(attrs={"class": "form-control", "placeholder": "01-XXXXXXX"}),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }


class VendorTypeForm(forms.ModelForm):
    class Meta:
        model = VendorType
        fields = ["name", "description", "is_active"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g. Bandwidth / IP Link"}),
            "description": forms.TextInput(attrs={"class": "form-control", "placeholder": "Description"}),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }


class VendorForm(forms.ModelForm):
    class Meta:
        model = Vendor
        fields = [
            "name", "vendor_type", "contact_person", "phone", "email",
            "pan_vat", "address", "is_active",
        ]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control", "placeholder": "Vendor name"}),
            "vendor_type": forms.Select(attrs={"class": "form-control"}),
            "contact_person": forms.TextInput(attrs={"class": "form-control"}),
            "phone": forms.TextInput(attrs={"class": "form-control"}),
            "email": forms.EmailInput(attrs={"class": "form-control"}),
            "pan_vat": forms.TextInput(attrs={"class": "form-control", "placeholder": "PAN/VAT"}),
            "address": forms.TextInput(attrs={"class": "form-control"}),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }
