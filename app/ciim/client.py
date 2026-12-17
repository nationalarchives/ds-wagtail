import logging
import re

from django.conf import settings
from django.core.cache import cache
from django.core.exceptions import ImproperlyConfigured
from sentry_sdk import capture_message
from tna_utilities.api import SimpleJsonApiClient

logger = logging.getLogger(__name__)

DEFAULT_REFERENCE_NUMBER = "[unknown]"
DEFAULT_SUMMARY_TITLE = "[unknown]"
DEFAULT_IAID = None

IAID_PATTERN = re.compile(r"^[A-Z]{1,3}\d+$", re.IGNORECASE)
HTML_TAG_PATTERN = re.compile(r"<[^>]+>")


class CIIMClient(SimpleJsonApiClient):
    """
    Client for interacting with the CIIM API.
    """

    def __init__(self, api_url: str | None = None, default_params: dict | None = None):
        api_url = api_url or settings.ROSETTA_API_URL
        if not api_url:
            raise ImproperlyConfigured(
                "ROSETTA_API_URL environment variable must be set and cannot be empty."
            )
        if default_params is None:
            default_params = {}
        default_params.update({"filter": "@datatype.base:record"})
        super().__init__(api_url, default_params=default_params, default_headers={})

    def get(self, path: str = "/", headers: dict | None = None) -> dict:
        try:
            return super().get(path=path, headers=headers)
        except Exception:  # noqa: BLE001
            capture_message(
                "CIIMClient.get: Failed to fetch data from CIIM API", level="error"
            )
            return {"data": []}

    def get_record_instance(self) -> dict:
        """
        Get a single record instance from the CIIM API.
        """
        id = self.params.get("id")
        if not id:
            return None

        cache_key = f"record_instance_{id}"
        if cached_record := cache.get(cache_key, None):
            logger.info(
                f'Using cached record for "{id}"',
            )
            return cached_record

        logger.debug(
            f'Getting record instance from CIIM API for ID "{id}"',
        )

        response = self.get(path="/get", headers={})

        if not response or not response.get("data"):
            return {
                "referenceNumber": DEFAULT_REFERENCE_NUMBER,
                "title": DEFAULT_SUMMARY_TITLE,
                "iaid": id,
            }

        try:
            result = response.get("data")[0].get("@template", {}).get("details", {})
        except (IndexError, KeyError):
            result = None
            logger.error(f'Error fetching details in response for IAID "{id}"')

        if result:
            cache.set(
                cache_key,
                result,
                settings.RECORD_DETAILS_CACHE_TIMEOUT,
            )
        else:
            result = {
                "referenceNumber": DEFAULT_REFERENCE_NUMBER,
                "title": DEFAULT_SUMMARY_TITLE,
                "iaid": id,
            }

        return result

    def get_serialized_record(self) -> dict:
        """
        Get a standardised serialized record from the CIIM API for the Wagtail API.
        """
        id = self.params.get("id")

        if not id:
            return None

        if instance := self.get_record_instance():
            details = {
                "title": instance.get("summaryTitle")
                or instance.get("title")
                or DEFAULT_SUMMARY_TITLE,
                "iaid": instance.get("iaid", DEFAULT_IAID),
                "reference_number": instance.get(
                    "referenceNumber", DEFAULT_REFERENCE_NUMBER
                ),
            }
            return details

    def _details_to_summary(self, details: dict) -> dict:
        title = details.get("summaryTitle") or details.get("title") or ""
        return {
            "iaid": details.get("iaid", DEFAULT_IAID),
            "reference_number": details.get("referenceNumber", ""),
            "title": HTML_TAG_PATTERN.sub("", title),
        }

    def _extract_details(self, response: dict) -> list[dict]:
        results = []
        for item in (response or {}).get("data", []):
            details = item.get("@template", {}).get("details", {})
            if details.get("iaid"):
                results.append(self._details_to_summary(details))
        return results

    def find_record(self, iaid: str) -> dict | None:
        """
        Look up a single record by exact IAID. Returns None if it does not exist.
        """
        if not iaid or not IAID_PATTERN.match(iaid.strip()):
            return None
        client = CIIMClient(default_params={"id": iaid.strip()})
        results = client._extract_details(client.get(path="/get"))
        return results[0] if results else None

    def find_by_reference(self, reference: str) -> list[dict]:
        """
        Look up records by exact catalogue reference.
        """
        client = CIIMClient(default_params={"size": 5})
        client.params["filter"] = [
            "@datatype.base:record",
            f"referenceNumber:{reference}",
        ]
        return client._extract_details(client.get(path="/search"))

    def search_records(self, term: str, size: int = 10) -> list[dict]:
        """
        Search for records by IAID or free-text search term.

        An IAID-shaped term is resolved with an exact lookup first. Otherwise
        records with exactly matching catalogue reference are listed ahead of
        the keyword search results.
        """
        term = " ".join((term or "").split())
        if not term:
            return []

        if IAID_PATTERN.match(term) and (record := self.find_record(term.upper())):
            return [record]

        client = CIIMClient(default_params={"q": term, "size": size})
        results = client._extract_details(client.get(path="/search"))
        exact = self.find_by_reference(term)
        exact_iaids = {record["iaid"] for record in exact}
        return exact + [r for r in results if r["iaid"] not in exact_iaids]
