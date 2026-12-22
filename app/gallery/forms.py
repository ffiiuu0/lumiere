from pathlib import PurePath
from zipfile import BadZipFile, ZipFile

from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.password_validation import password_validators_help_texts
from django.contrib.auth.models import User
from django.core.validators import RegexValidator
from .models import Letter,Message

class Signup(UserCreationForm):
    template_name_div = "gallery/signup_fields.html"

    def get_context(self):
        context = super().get_context()
        errors = self.errors.as_data()
        codes = {error.code for key in ("password1", "password2") for error in errors.get(key, [])}
        rules = ("password_too_similar", "password_too_short",
                 "password_too_common", "password_entirely_numeric")
        context["rules"] = [(text, code in codes) for code, text in
                            zip(rules, password_validators_help_texts(), strict=True)]
        context["mismatch"] = "password_mismatch" in codes or self.has_error("password2", "required")
        for key in ("password1", "password2"):
            attrs = self.fields[key].widget.attrs
            attrs["aria-describedby"] = f"id_{key}_helptext"
            if codes.intersection(rules):
                attrs["aria-describedby"] = "id_password1_helptext"
                attrs["aria-invalid"] = "true"
        return context

    first_name = forms.CharField(label="Имя",max_length=80,validators=[
        RegexValidator(r"^[^\W\d_]+(?:[ ’'-][^\W\d_]+)*$","Используйте буквы, дефис или пробел.")])
    username = forms.EmailField(label="Электронная почта",max_length=150)
    class Meta:
        model = User
        fields = ["first_name","username"]

    def clean_username(self):
        mail = self.cleaned_data["username"].lower()
        if User.objects.filter(username__iexact=mail).exists():
            raise forms.ValidationError("Адрес уже зарегистрирован. Войдите в аккаунт или свяжитесь с музеем.")
        return mail

def validate_message_text(value):
    if any(ord(char) < 32 and char not in "\t\n\r" for char in value):
        raise forms.ValidationError("Удалите из сообщения управляющие символы.")
    return value


def document_matches_extension(file):
    extension = PurePath(file.name).suffix.lower()
    try:
        file.seek(0)
        header = file.read(8)
        if extension == ".pdf":
            return header.startswith(b"%PDF-")
        if extension in {".doc", ".xls"}:
            return header == bytes.fromhex("D0CF11E0A1B11AE1")
        if extension not in {".docx", ".xlsx", ".odt"}:
            return False
        with ZipFile(file) as archive:
            names = set(archive.namelist())
            if extension == ".odt":
                if "mimetype" not in names or "content.xml" not in names:
                    return False
                with archive.open("mimetype") as mimetype:
                    return mimetype.read(64) == b"application/vnd.oasis.opendocument.text"
            main_document = "word/document.xml" if extension == ".docx" else "xl/workbook.xml"
            return {"[Content_Types].xml", main_document} <= names
    except (BadZipFile, OSError, RuntimeError, NotImplementedError):
        return False
    finally:
        file.seek(0)


class Feedback(forms.ModelForm):
    def clean_body(self):
        return validate_message_text(self.cleaned_data["body"])

    def clean_file(self):
        file = self.cleaned_data.get("file")
        if file and file.size <= 10 * 1024**2 and not document_matches_extension(file):
            raise forms.ValidationError("Содержимое файла не соответствует указанному формату.")
        return file

    class Meta:
        model = Letter
        fields = ["email","body","file"]
        widgets = {"body":forms.Textarea(attrs={"rows":3})}
        help_texts = {"file":"PDF, DOC, DOCX, XLS, XLSX, ODT до 10 МБ"}

class ChatForm(forms.ModelForm):
    def clean_body(self):
        return validate_message_text(self.cleaned_data["body"])

    class Meta:
        model = Message
        fields = ["body"]
        widgets = {"body": forms.Textarea(attrs={"rows": 2})}
