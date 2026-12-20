"""Tests for the interactive Funeral & Service Wishes Wizard and Estate Asset Distribution Planner."""
from __future__ import annotations

import io
import json
import zipfile

import pytest
from django.urls import reverse

from siteapp.planning.models import LifePlan, WishesWorksheet
from siteapp.planning.wizards import (
    compute_estate_summary,
    sanitize_estate_plan_payload,
    sanitize_funeral_wizard_payload,
    summarize_funeral_wizard,
)
from siteapp.stewardship.models import StewardAssignment


@pytest.mark.django_db
def test_funeral_wizard_get_renders_accessible_5_step_ui(client, fictional_family):
    """GET /plan/funeral-wizard/ renders all 5 steps and meets core accessibility landmarks."""
    client.force_login(fictional_family["arthur"])
    resp = client.get(reverse("planning:funeral_wizard"))
    assert resp.status_code == 200
    html = resp.content.decode()

    assert html.count("<h1") == 1
    assert 'id="main-content"' in html
    assert "label for=" in html
    assert html.count("wizard-panel") == 5
    assert "Open casket viewing" in html
    assert "Closed casket" in html
    assert "Cremation" in html
    assert "Natural / green burial" in html


@pytest.mark.django_db
def test_funeral_wizard_post_persists_syncs_and_stays_private(client, fictional_family):
    """Submitting the funeral wizard persists structured JSON, syncs LifePlan fields, and stays private."""
    arthur = fictional_family["arthur"]
    clara = fictional_family["clara"]
    StewardAssignment.objects.create(
        owner=arthur,
        steward_user=clara,
        invitee_email=clara.email,
        invitee_name=clara.display_name,
        status=StewardAssignment.Status.ACCEPTED,
    )

    client.force_login(arthur)
    payload = {
        "disposition": "burial",
        "casket_viewing": "open_casket",
        "cemetery_status": "Family plot at Riverview Section C",
        "ashes_preference": "invalid_choice_ignored",
        "resting_location_notes": "Near the cedar tree. </script><script>alert(1)</script>",
        "gathering_style": "traditional_funeral",
        "guest_size": "large",
        "tone": "warm_celebratory",
        "livestream": "yes_private",
        "venue_type": "place_of_worship",
        "venue_name": "St. Jude Chapel",
        "venue_city": "Portland, OR",
        "reception": "catered_meal",
        "songs": ["Amazing Grace", "What a Wonderful World", "   "],
        "readings": "Psalm 23",
        "speakers": "Clara Pendelton",
        "flowers_preference": "charity_in_lieu",
        "charity_name": "Oregon Food Bank",
        "dress_or_special_note": "Wear bright colors",
        "extra_service_notes": "Keep eulogies under five minutes.",
    }

    resp = client.post(
        reverse("planning:funeral_wizard"),
        {"wizard_payload": json.dumps(payload)},
    )
    assert resp.status_code == 302
    assert resp["Location"] == reverse("planning:dashboard")

    plan = LifePlan.objects.get(owner=arthur)
    assert plan.disposition_preference == "burial"
    assert plan.funeral_wizard_data["casket_viewing"] == "open_casket"
    assert plan.funeral_wizard_data["ashes_preference"] == ""  # invalid choice sanitized out
    assert plan.funeral_wizard_data["songs"] == ["Amazing Grace", "What a Wonderful World"]
    assert plan.funeral_wizard_data["completed"] is True
    assert "Open casket viewing" in plan.disposition_notes
    assert "St. Jude Chapel" in plan.service_wishes
    assert "Oregon Food Bank" in plan.service_wishes

    # Verify dashboard displays structured chips
    dash_html = client.get(reverse("planning:dashboard")).content.decode()
    assert "Open casket viewing" in dash_html
    assert "Large gathering (75 – 150 people)" in dash_html

    # Verify XSS-safe JSON embedding on subsequent GET of funeral wizard
    wiz_html = client.get(reverse("planning:funeral_wizard")).content.decode()
    assert "</script><script>alert(1)" not in wiz_html

    # Strictly private: anonymous search never leaks Arthur or his funeral wishes
    client.logout()
    search_html = client.get(reverse("memorials:discover"), {"q": "St. Jude Chapel"}).content.decode()
    assert "Arthur Pendelton" not in search_html
    assert "Oregon Food Bank" not in search_html

    # Accepted steward cannot see wishes while owner is living
    client.force_login(clara)
    ws_resp = client.get(reverse("stewardship:workspace", kwargs={"owner_person_id": arthur.person_id}))
    assert ws_resp.status_code == 200
    assert "St. Jude Chapel" not in ws_resp.content.decode()


