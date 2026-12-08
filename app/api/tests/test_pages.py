import json
import os
import re
from datetime import UTC, datetime
from unittest.mock import PropertyMock, patch

from django.conf import settings
from django.core.cache import cache
from wagtail.models import PageViewRestriction, Site
from wagtail.test.utils import WagtailPageTestCase
from wagtail_factories import ImageFactory

from app.alerts.models import Alert
from app.api.models import APIToken
from app.articles.factories import (
    ArticleIndexPageFactory,
    ArticlePageFactory,
    FocusedArticlePageFactory,
    RecordArticlePageFactory,
)
from app.articles.models import ArticleTag
from app.collections.factories import (
    HighlightGalleryPageFactory,
    TimePeriodPageFactory,
    TopicPageFactory,
)
from app.collections.models import Highlight, PageTimePeriod, PageTopic
from app.home.models import MourningNotice
from app.media.models import EtnaMedia
from app.people.factories import PeopleIndexPageFactory, PersonPageFactory
from app.people.models import AuthorTag, PersonRole, PersonRoleSelection

API_URL = "/api/v2/pages/"

DATE_1 = datetime(2000, 1, 1, tzinfo=UTC)

DATE_2 = datetime(2000, 1, 2, tzinfo=UTC)

DATE_3 = datetime(2000, 1, 3, tzinfo=UTC)

FILE_PATH = os.path.join(os.path.dirname(__file__), "expected_results")


