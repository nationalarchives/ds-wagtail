from wagtail import blocks
from wagtail.api import APIField
from wagtail.blocks import FieldBlock

from app.core.blocks.image import APIImageChooserBlock

from .client import CIIMClient
from .fields import RecordFormField


class RecordChooserBlock(FieldBlock):
    """
    Chooser block for an externally-held record. Editors search CIIM by
    catalogue reference or IAID, and the IAID of the chosen record is stored.
    """

    def __init__(
        self,
        required=True,
        help_text=None,
        max_length=50,
        min_length=None,
        validators=(),
        **kwargs,
    ):
        self.field = RecordFormField(
            required=required,
            help_text=help_text,
            max_length=max_length,
            min_length=min_length,
            validators=validators,
        )
        super().__init__(**kwargs)

    def get_form_state(self, value):
        return self.field.widget.format_value(value)

    def get_api_representation(self, value, context=None):
        default_params = {
            "id": value,
        }
        client = CIIMClient(default_params=default_params)

        return client.get_serialized_record()

    class Meta:
        icon = "archive"


class RecordLinkBlock(blocks.StructBlock):
    record = RecordChooserBlock(label="Record")
    descriptive_title = blocks.CharBlock(label="Descriptive title", max_length=255)
    record_dates = blocks.CharBlock(label="Date(s)", max_length=100)
    thumbnail_image = APIImageChooserBlock(
        label="Thumbnail image (optional)", required=False
    )

    class Meta:
        icon = "archive"

    def collection(self):
        return self.record.reference_number

    api_fields = [
        APIField("collection"),
    ]


class RecordLinksBlock(blocks.StructBlock):
    items = blocks.ListBlock(RecordLinkBlock, label="Items")

    class Meta:
        icon = "box-archive"
        group = "Onward journeys"