@pytest.mark.django_db
def test_funeral_wizard_progressive_enhancement_without_js(client, fictional_family):
    """Submitting raw form fields without wizard_payload JSON still works cleanly."""
    arthur = fictional_family["arthur"]
    client.force_login(arthur)
    resp = client.post(
        reverse("planning:funeral_wizard"),
        {
            "disposition": "cremation",
            "ashes_preference": "scatter",
            "gathering_style": "celebration_of_life",
            "guest_size": "medium",
            "venue_type": "outdoor_garden",
            "venue_name": "Laurelhurst Park",
        },
    )
    assert resp.status_code == 302
    plan = LifePlan.objects.get(owner=arthur)
    assert plan.disposition_preference == "cremation"
    assert plan.funeral_wizard_data["ashes_preference"] == "scatter"
    assert "Laurelhurst Park" in plan.service_wishes


def test_compute_estate_summary_math_and_sanitization():
    """Verify asset tally, debt deduction, specific cash gift pool, and Family/Friend/Cause splits."""
    raw = {
        "assets": [
            {
                "category": "real_estate",
                "label": "Family Home",
                "estimated_value": "500,000",
                "estimated_debt": "$100,000",
                "ownership_note": "Sole owner",
            },
            {
                "category": "retirement",
                "label": "401(k)",
                "estimated_value": 200000,
                "estimated_debt": -500,  # invalid negative -> 0
                "ownership_note": "POD beneficiary",
            },
            {
                "category": "invalid_cat",
                "label": "",  # blank label skipped
                "estimated_value": 9999,
            },
        ],
        "specific_gifts": [
            {
                "item": "Grandfather's oak workbench",
                "recipient_name": "Elena",
                "recipient_type": "family",
                "cash_value": 0,
            },
            {
                "item": "College book stipend",
                "recipient_name": "Nora",
                "recipient_type": "friend",
                "cash_value": 20000,
            },
        ],
        "recipients": [
            {"name": "Clara", "type": "family", "relationship": "Daughter", "share_percent": 50},
            {"name": "Elena", "type": "family", "relationship": "Daughter", "share_percent": 30},
            {"name": "Nora", "type": "friend", "relationship": "Neighbor", "share_percent": 5},
            {"name": "Local Library", "type": "cause", "relationship": "Nonprofit", "share_percent": 15},
        ],
        "checked_questions": ["Confirm TOD deed rules in Oregon."],
    }

    cleaned = sanitize_estate_plan_payload(raw)
    assert len(cleaned["assets"]) == 2
    assert cleaned["assets"][1]["estimated_debt"] == 0.0

    summary = compute_estate_summary(cleaned)
    assert summary["total_assets"] == 700000.0
    assert summary["total_debt"] == 100000.0
    assert summary["net_estate"] == 600000.0
    assert summary["total_specific_cash"] == 20000.0
    assert summary["residuary_pool"] == 580000.0
    assert summary["total_allocated_pct"] == 100.0
    assert summary["remaining_pct"] == 0.0
    assert summary["is_balanced"] is True

    # Group totals: Family 80% ($464,000), Friend 5% ($29,000), Cause 15% ($87,000)
    assert summary["group_totals"]["family"] == {"pct": 80.0, "amount": 464000.0}
    assert summary["group_totals"]["friend"] == {"pct": 5.0, "amount": 29000.0}
    assert summary["group_totals"]["cause"] == {"pct": 15.0, "amount": 87000.0}

    assert "Family Home" in summary["asset_categories_text"]
    assert "Local Library" in summary["intended_gifts_text"]


