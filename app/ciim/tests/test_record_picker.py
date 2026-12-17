from unittest.mock import patch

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
    @patch.object(CIIMClient, "get")
    def test_iaid_uses_exact_lookup(self, mock_get):
        mock_get.return_value = {"data": [_item("C123", "WO 1/1")]}
        results = CIIMClient().search_records("c123")
        self.assertEqual(results[0]["iaid"], "C123")
        mock_get.assert_called_once_with(path="/get")

    @patch.object(CIIMClient, "get")
    def test_exact_reference_listed_first_without_duplicates(self, mock_get):
        mock_get.side_effect = [
            {
                "data": [
                    _item("C2", "WO 9/1/230", "<mark>Other</mark>"),
                    _item("C1", "WO 9/1/23"),
                ]
            },
            {"data": [_item("C1", "WO 9/1/23")]},
        ]
        results = CIIMClient().search_records("WO 9/1/23")
        self.assertEqual([r["iaid"] for r in results], ["C1", "C2"])
        self.assertEqual(results[1]["title"], "Other")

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
