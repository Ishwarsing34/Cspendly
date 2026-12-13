"""Tests for the profile page UI: date presets, collapsible filter and table markup."""
import re
from datetime import date, timedelta

import pytest

from app import _active_filter_count, _date_presets
from helpers import add, uid


def filters(start=None, end=None, categories=()):
    return {"start_date": start, "end_date": end, "categories": list(categories)}


def active(presets):
    return [p["label"] for p in presets if p["active"]]


def urls(presets):
    return {p["label"]: p["url"] for p in presets}


def preset_links(html):
    """(href, is_current, label) for each preset link, in page order."""
    found = re.findall(r'<a class="date-preset" href="([^"]*)"( aria-current="true")?>([^<]*)</a>', html)
    return [(href, bool(current), label) for href, current, label in found]


def panel_is_open(html):
    return re.search(r'<details class="filter-panel" open>', html) is not None


# ---------------------------------------------------------------- presets (unit)

def test_preset_ranges_mid_month():
    assert urls(_date_presets(date(2026, 5, 17), filters(), [])) == {
        "All time": "/profile",
        "This month": "/profile?start=2026-05-01&end=2026-05-17",
        "Last 30 days": "/profile?start=2026-04-18&end=2026-05-17",
        "This year": "/profile?start=2026-01-01&end=2026-05-17",
    }


@pytest.mark.parametrize(
    "today, label, start",
    [
        (date(2026, 5, 1), "This month", "2026-05-01"),
        (date(2026, 1, 1), "This year", "2026-01-01"),
        (date(2028, 2, 29), "Last 30 days", "2028-01-31"),
    ],
)
def test_preset_boundaries(today, label, start):
    url = urls(_date_presets(today, filters(), []))[label]
    assert url == f"/profile?start={start}&end={today.isoformat()}"


def test_presets_keep_each_category_once():
    presets = _date_presets(date(2026, 5, 17), filters(categories=["Food", "Food", "Bills"]), [])
    assert urls(presets)["All time"] == "/profile?category=Food&category=Bills"
    assert urls(presets)["This month"].endswith("end=2026-05-17&category=Food&category=Bills")


@pytest.mark.parametrize(
    "start, end, expected",
    [
        (None, None, ["All time"]),
        (date(2026, 5, 1), date(2026, 5, 17), ["This month"]),
        (date(2026, 5, 2), date(2026, 5, 17), []),
        (date(2026, 5, 1), None, []),
    ],
)
def test_active_preset(start, end, expected):
    assert active(_date_presets(date(2026, 5, 17), filters(start, end), [])) == expected


def test_only_first_of_identical_ranges_is_active():
    today = date(2026, 1, 1)
    assert active(_date_presets(today, filters(today, today), [])) == ["This month"]


def test_errors_mark_no_preset():
    assert active(_date_presets(date(2026, 5, 17), filters(), ["bad date"])) == []


def test_filter_count():
    day = date(2026, 5, 1)
    assert _active_filter_count(filters(), []) == 0
    assert _active_filter_count(filters(day, day), []) == 1
    assert _active_filter_count(filters(day, None, ["Food", "Food", "Bills"]), []) == 3
    assert _active_filter_count(filters(categories=["Food"]), ["bad date"]) == 0


# ---------------------------------------------------------------- page

def test_plain_visit_has_closed_panel_and_all_time_current(seeded):
    html = seeded.get("/profile").text
    assert not panel_is_open(html)
    assert "<summary>Filter</summary>" in html
    links = preset_links(html)
    assert [label for _, _, label in links] == ["All time", "This month", "Last 30 days", "This year"]
    assert [label for _, current, label in links if current] == ["All time"]


def test_filtered_page_opens_panel_and_shows_count(seeded):
    html = seeded.get("/profile?start=2026-01-01&category=Food&category=Bills").text
    assert panel_is_open(html)
    assert "<summary>Filter (3)</summary>" in html
    assert not any(current for _, current, _ in preset_links(html))


def test_invalid_date_opens_panel_without_current_preset(seeded):
    html = seeded.get("/profile?start=nope").text
    assert panel_is_open(html)
    assert not any(current for _, current, _ in preset_links(html))


def test_following_a_preset_applies_its_range(signed_in, db_path):
    today = date.today()
    add(db_path, uid(db_path), 10, "Food", today.isoformat(), "Recent")
    add(db_path, uid(db_path), 20, "Food", (today - timedelta(days=400)).isoformat(), "Ancient")
    links = {label: href for href, _, label in preset_links(signed_in.get("/profile").text)}
    html = signed_in.get(links["Last 30 days"].replace("&amp;", "&")).text
    assert "Recent" in html and "Ancient" not in html
    assert [label for _, current, label in preset_links(html) if current] == ["Last 30 days"]


def test_hostile_query_values_are_not_copied_into_preset_links(seeded):
    html = seeded.get('/profile?start="><img src=x>&category=<script>').text
    for href, _, _ in preset_links(html):
        assert href == "/profile" or re.fullmatch(r"/profile\?start=[\d-]+&amp;end=[\d-]+", href)
    assert "<img src=x>" not in html and "<script>" not in html.split("<main")[1].split("</main>")[0]


def test_category_is_shown_as_badge_in_bare_cell(seeded):
    assert '<td><span class="category-badge">Food</span></td>' in seeded.get("/profile").text


def test_account_details_are_in_sidebar(seeded):
    html = seeded.get("/profile").text
    sidebar = re.search(r'<aside class="auth-card profile-sidebar".*?</aside>', html, re.S).group(0)
    assert sidebar.count("<dt>") == 3 and "profile-signout" in sidebar


def test_other_auth_pages_do_not_use_profile_layout(client):
    for url in ("/login", "/register"):
        assert "profile-" not in client.get(url).text