class APIResponseTest(WagtailPageTestCase):
    """
    Test the API responses on the pages endpoint.

    These will likely fail if any of the serializers are changed,
    please update the expected JSON if this is the case.

    If these are failing for any other reason, please investigate
    the cause of the failure further - it may be an issue with one
    of the serializers. Please update the serializer and the expected
    JSON if this is the case, but we should aim to keep the output
    as consistent as possible to avoid breaking changes on the front end.
    """

    @classmethod
    def setUpTestData(self):
        # Create API token for authentication
        self.api_token = APIToken.objects.create(name="test-token")

        self.root_page = Site.objects.get(is_default_site=True).root_page
        self.root_page.host_name = "localhost"
        self.root_page.port = 80
        self.root_page.mourning = [
            MourningNotice.objects.create(
                title="Test title",
                message="<p>Test message</p>",
                page=self.root_page,
                page_id=self.root_page.id,
            )
        ]

        self.test_image = ImageFactory(
            transcription="<p>Transcript</p>",
            translation="<p>Translation</p>",
            copyright="Copyrighted by someone",
            description="Some alt text",
        )

        self.alert = Alert.objects.create(
            title="BETA",
            message="<p>Message</p>",
            active=True,
            cascade=True,
            alert_level=Alert.AlertLevelChoices.HIGH,
        )

        self.test_media = EtnaMedia.objects.create(
            title="Test media",
            file="media/test.mp4",
            type="video",
            duration=10,
            width=1920,
            height=1080,
            thumbnail="media/test.jpg",
            description="<p>Description</p>",
            transcript="<p>Transcript</p>",
            copyright="Copyrighted by someone",
        )

        self.arts = TopicPageFactory(
            title="arts",
            parent=self.root_page,
            first_published_at=DATE_1,
        )

        self.early_modern = TimePeriodPageFactory(
            title="early_modern",
            start_year=1485,
            end_year=1714,
            parent=self.root_page,
            first_published_at=DATE_1,
        )

        self.postwar = TimePeriodPageFactory(
            title="postwar",
            start_year=1945,
            end_year=2000,
            parent=self.root_page,
            first_published_at=DATE_1,
        )

        self.author_index_page = PeopleIndexPageFactory(
            parent=self.root_page,
            title="people",
            first_published_at=DATE_1,
            alert=self.alert,
        )

        self.author_role = PersonRole(
            name="Author",
            slug="author",
            display_on_card=True,
        )

        self.board_member_role = PersonRole(
            name="Board Member",
            slug="board-member",
            display_on_card=False,
        )

        self.author_page = PersonPageFactory(
            title="author",
            role="Test Author",
            summary="<p>Summary text</p>",
            first_published_at=DATE_1,
            parent=self.author_index_page,
            first_name="John",
            last_name="Smith",
        )

        self.author_role.save()
        self.board_member_role.save()

        self.author_page.roles.add(PersonRoleSelection(role=self.author_role))
        self.author_page.roles.add(PersonRoleSelection(role=self.board_member_role))
        self.author_page.save()

        self.article_index = ArticleIndexPageFactory(
            parent=self.root_page,
            title="article_index",
            first_published_at=DATE_1,
        )

        self.article = ArticlePageFactory(
            parent=self.article_index,
            title="article",
            intro='<p>This is an article with <a linktype="page" id="3">a link to a page</a><page>',
            page_topics=[PageTopic(topic=self.arts)],
            page_time_periods=[
                PageTimePeriod(time_period=self.early_modern),
                PageTimePeriod(time_period=self.postwar),
            ],
            first_published_at=DATE_1,
            published_date=DATE_1,
        )

        self.focused_article = FocusedArticlePageFactory(
            parent=self.article_index,
            title="focused_article",
            page_topics=[PageTopic(topic=self.arts)],
            page_time_periods=[PageTimePeriod(time_period=self.early_modern)],
            author_tags=[AuthorTag(author=self.author_page)],
            first_published_at=DATE_2,
            published_date=DATE_2,
        )

        self.record_article = RecordArticlePageFactory(
            parent=self.article_index,
            title="record_article",
            page_topics=[PageTopic(topic=self.arts)],
            page_time_periods=[PageTimePeriod(time_period=self.early_modern)],
            first_published_at=DATE_3,
            published_date=DATE_3,
        )

        self.BODY_JSON = [
            {
                "id": "9da308ae-afea-4177-b200-bd3d50aae884",
                "type": "content_section",
                "value": {
                    "content": [
                        {
                            "id": "f57341a8-1240-4198-a458-902eccef66cd",
                            "type": "paragraph",
                            "value": {
                                "text": '<p data-block-key="5hpue">Here\'s some paragraph text! <b>Bold </b><i>Italic</i></p><ol><li data-block-key="4df22"><i> </i>Numbered list</li></ol><ul><li data-block-key="5d4k9">Bulleted list</li></ul><p data-block-key="ddjmp"><a href="https://google.com">Linked to Google</a></p>'
                            },
                        },
                        {
                            "id": "be9a28f4-0067-4922-a6fa-fd118b7c0be9",
                            "type": "quote",
                            "value": {
                                "quote": '<p data-block-key="xhdo0">Quote text</p>',
                                "attribution": "John Smith",
                                "source": {
                                    "citation": None,
                                    "source_link": {
                                        "citation_internal_link": None,
                                        "citation_external_link": "",
                                    },
                                },
                            },
                        },
                        {
                            "id": "c8d4e6f7-8901-4a5b-c6d7-e8f9a0b1c2d3",
                            "type": "code",
                            "value": {
                                "language": "python",
                                "code": 'def hello_world():\n    print("Hello, World!")\n\nhello_world()',
                                "filename": "hello.py",
                                "allow_copying": True,
                            },
                        },
                        {
                            "id": "854cdf5c-c645-4f3b-b5c6-c7920c5a3cd2",
                            "type": "sub_heading",
                            "value": {"heading": "Sub-heading text"},
                        },
                        {
                            "id": "f5e76e88-7ccb-4802-8b6d-feaf5348c742",
                            "type": "image",
                            "value": {
                                "image": self.test_image.id,
                                "caption": '<p data-block-key="apto9">Caption text</p>',
                            },
                        },
                        {
                            "id": "6e6816e0-6634-46cc-bf75-0c7d737a4cb2",
                            "type": "media",
                            "value": {
                                "media": self.test_media.id,
                                "title": "Media title",
                                "thumbnail": self.test_image.id,
                            },
                        },
                        {
                            "id": "b505f636-f3d1-4d4b-b368-69183e324e6e",
                            "type": "featured_record_article",
                            "value": {
                                "page": self.record_article.id,
                            },
                        },
                        {
                            "id": "dc5a68fd-17b2-4722-916b-0a924bdb189a",
                            "type": "promoted_list",
                            "value": {
                                "summary": '<p data-block-key="9rpsq">Summary</p>',
                                "promoted_items": [
                                    {
                                        "id": "b244621d-72e4-491a-a168-499e7f3c382c",
                                        "type": "item",
                                        "value": {
                                            "url": "https://google.com",
                                            "title": "Promoted title",
                                            "description": '<p data-block-key="ig4c0">Promoted description</p>',
                                        },
                                    }
                                ],
                            },
                        },
                        {
                            "id": "48f967ae-4cc6-4f13-bb12-6c648e747ec3",
                            "type": "record_links",
                            "value": {
                                "items": [
                                    {
                                        "id": "acacaa55-924f-4594-bc0b-9f5cb2303ea9",
                                        "type": "item",
                                        "value": {
                                            "record": "D7376859",
                                            "record_dates": "12 April 2021",
                                            "thumbnail_image": self.test_image.id,
                                            "descriptive_title": "Record title",
                                        },
                                    }
                                ]
                            },
                        },
                    ],
                    "heading": "Heading text",
                },
            }
        ]

        self.FEATURED_PAGES_JSON = [
            {
                "id": "f3544bb7-11e1-4894-9e9d-02ada7409600",
                "type": "featuredpages",
                "value": {
                    "items": [
                        {
                            "id": "932d1336-7405-4935-bc3b-ddb8610ab9fa",
                            "type": "item",
                            "value": self.article.id,
                        },
                        {
                            "id": "084374fe-1405-47d0-913d-ed90c3a60b69",
                            "type": "item",
                            "value": self.focused_article.id,
                        },
                    ],
                    "heading": "Featured pages heading",
                    "description": "Featured pages description",
                },
            }
        ]

        self.witchcraft, _ = ArticleTag.objects.get_or_create(
            name="Witchcraft", defaults={"skos_id": "Witchcraft"}
        )
        self.medicine, _ = ArticleTag.objects.get_or_create(
            name="Medicine", defaults={"skos_id": "Medicine"}
        )
        self.article.tags.add(self.witchcraft)
        self.article.body = self.BODY_JSON
        self.article.save()

        self.focused_article.tags.add(self.medicine)
        self.focused_article.tags.add(self.witchcraft)
        self.focused_article.save()

        self.article_index.featured_article = self.article
        self.article_index.featured_pages = self.FEATURED_PAGES_JSON
        self.article_index.save()

        self.highlight_gallery = HighlightGalleryPageFactory(
            parent=self.arts,
            title="highlight_gallery",
            featured_article=self.article,
            page_highlights=[
                Highlight(
                    image=self.test_image,
                    record="C123",
                    description="<p>Test description</p>",
                )
            ],
            page_topics=[PageTopic(topic=self.arts)],
            page_time_periods=[PageTimePeriod(time_period=self.early_modern)],
            first_published_at=DATE_3,
        )

    def request_api(self, path: str = ""):
        self.maxDiff = None
        with patch(
            "app.media.models.EtnaMedia.file_size",
            new_callable=PropertyMock,
            return_value=0,
        ):
            return self.client.get(
                f"{API_URL}{path}" + ("/" if path else ""),
                format="json",
                HTTP_AUTHORIZATION=f"Token {self.api_token.key}",
            )

    def snapshot_placeholders(self):
        return {
            "HOME_PAGE_ID": str(self.root_page.id),
            "ARTICLE_INDEX_ID": str(self.article_index.id),
            "ARTICLE_ID": str(self.article.id),
            "ALERT_UID": str(self.alert.uid),
            "FOCUSED_ID": str(self.focused_article.id),
            "RECORD_ID": str(self.record_article.id),
            "ARTS_ID": str(self.arts.id),
            "EARLY_MODERN_ID": str(self.early_modern.id),
            "POSTWAR_ID": str(self.postwar.id),
            "AUTHOR_INDEX_ID": str(self.author_index_page.id),
            "AUTHOR_ID": str(self.author_page.id),
            "HIGHLIGHT_GALLERY_ID": str(self.highlight_gallery.id),
            "WAGTAILAPI_BASE_URL": str(settings.WAGTAILAPI_BASE_URL),
        }

    def get_api_data(self, path: str = "") -> str:
        if api_response := self.request_api(path):
            if api_response.status_code == 200:
                return api_response.content.decode("utf-8")
            return f"Endpoint not OK (Error: {api_response.status_code})"
        return f"Unable to request endpoint {API_URL}{path}"

    def replace_placeholders(self, data: str):
        for placeholder, value in self.snapshot_placeholders().items():
            data = data.replace(placeholder, value)

        return data

    def update_expected_result(self, file: str, data: dict):
        placeholders = self.snapshot_placeholders()

        def restore_detail_urls(value):
            if isinstance(value, dict):
                return {
                    key: restore_detail_urls(item)
                    if key != "detail_url"
                    else restore_detail_url(item)
                    for key, item in value.items()
                }
            if isinstance(value, list):
                return [restore_detail_urls(item) for item in value]
            return value

        def restore_detail_url(value):
            if not isinstance(value, str):
                return value
            value = f"WAGTAILAPI_BASE_URL{value}"
            for placeholder, page_id in placeholders.items():
                if placeholder.endswith("_ID"):
                    value = value.replace(f"/{page_id}/", f"/{placeholder}/")
            return value

        expected_data = restore_detail_urls(data)
        expected_json = json.dumps(expected_data, indent=4).replace(
            '"uid": "ALERT_UID"', '"uid": ALERT_UID'
        )
        with open(file, "w") as expected_file:
            expected_file.write(f"{expected_json}\n")
        print(f"Updated API expected result: {os.path.basename(file)}")

    def normalize_json_data(self, data, is_expected=False):
        """Recursively normalize dynamic values in JSON data for comparison."""
        if isinstance(data, dict):
            normalized = {}
            for key, value in data.items():
                # Normalize dynamic fields
                if key == "id" and isinstance(value, int):
                    # Don't compare exact ID values, just verify it's an integer
                    # Use a consistent placeholder for comparison
                    normalized[key] = "ID_PLACEHOLDER"
                elif key == "uuid" and isinstance(value, str):
                    normalized[key] = "UUID_PLACEHOLDER"
                elif key == "uid" and isinstance(value, int):
                    normalized[key] = "ALERT_UID"
                elif key == "created_at" and isinstance(value, str):
                    datetime.fromisoformat(value)
                    normalized[key] = "CREATED_AT_PLACEHOLDER"
                elif key in [
                    "url",
                    "download_url",
                    "file",
                    "html_url",
                    "detail_url",
                    "href",
                ] and isinstance(value, str):
                    # Normalize image URLs and file paths
                    normalized_url = re.sub(
                        r"/media/images/[a-zA-Z0-9_]+\.([a-fA-F0-9]{6,8}\.)?",
                        "/media/images/image.",
                        value,
                    )
                    normalized_url = re.sub(
                        r"\.format-(jpeg|webp)\.(jpegquality|webpquality)-([0-9]+)[a-zA-Z0-9_]*\.(jpg|webp)",
                        r".format-\g<1>.\g<2>-\g<3>.\g<4>",
                        normalized_url,
                    )
                    # Normalize to relative URLs - strip any domain/scheme
                    # This handles both http://localhost/path and https://domain.com/path
                    normalized_url = re.sub(r"^https?://[^/]+", "", normalized_url)
                    normalized[key] = normalized_url
                else:
                    normalized[key] = self.normalize_json_data(value, is_expected)
            return normalized
        if isinstance(data, list):
            return [self.normalize_json_data(item, is_expected) for item in data]
        return data

    def compare_json(self, path: str, json_file: str):
        if api_data_str := self.get_api_data(path):
            if api_data_str.startswith(("Endpoint", "Unable")):
                self.fail(api_data_str)
            else:
                file = os.path.join(FILE_PATH, f"{json_file}.json")
                with open(file) as expected_file:
                    expected_data_str = expected_file.read()

                # Replace placeholders with actual IDs in JSON
                expected_data_str = self.replace_placeholders(expected_data_str)

                # Parse JSON strings into Python objects
                try:
                    expected_data = json.loads(expected_data_str)
                    api_data = json.loads(api_data_str)
                except json.JSONDecodeError as e:
                    self.fail(f"Invalid JSON: {e}")

                # Normalize both datasets (IDs become placeholders)
                expected_data = self.normalize_json_data(
                    expected_data, is_expected=True
                )
                api_data = self.normalize_json_data(api_data, is_expected=False)

                if os.getenv("UPDATE_API_EXPECTED_RESULTS") == "1":
                    if expected_data != api_data:
                        self.update_expected_result(file, api_data)
                    return

                # Compare as Python objects (better diffs)
                self.assertEqual(expected_data, api_data)

    def test_pages_route(self):
        self.compare_json("", "pages")

    def test_sitemap_listing_view(self):
        response = self.request_api("sitemap")
        self.assertEqual(response.status_code, 200)
        data = response.json()

        # Sitemap items should only ever expose these two fields
        for item in data["items"]:
            self.assertEqual(set(item.keys()), {"last_published_at", "url"})

        expected_urls = {
            page.url for page in self.root_page.get_descendants(inclusive=True)
        }
        self.assertEqual({item["url"] for item in data["items"]}, expected_urls)

        matching_items = [
            item for item in data["items"] if item["url"] == self.article.url
        ]
        self.assertEqual(len(matching_items), 1)
        self.assertEqual(
            matching_items[0]["last_published_at"],
            self.article.last_published_at.isoformat().replace("+00:00", "Z"),
        )

    def test_sitemap_listing_view_excludes_restricted_pages(self):
        restriction = PageViewRestriction.objects.create(
            page=self.article_index,
            restriction_type=PageViewRestriction.PASSWORD,
            password="secret",
        )
        try:
            response = self.request_api("sitemap")
            urls = {item["url"] for item in response.json()["items"]}
            # The restricted page and its descendants should be excluded
            self.assertNotIn(self.article_index.url, urls)
            self.assertNotIn(self.article.url, urls)
        finally:
            restriction.delete()

    def test_multiple_page_routes(self):
        cache.delete(f"record_instance_{self.record_article.record}")

        for page in (
            self.article,
            self.focused_article,
            self.record_article,
            self.postwar,
            self.arts,
            self.early_modern,
            self.author_page,
            self.author_index_page,
            self.article_index,
            self.highlight_gallery,
        ):
            with self.subTest(page.title):
                self.compare_json(str(page.id), page.title)

    @patch("app.ciim.client.CIIMClient.get")
    def test_record_article_serializer(self, mock_record):
        mock_record.return_value = {
            "data": [
                {
                    "@template": {
                        "details": {
                            "summaryTitle": "Test record title",
                            "iaid": "C4761957",
                            "referenceNumber": "TEST 1/2/3",
                        }
                    }
                }
            ]
        }
        self.compare_json(
            str(self.record_article.id), f"{self.record_article.title}_serialized"
        )
