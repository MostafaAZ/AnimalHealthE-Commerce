from django import forms
from django.contrib.auth import password_validation

from core.models import Area, Species, User
from market.models import Address, Buyer, BuyerDocument
from orders.models import Prescription, ReturnRequest


def style(form):
    for f in form.fields.values():
        w = f.widget
        if isinstance(w, (forms.CheckboxInput, forms.RadioSelect, forms.CheckboxSelectMultiple)):
            w.attrs.setdefault("class", "form-check-input")
        elif isinstance(w, forms.Select):
            w.attrs.setdefault("class", "form-select")
        else:
            w.attrs.setdefault("class", "form-control")
    return form


class StyledForm(forms.Form):
    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        style(self)


class StyledModelForm(forms.ModelForm):
    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        style(self)


class LoginForm(StyledForm):
    username = forms.CharField(label="Email or mobile number")
    password = forms.CharField(widget=forms.PasswordInput)


class RegisterForm(StyledForm):
    kind = forms.ChoiceField(label="Account type", choices=Buyer.KINDS, widget=forms.RadioSelect,
                             initial=Buyer.BUSINESS)
    business_type = forms.ChoiceField(choices=[("", "Choose")] + Buyer.BUSINESS_TYPES,
                                      required=False)
    business_name = forms.CharField(required=False, label="Business name")
    first_name = forms.CharField(label="First name")
    last_name = forms.CharField(label="Last name")
    email = forms.EmailField()
    mobile = forms.CharField(label="Mobile number")
    password = forms.CharField(widget=forms.PasswordInput, help_text="At least 8 characters.")
    terms = forms.BooleanField(label="I accept the terms of use and the privacy notice of my "
                                     "country")

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email

    def clean_password(self):
        pw = self.cleaned_data["password"]
        password_validation.validate_password(pw)
        return pw

    def clean(self):
        data = super().clean()
        if data.get("kind") == Buyer.BUSINESS:
            if not data.get("business_type"):
                self.add_error("business_type", "Choose your business type.")
            if not data.get("business_name"):
                self.add_error("business_name", "Enter your business name.")
        return data


class AddressForm(StyledModelForm):
    class Meta:
        model = Address
        fields = ["label", "area", "street", "building", "phone", "lat", "lng", "is_default"]
        widgets = {"lat": forms.HiddenInput, "lng": forms.HiddenInput}
        labels = {"is_default": "Use as my default address"}

    def __init__(self, *a, country=None, **kw):
        super().__init__(*a, **kw)
        self.fields["area"].queryset = Area.objects.filter(country=country)


class ProfileForm(StyledModelForm):
    class Meta:
        model = User
        fields = ["first_name", "last_name", "mobile"]


class BuyerDocumentForm(StyledModelForm):
    class Meta:
        model = BuyerDocument
        fields = ["doc_type", "number", "expiry", "file"]
        widgets = {"expiry": forms.DateInput(attrs={"type": "date"})}
        help_texts = {"file": "PDF, JPG or PNG, up to 10 MB."}

    def clean_file(self):
        return check_upload(self.cleaned_data["file"])


def check_upload(f):
    """PDF, JPG or PNG up to 10 MB (FR-18)."""
    if f is None:
        return f
    name = f.name.lower()
    if not name.endswith((".pdf", ".jpg", ".jpeg", ".png")):
        raise forms.ValidationError("Upload a PDF, JPG or PNG file.")
    if f.size > 10 * 1024 * 1024:
        raise forms.ValidationError("The file is larger than 10 MB.")
    return f


class PrescriptionForm(StyledModelForm):
    class Meta:
        model = Prescription
        fields = ["vet_name", "vet_licence", "issue_date", "animal", "file"]
        labels = {"vet_name": "Veterinarian's name", "vet_licence": "Veterinarian's licence no.",
                  "file": "Prescription (photo or PDF)"}
        widgets = {"issue_date": forms.DateInput(attrs={"type": "date"})}

    def clean_file(self):
        return check_upload(self.cleaned_data["file"])


class ReceiptForm(StyledForm):
    transfer_ref = forms.CharField(label="Bank transfer reference", required=False)
    receipt = forms.FileField(label="Transfer receipt", help_text="PDF, JPG or PNG, up to 10 MB.")

    def clean_receipt(self):
        return check_upload(self.cleaned_data["receipt"])


class ReturnForm(StyledModelForm):
    class Meta:
        model = ReturnRequest
        fields = ["reason", "details", "photo"]
        widgets = {"details": forms.Textarea(attrs={"rows": 3})}

    def clean_photo(self):
        return check_upload(self.cleaned_data.get("photo"))


class AdvisorForm(StyledForm):
    species = forms.ModelChoiceField(queryset=Species.objects.all(), empty_label=None,
                                     label="Which animals?")
    count = forms.IntegerField(min_value=1, initial=10, label="How many?")
    purpose = forms.ChoiceField(choices=[("health", "Routine health care"),
                                         ("growth", "Growth and production"),
                                         ("pet", "Pet care")], label="Purpose")
