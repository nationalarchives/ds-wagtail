from django import forms
from django.core.exceptions import ValidationError
from django.db.models import CharField

from .client import CIIMClient
from .widgets import RecordChooserWidget


class RecordFormField(forms.CharField):
    """
    A form field that only accepts the IAID of a record that exists in CIIM.
    """

    widget = RecordChooserWidget

    def clean(self, value):
        value = super().clean(value)
        if not value:
            return value
        value = value.strip().upper()
        if CIIMClient().find_record(value) is None:
            raise ValidationError(
                "No record with this IAID was found. Search for a record by "
                "catalogue reference or IAID and select it from the results.",
                code="record_not_found",
            )
        return value


class RecordField(CharField):
    """
    A model field that presents editors with a ``RecordChooser`` widget
    to allow selection of a record from CIIM, and then stores the ``iaid`` of
    that record in the database.
    """

    def __init__(self, *args, **kwargs):
        kwargs.update(max_length=50, null=True)
        super().__init__(*args, **kwargs)

    def formfield(self, **kwargs):
        kwargs.setdefault("form_class", RecordFormField)
        return super().formfield(**kwargs)
