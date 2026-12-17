from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

import responses
from django.conf import settings
from django.core.exceptions import ValidationError
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from wagtail.test.utils import WagtailTestUtils

from app.ciim.blocks import RecordChooserBlock
from app.ciim.client import CIIMClient
from app.ciim.fields import RecordField, RecordFormField


def _item(iaid, ref, title="A title"):
    return {
        "@template": {
            "details": {"iaid": iaid, "referenceNumber": ref, "summaryTitle": title}
        }
    }


class SearchRecordsTests(SimpleTestCase):
    @responses.activate
    def test_iaid_uses_exact_lookup(self):
        responses.get(
            f"{settings.ROSETTA_API_URL.rstrip('/')}/get",
            json={"data": [_item("C123", "WO 1/1")]},
        )
        results = CIIMClient().search_records("c123")
        self.assertEqual(results[0]["iaid"], "C123")
        self.assertEqual(len(responses.calls), 1)
        params = parse_qs(urlsplit(responses.calls[0].request.url).query)
        self.assertEqual(params["id"], ["C123"])

    @responses.activate
    def test_unknown_iaid_does_not_fall_back_to_search(self):
        responses.get(f"{settings.ROSETTA_API_URL.rstrip('/')}/get", json={"data": []})
        self.assertEqual(CIIMClient().search_records("C123"), [])
        self.assertEqual(len(responses.calls), 1)

    @responses.activate
    def test_reference_uses_filter_not_free_text(self):
        responses.get(
            f"{settings.ROSETTA_API_URL.rstrip('/')}/search",
            json={"data": [_item("C1", "MAF 73", "<mark>Title</mark>")]},
        )
        results = CIIMClient().search_records(" MAF   73 ", size=3)
        self.assertEqual(results[0]["iaid"], "C1")
        self.assertEqual(results[0]["title"], "Title")
        self.assertEqual(len(responses.calls), 1)
        params = parse_qs(urlsplit(responses.calls[0].request.url).query)
        self.assertEqual(
            params["filter"], ["@datatype.base:record", "referenceNumber:MAF 73"]
        )
        self.assertEqual(params["size"], ["3"])
        self.assertNotIn("q", params)

    def test_blank_term_returns_nothing(self):
        self.assertEqual(CIIMClient().search_records("  "), [])


class RecordValidationTests(SimpleTestCase):
    @patch.object(CIIMClient, "find_record", return_value=None)
    def test_unknown_record_rejected(self, _):
        with self.assertRaises(ValidationError):
            RecordFormField().clean("foobar")

    @patch.object(CIIMClient, "find_record", return_value={"iaid": "C123"})
    def test_known_record_accepted(self, _):
        self.assertEqual(RecordFormField().clean("c123"), "C123")

    @patch.object(CIIMClient, "find_record", return_value=None)
    def test_block_and_model_field_validate(self, _):
        with self.assertRaises(ValidationError):
            RecordChooserBlock().clean("foobar")
        self.assertIsInstance(RecordField().formfield(), RecordFormField)


class RecordSearchViewTests(TestCase, WagtailTestUtils):
    def test_requires_admin_login(self):
        response = self.client.get(reverse("ciim_record_search"), {"q": "C1"})
        self.assertEqual(response.status_code, 302)

    @patch.object(CIIMClient, "search_records", return_value=[{"iaid": "C1"}])
    def test_returns_results(self, _):
        self.login()
        response = self.client.get(reverse("ciim_record_search"), {"q": "C1"})
        self.assertEqual(response.json(), {"results": [{"iaid": "C1"}]})
