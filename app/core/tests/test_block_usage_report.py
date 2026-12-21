from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse


class BlockUsageReportTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        user_model = get_user_model()
        cls.superuser = user_model.objects.create_superuser(
            username="block-report-superuser",
            email="block-report-superuser@example.com",
            password="password123",
        )

    def test_block_usage_report_renders_for_superuser(self):
        self.client.force_login(self.superuser)

        with (
            patch(
                "app.core.admin_views.get_block_type_names",
                return_value=["image", "paragraph"],
            ),
            patch(
                "app.core.admin_views.get_block_usage_with_pages",
                return_value={
                    "GeneralPage.body": {
                        "paragraph": {
                            "count": 3,
                            "pages": [
                                {
                                    "id": 123,
                                    "title": "Getting started",
                                    "page_type": "GeneralPage",
                                    "occurrences": 2,
                                },
                                {
                                    "id": 456,
                                    "title": "Help",
                                    "page_type": "GeneralPage",
                                    "occurrences": 1,
                                },
                            ],
                        },
                        "image": {
                            "count": 1,
                            "pages": [
                                {
                                    "id": 789,
                                    "title": "Gallery",
                                    "page_type": "GeneralPage",
                                    "occurrences": 1,
                                }
                            ],
                        },
                    }
                },
            ),
        ):
            response = self.client.get(reverse("block_usage_report"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Block usage report")
        self.assertContains(response, "GeneralPage.body")
        self.assertContains(response, "paragraph")
        self.assertContains(response, "3")
        self.assertContains(response, "Getting started")
        self.assertContains(response, "Gallery")
        self.assertContains(response, "2 uses")
        self.assertContains(response, "1 use")
        self.assertEqual(response.context["total_blocks"], 4)

    def test_block_usage_report_passes_filter_to_query(self):
        self.client.force_login(self.superuser)

        with (
            patch(
                "app.core.admin_views.get_block_type_names",
                return_value=["image", "paragraph"],
            ),
            patch(
                "app.core.admin_views.get_block_usage_with_pages", return_value={}
            ) as mocked,
        ):
            response = self.client.get(
                reverse("block_usage_report"), {"block": "paragraph"}
            )

        self.assertEqual(response.status_code, 200)
        mocked.assert_called_once()
        self.assertEqual(
            mocked.call_args.kwargs["specific_block"],
            "paragraph",
        )
        self.assertEqual(response.context["selected_block"], "paragraph")
        self.assertContains(response, "No blocks found for the current filter.")

    def test_block_usage_report_surfaces_processing_errors(self):
        self.client.force_login(self.superuser)

        class TestModel:
            __name__ = "BrokenPage"

        class TestField:
            name = "body"

        def usage_with_error(*args, **kwargs):
            kwargs["error_log"](
                TestModel, TestField(), ValueError("invalid stream data")
            )
            return {}

        with (
            patch(
                "app.core.admin_views.get_block_type_names",
                return_value=[],
            ),
            patch(
                "app.core.admin_views.get_block_usage_with_pages",
                side_effect=usage_with_error,
            ),
        ):
            response = self.client.get(reverse("block_usage_report"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            "Some StreamFields could not be processed:",
        )
        self.assertEqual(
            response.context["processing_errors"],
            ["TestModel.body: invalid stream data"],
        )

    def test_block_usage_report_handles_invalid_page_numbers(self):
        self.client.force_login(self.superuser)

        usage = {
            f"Page{index}.body": {
                "paragraph": {
                    "count": 1,
                    "pages": [],
                }
            }
            for index in range(6)
        }

        with (
            patch(
                "app.core.admin_views.get_block_type_names",
                return_value=["paragraph"],
            ),
            patch(
                "app.core.admin_views.get_block_usage_with_pages",
                return_value=usage,
            ),
        ):
            invalid_response = self.client.get(
                reverse("block_usage_report"),
                {"page": "not-a-number"},
            )
            out_of_range_response = self.client.get(
                reverse("block_usage_report"),
                {"page": "999"},
            )

        self.assertEqual(invalid_response.context["page_obj"].number, 1)
        self.assertEqual(
            out_of_range_response.context["page_obj"].number,
            out_of_range_response.context["page_obj"].paginator.num_pages,
        )
