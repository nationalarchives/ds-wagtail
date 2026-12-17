from django import forms
from django.urls import reverse


class RecordChooserWidget(forms.TextInput):
    """
    A text input enhanced with a search-as-you-type picker that looks up records
    in CIIM by IAID or search term. The input value is the record's IAID.
    """

    class Media:
        css = {"all": ["ciim/css/record-chooser.css"]}
        js = ["ciim/js/record-chooser.js"]

    def build_attrs(self, base_attrs, extra_attrs=None):
        attrs = super().build_attrs(base_attrs, extra_attrs)
        attrs["data-record-chooser"] = ""
        attrs["data-search-url"] = reverse("ciim_record_search")
        attrs["autocomplete"] = "off"
        attrs.setdefault("placeholder", "Search by IAID (e.g. C123) or search term")
        return attrs
