from django.http import JsonResponse

from .client import CIIMClient


def record_search(request):
    """
    JSON search of CIIM records by IAID or search term for the admin picker.
    """
    results = CIIMClient().search_records(request.GET.get("q", ""))
    return JsonResponse({"results": results})
