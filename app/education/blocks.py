from django.conf import settings
from wagtail import blocks

from app.core.blocks import (
    APIRichTextBlock,
    ContactBlock,
    ContentImageBlockWithLargerImage,
    ContentTableBlock,
    DescriptionListBlock,
    FeaturedExternalLinkBlock,
    FeaturedPageBlock,
    InsetTextBlock,
    ParagraphBlock,
    PartnerLogoListBlock,
    QuoteBlock,
    SubHeadingBlock,
    YouTubeBlock,
)
from app.media.blocks import MediaBlock

# Resources - Source


class SourceMediaBlock(blocks.StreamBlock):
    image = ContentImageBlockWithLargerImage()
    media = MediaBlock()
    youtube_video = YouTubeBlock()

    class Meta:
        label = "Source media"


class SourceFeaturedLinkBlock(blocks.StreamBlock):
    featured_external_link = FeaturedExternalLinkBlock()
    internal_link = FeaturedPageBlock()

    class Meta:
        label = "Source featured link"


class SourceQuestionItemBlock(blocks.StructBlock):
    question_heading = blocks.CharBlock(
        required=False,
        max_length=255,
    )
    question_description = APIRichTextBlock(
        features=settings.EXPANDED_RICH_TEXT_FEATURES,
        required=False,
    )

    class Meta:
        icon = "help"
        label = "Question"


class SourceQuestionBlock(blocks.StreamBlock):
    question = SourceQuestionItemBlock()

    class Meta:
        label = "Source question"


class TeachersNotesBlock(blocks.StreamBlock):
    description_list = DescriptionListBlock()
    paragraph = ParagraphBlock()
    sub_heading = SubHeadingBlock()
    table = ContentTableBlock()
    inset_text = InsetTextBlock()
    quote = QuoteBlock()


class TeachingResourceExtensionActivitiesBlock(blocks.StreamBlock):
    description_list = DescriptionListBlock()
    paragraph = ParagraphBlock()
    quote = QuoteBlock()
    sub_heading = SubHeadingBlock()
    table = ContentTableBlock()
    featured_page = FeaturedPageBlock()
    featured_external_link = FeaturedExternalLinkBlock()


class TeachingResourceBackgroundInformationBlock(blocks.StreamBlock):
    description_list = DescriptionListBlock()
    inset_text = InsetTextBlock()
    paragraph = ParagraphBlock()
    sub_heading = SubHeadingBlock()


class TeachingResourceFurtherInformationBlock(blocks.StreamBlock):
    paragraph = ParagraphBlock()
    sub_heading = SubHeadingBlock()
    featured_external_link = FeaturedExternalLinkBlock()
    featured_page = FeaturedPageBlock()


class SectionContentBlock(blocks.StreamBlock):
    paragraph = ParagraphBlock()
    partner_logos = PartnerLogoListBlock()
    contact = ContactBlock()
    featured_page = FeaturedPageBlock()
    featured_external_link = FeaturedExternalLinkBlock()
    sub_heading = SubHeadingBlock()
    quote = QuoteBlock()
    inset_text = InsetTextBlock()


class SessionDescriptionBlock(blocks.StructBlock):
    heading = blocks.CharBlock(max_length=100, label="Heading")
    content = SectionContentBlock(required=False)

    class Meta:
        label = "Section"
        group = "Basic text"
