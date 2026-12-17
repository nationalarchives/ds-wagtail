from django.urls import path
from wagtail import hooks

from .admin_views import record_search


@hooks.register("register_admin_urls")
def register_record_search_url():
    return [path("ciim/record-search/", record_search, name="ciim_record_search")]
