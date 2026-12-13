"""Opt-in smoke tests for the public SWAPI using Playwright's APIRequestContext.

These checks require network access and are skipped during the regular offline test run.
Enable them with RUN_SWAPI_LIVE=1.
"""

import os

import pytest
from playwright.sync_api import sync_playwright


BASE_URL = os.getenv("SWAPI_BASE_URL", "https://swapi.dev/api/").rstrip("/") + "/"
TIMEOUT_MS = 15_000

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_SWAPI_LIVE") != "1",
    reason="Set RUN_SWAPI_LIVE=1 to run tests against the public SWAPI",
)


@pytest.fixture(scope="module")
def api_request():
    with sync_playwright() as playwright:
        request = playwright.request.new_context(
            base_url=BASE_URL,
            timeout=TIMEOUT_MS,
            extra_http_headers={"Accept": "application/json"},
        )
        try:
            yield request
        finally:
            request.dispose()


def test_api_root_returns_expected_categories(api_request):
    response = api_request.get("")
    assert response.status == 200
    assert "application/json" in response.headers.get("content-type", "")

    payload = response.json()
    assert isinstance(payload, dict)
    assert {"people", "planets", "films"}.issubset(payload)


def test_people_pagination_returns_distinct_records(api_request):
    first_response = api_request.get("people/?page=1")
    assert first_response.status == 200
    first_page = first_response.json()

    assert isinstance(first_page.get("results"), list)
    assert first_page["results"]
    assert isinstance(first_page.get("count"), int)
    assert first_page.get("next")

    for person in first_page["results"]:
        assert isinstance(person.get("name"), str)
        assert isinstance(person.get("url"), str)

    next_url = first_page["next"]
    assert next_url.startswith(BASE_URL)

    second_response = api_request.get(next_url)
    assert second_response.status == 200
    second_page = second_response.json()
    assert isinstance(second_page.get("results"), list)
    assert second_page["results"]

    first_urls = {person["url"] for person in first_page["results"]}
    second_urls = {person["url"] for person in second_page["results"]}
    assert first_urls.isdisjoint(second_urls)


def test_unknown_resource_returns_404(api_request):
    response = api_request.get("this-resource-does-not-exist/")
    assert response.status == 404