@pytest.mark.django_db
def test_estate_wizard_post_download_and_zip_export(client, fictional_family):
    """Submitting the Estate Planner saves structured tally & splits and renders them in exports."""
    arthur = fictional_family["arthur"]
    client.force_login(arthur)

    # Check GET accessibility and legal notice
    get_resp = client.get(reverse("planning:wishes_wizard"))
    assert get_resp.status_code == 200
    get_html = get_resp.content.decode()
    assert get_html.count("<h1") == 1
    assert 'id="main-content"' in get_html
    assert "NOT a legal will" in get_html
    assert get_html.count("wizard-panel") == 5

    estate_payload = {
        "assets": [
            {
                "category": "real_estate",
                "label": "Cedar Cottage",
                "estimated_value": 400000,
                "estimated_debt": 50000,
                "ownership_note": "Sole owner",
            },
            {
                "category": "bank_cash",
                "label": "Credit Union Savings",
                "estimated_value": 150000,
                "estimated_debt": 0,
                "ownership_note": "POD",
            },
        ],
        "specific_gifts": [
            {
                "item": "Brass compass",
                "recipient_name": "Sam",
                "recipient_type": "friend",
                "cash_value": 0,
                "note": "From our sailing trips",
            },
            {
                "item": "Animal shelter cash gift",
                "recipient_name": "Valley Shelter",
                "recipient_type": "cause",
                "cash_value": 10000,
                "note": "",
            },
        ],
        "recipients": [
            {"name": "Clara", "type": "family", "relationship": "Daughter", "share_percent": 75},
            {"name": "Sam", "type": "friend", "relationship": "Close friend", "share_percent": 10},
            {"name": "Valley Shelter", "type": "cause", "relationship": "Animal charity", "share_percent": 15},
        ],
        "checked_questions": ["Confirm witnessing requirements in Oregon."],
    }

    post_resp = client.post(
        reverse("planning:wishes_wizard"),
        {
            "jurisdiction": "Oregon, USA",
            "dependants_summary": "None",
            "proposed_guardians": "N/A",
            "executor_preferences": "Clara (primary)",
            "questions_for_counsel": "",
            "estate_payload": json.dumps(estate_payload),
        },
    )
    assert post_resp.status_code == 302

    ws = WishesWorksheet.objects.get(owner=arthur)
    assert len(ws.estate_plan_data["assets"]) == 2
    assert len(ws.estate_plan_data["recipients"]) == 3
    assert "Cedar Cottage" in ws.asset_categories
    assert "Valley Shelter" in ws.intended_gifts
    assert "Confirm witnessing requirements in Oregon." in ws.questions_for_counsel

    # Downloadable counsel worksheet includes structured tables & legal disclaimer
    dl_resp = client.get(reverse("planning:download_worksheet"))
    assert dl_resp.status_code == 200
    dl_html = dl_resp.content.decode()
    assert "NOT A LEGAL WILL" in dl_html
    assert "Cedar Cottage" in dl_html
    assert "Brass compass" in dl_html
    assert "Valley Shelter" in dl_html
    assert "500,000" in dl_html  # net estate ($550k - $50k)
    assert "490,000" in dl_html  # remainder pool after $10k specific cash gift

    # Full ZIP export includes structured estate & funeral data in JSON + readable HTML
    zip_resp = client.get(reverse("planning:export_archive"))
    assert zip_resp.status_code == 200
    with zipfile.ZipFile(io.BytesIO(zip_resp.content)) as zf:
        readable = zf.read("my-plan-readable.html").decode()
        data = json.loads(zf.read("my-plan-data.json").decode())
    assert "Cedar Cottage" in readable
    assert "Valley Shelter" in readable
    assert data["estate_worksheet"]["summary"]["net_estate"] == 500000.0
    assert data["estate_worksheet"]["summary"]["total_allocated_pct"] == 100.0


def test_summarize_funeral_wizard_empty_safe():
    """Empty wizard data returns empty chips and text safely."""
    res = summarize_funeral_wizard({})
    assert res == {"chips": [], "disposition_text": "", "service_text": ""}

    sanitized = sanitize_funeral_wizard_payload({"disposition": "bogus"})
    assert sanitized["disposition"] == "undecided"
