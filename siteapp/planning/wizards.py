"""Structured option catalogs, normalization, and tally math for My Plan interactive wizards.

Keeps all funeral-wishes and estate-distribution calculations deterministic,
server-validated, and printable/exportable (and explicitly avoids storing
passwords or financial account numbers).
"""
from __future__ import annotations

from typing import Any

# =============================================================================
# 1. Funeral & Service Wishes Wizard Options
# =============================================================================

DISPOSITION_OPTIONS = [
    {
        "value": "burial",
        "title": "Traditional burial",
        "summary": "Casket burial in a cemetery plot, with optional viewing or chapel service.",
    },
    {
        "value": "cremation",
        "title": "Cremation",
        "summary": "Flexible timing for a memorial gathering, urn placement, or scattering.",
    },
    {
        "value": "green_burial",
        "title": "Natural / green burial",
        "summary": "No embalming; biodegradable shroud or simple pine box in a natural meadow or woodland.",
    },
    {
        "value": "body_donation",
        "title": "Medical or scientific donation",
        "summary": "Whole-body donation to a medical school or research program, with an optional remembrance gathering.",
    },
    {
        "value": "undecided",
        "title": "Undecided / leave to family",
        "summary": "Let my loved ones choose what brings them the most comfort.",
    },
]

CASKET_VIEWING_OPTIONS = [
    ("open_casket", "Open casket viewing", "Allow family and friends to say goodbye in person."),
    ("closed_casket", "Closed casket", "Casket present at the service, remaining closed."),
    ("private_family_viewing", "Private family viewing only", "Brief private goodbye for immediate family before a closed-casket service."),
    ("no_viewing", "No viewing / graveside only", "Skip formal viewing hours altogether."),
    ("simple_pine_shroud", "Simple pine box or natural shroud", "Minimalist, biodegradable container without embalming."),
    ("family_choice", "Family's choice", "I trust my family to decide what feels right."),
]

ASHES_OPTIONS = [
    ("scatter", "Scatter in a meaningful place", "Nature spot, ocean, garden, or family land (where permitted)."),
    ("keep_family", "Keep in an urn with family", "Held at home by a loved one."),
    ("columbarium_burial", "Bury or place in a columbarium", "Permanent marked resting spot in a cemetery or memorial garden."),
    ("divide", "Divide among loved ones", "Small keepsake urns or jewelry for multiple family members."),
    ("family_choice", "Family's choice", "Let my family choose what gives them comfort."),
]

GATHERING_STYLE_OPTIONS = [
    ("traditional_funeral", "Traditional funeral service", "Structured ceremony with readings, music, and eulogies."),
    ("celebration_of_life", "Celebration of life", "Warm, uplifting gathering centered on stories, photos, and favorite memories."),
    ("graveside_woodland", "Graveside or woodland gathering", "Brief, intimate outdoor ceremony at the resting place."),
    ("informal_open_house", "Informal meal or open house", "Relaxed drop-in gathering with food, coffee, and conversation."),
    ("private_none", "Immediate family only / no formal service", "Keep things quiet and private without a public event."),
]

GUEST_SIZE_OPTIONS = [
    ("intimate", "Intimate (under 25 people)"),
    ("medium", "Medium gathering (25 – 75 people)"),
    ("large", "Large gathering (75 – 150 people)"),
    ("open_community", "Open community (150+ people)"),
    ("unsure", "Not sure / family to decide"),
]

TONE_OPTIONS = [
    ("quiet_reflective", "Quiet & reflective"),
    ("warm_celebratory", "Warm & celebratory"),
    ("religious_spiritual", "Religious or spiritual"),
    ("secular_nature", "Secular / nature-focused"),
]

VENUE_OPTIONS = [
    ("place_of_worship", "Place of worship", "Church, synagogue, temple, or mosque."),
    ("funeral_home", "Funeral home chapel", "Full-service chapel coordinated by a funeral director."),
    ("outdoor_garden", "Outdoor park, garden, or meadow", "Natural open-air setting with a weather backup plan."),
    ("family_home", "Family home or backyard", "Intimate gathering in a familiar place."),
    ("community_hall", "Community hall or favorite restaurant", "Welcoming neighborhood space with room for a meal."),
    ("cemetery_graveside", "Cemetery graveside", "Direct gathering at the burial or columbarium site."),
]

RECEPTION_OPTIONS = [
    ("coffee_pastries", "Coffee, tea & light refreshments"),
    ("catered_meal", "Sit-down or buffet meal"),
    ("potluck", "Family potluck / favorite recipes"),
    ("toast", "Toast with a favorite drink"),
    ("none", "No reception needed"),
]

FLOWERS_OPTIONS = [
    ("welcome_flowers", "Flowers are welcome"),
    ("charity_in_lieu", "In lieu of flowers, donations to a favorite cause"),
    ("either", "Either flowers or donations are welcome"),
]

LIVESTREAM_OPTIONS = [
    ("yes_private", "Yes — offer a private livestream for distant loved ones"),
    ("no_in_person", "No — in-person only"),
    ("family_choice", "Let my organizer decide"),
]

# Lookup dicts for clean display labels
_LABEL_MAPS = {
    "disposition": {o["value"]: o["title"] for o in DISPOSITION_OPTIONS},
    "casket_viewing": {v: t for v, t, _ in CASKET_VIEWING_OPTIONS},
    "ashes_preference": {v: t for v, t, _ in ASHES_OPTIONS},
    "gathering_style": {v: t for v, t, _ in GATHERING_STYLE_OPTIONS},
    "guest_size": dict(GUEST_SIZE_OPTIONS),
    "tone": dict(TONE_OPTIONS),
    "venue_type": {v: t for v, t, _ in VENUE_OPTIONS},
    "reception": dict(RECEPTION_OPTIONS),
    "flowers_preference": dict(FLOWERS_OPTIONS),
    "livestream": dict(LIVESTREAM_OPTIONS),
}


def default_funeral_wizard_data(plan=None) -> dict[str, Any]:
    """Return normalized funeral wizard dictionary, seeded from any existing LifePlan values."""
    existing = dict(getattr(plan, "funeral_wizard_data", None) or {})
    disposition = existing.get("disposition") or (plan.disposition_preference if plan else "undecided")
    return {
        "disposition": disposition,
        "casket_viewing": existing.get("casket_viewing", ""),
        "cemetery_status": existing.get("cemetery_status", ""),
        "ashes_preference": existing.get("ashes_preference", ""),
        "resting_location_notes": existing.get("resting_location_notes") or (plan.disposition_notes if plan else ""),
        "gathering_style": existing.get("gathering_style", ""),
        "guest_size": existing.get("guest_size", ""),
        "tone": existing.get("tone", ""),
        "livestream": existing.get("livestream", ""),
        "venue_type": existing.get("venue_type", ""),
        "venue_name": existing.get("venue_name", ""),
        "venue_city": existing.get("venue_city", ""),
        "reception": existing.get("reception", ""),
        "songs": list(existing.get("songs") or []),
        "readings": existing.get("readings", ""),
        "speakers": existing.get("speakers", ""),
        "flowers_preference": existing.get("flowers_preference", ""),
        "charity_name": existing.get("charity_name", ""),
        "dress_or_special_note": existing.get("dress_or_special_note", ""),
        "extra_service_notes": existing.get("extra_service_notes", ""),
        "completed": bool(existing.get("completed", False)),
    }


def sanitize_funeral_wizard_payload(raw: dict[str, Any]) -> dict[str, Any]:
    """Validate and clean incoming funeral wizard JSON payload."""
    def _clean_choice(key: str, val: Any) -> str:
        s = str(val or "").strip()
        return s if s in _LABEL_MAPS[key] else ""

    def _clean_str(val: Any, max_len: int = 400) -> str:
        return str(val or "").strip()[:max_len]

    songs_raw = raw.get("songs") or []
    songs = [str(s).strip()[:160] for s in songs_raw if str(s).strip()][:15]

    disposition = _clean_choice("disposition", raw.get("disposition")) or "undecided"
    return {
        "disposition": disposition,
        "casket_viewing": _clean_choice("casket_viewing", raw.get("casket_viewing")),
        "cemetery_status": _clean_str(raw.get("cemetery_status"), 120),
        "ashes_preference": _clean_choice("ashes_preference", raw.get("ashes_preference")),
        "resting_location_notes": _clean_str(raw.get("resting_location_notes"), 1000),
        "gathering_style": _clean_choice("gathering_style", raw.get("gathering_style")),
        "guest_size": _clean_choice("guest_size", raw.get("guest_size")),
        "tone": _clean_choice("tone", raw.get("tone")),
        "livestream": _clean_choice("livestream", raw.get("livestream")),
        "venue_type": _clean_choice("venue_type", raw.get("venue_type")),
        "venue_name": _clean_str(raw.get("venue_name"), 180),
        "venue_city": _clean_str(raw.get("venue_city"), 120),
        "reception": _clean_choice("reception", raw.get("reception")),
        "songs": songs,
        "readings": _clean_str(raw.get("readings"), 600),
        "speakers": _clean_str(raw.get("speakers"), 400),
        "flowers_preference": _clean_choice("flowers_preference", raw.get("flowers_preference")),
        "charity_name": _clean_str(raw.get("charity_name"), 180),
        "dress_or_special_note": _clean_str(raw.get("dress_or_special_note"), 400),
        "extra_service_notes": _clean_str(raw.get("extra_service_notes"), 1000),
        "completed": True,
    }


def summarize_funeral_wizard(data: dict[str, Any]) -> dict[str, Any]:
    """Generate human-readable summary bullets, chips, and plain-text sync strings."""
    if not data:
        return {"chips": [], "disposition_text": "", "service_text": ""}

    chips: list[str] = []
    for key in ("disposition", "casket_viewing", "ashes_preference", "gathering_style", "guest_size", "venue_type"):
        val = data.get(key)
        if val and val in _LABEL_MAPS[key]:
            chips.append(_LABEL_MAPS[key][val])

    disp_lines: list[str] = []
    if data.get("casket_viewing") in _LABEL_MAPS["casket_viewing"]:
        disp_lines.append(f"Casket / viewing: {_LABEL_MAPS['casket_viewing'][data['casket_viewing']]}.")
    if data.get("ashes_preference") in _LABEL_MAPS["ashes_preference"]:
        disp_lines.append(f"Ashes / urn wishes: {_LABEL_MAPS['ashes_preference'][data['ashes_preference']]}.")
    if data.get("cemetery_status"):
        disp_lines.append(f"Cemetery / plot status: {data['cemetery_status']}.")
    if data.get("resting_location_notes"):
        disp_lines.append(data["resting_location_notes"])

    svc_lines: list[str] = []
    if data.get("gathering_style") in _LABEL_MAPS["gathering_style"]:
        svc_lines.append(f"Gathering style: {_LABEL_MAPS['gathering_style'][data['gathering_style']]}")
    if data.get("guest_size") in _LABEL_MAPS["guest_size"]:
        svc_lines.append(f"Expected size: {_LABEL_MAPS['guest_size'][data['guest_size']]}")
    if data.get("tone") in _LABEL_MAPS["tone"]:
        svc_lines.append(f"Tone: {_LABEL_MAPS['tone'][data['tone']]}")
    if data.get("venue_type") in _LABEL_MAPS["venue_type"]:
        venue_desc = _LABEL_MAPS["venue_type"][data["venue_type"]]
        if data.get("venue_name"):
            venue_desc += f" — {data['venue_name']}"
        if data.get("venue_city"):
            venue_desc += f" ({data['venue_city']})"
        svc_lines.append(f"Venue: {venue_desc}")
    if data.get("livestream") in _LABEL_MAPS["livestream"]:
        svc_lines.append(f"Livestream: {_LABEL_MAPS['livestream'][data['livestream']]}")
    if data.get("reception") in _LABEL_MAPS["reception"]:
        svc_lines.append(f"Reception: {_LABEL_MAPS['reception'][data['reception']]}")
    if data.get("songs"):
        svc_lines.append("Music: " + "; ".join(data["songs"]))
    if data.get("readings"):
        svc_lines.append(f"Readings: {data['readings']}")
    if data.get("speakers"):
        svc_lines.append(f"Speakers / officiant: {data['speakers']}")
    if data.get("flowers_preference") in _LABEL_MAPS["flowers_preference"]:
        fl = _LABEL_MAPS["flowers_preference"][data["flowers_preference"]]
        if data.get("charity_name"):
            fl += f" ({data['charity_name']})"
        svc_lines.append(f"Flowers / memorials: {fl}")
    if data.get("dress_or_special_note"):
        svc_lines.append(f"Special note: {data['dress_or_special_note']}")
    if data.get("extra_service_notes"):
        svc_lines.append(data["extra_service_notes"])

    return {
        "chips": chips,
        "disposition_text": "\n".join(disp_lines),
        "service_text": "\n".join(svc_lines),
    }


# =============================================================================
# 2. Estate & Asset Distribution Planner
# =============================================================================

ASSET_CATEGORIES = [
    ("real_estate", "Real Estate & Home"),
    ("bank_cash", "Checking, Savings & CDs"),
    ("retirement", "Retirement Accounts (IRA / 401k)"),
    ("investments", "Brokerage & Investments"),
    ("insurance", "Life Insurance"),
    ("vehicles", "Vehicles, Boats & Equipment"),
    ("keepsakes", "Heirlooms, Tools, Art & Jewelry"),
    ("business_other", "Business Interests or Other"),
]

ASSET_CATEGORY_LABELS = dict(ASSET_CATEGORIES)

RECIPIENT_TYPES = [
    ("family", "Family"),
    ("friend", "Friend"),
    ("cause", "Charity / Cause"),
]

RECIPIENT_TYPE_LABELS = dict(RECIPIENT_TYPES)

COUNSEL_QUESTION_SUGGESTIONS = [
    "Review beneficiary forms on retirement accounts and life insurance so they match my overall plan.",
    "Confirm witnessing and notarization requirements for a valid will in my state.",
    "Discuss whether a revocable living trust or transfer-on-death deed makes sense for my home.",
    "Confirm healthcare directive (living will) and durable power of attorney documents.",
    "Review guardianship nominations for minor dependants or care plans for pets.",
    "Check how charitable gifts or specific keepsakes should be documented cleanly.",
]


def _safe_nonneg_float(val: Any) -> float:
    try:
        num = float(str(val).replace(",", "").replace("$", "").strip() or 0)
    except (ValueError, TypeError):
        return 0.0
    if num < 0 or num > 1_000_000_000:
        return 0.0
    return round(num, 2)


def default_estate_plan_data(worksheet=None) -> dict[str, Any]:
    existing = dict(getattr(worksheet, "estate_plan_data", None) or {})
    return {
        "assets": list(existing.get("assets") or []),
        "recipients": list(existing.get("recipients") or []),
        "specific_gifts": list(existing.get("specific_gifts") or []),
        "checked_questions": list(existing.get("checked_questions") or []),
    }


def sanitize_estate_plan_payload(raw: dict[str, Any]) -> dict[str, Any]:
    """Validate and clean assets, recipients (family/friends/causes), and specific gifts."""
    assets = []
    for idx, a in enumerate((raw.get("assets") or [])[:50]):
        if not isinstance(a, dict):
            continue
        label = str(a.get("label") or "").strip()[:140]
        if not label:
            continue
        cat = str(a.get("category") or "business_other").strip()
        if cat not in ASSET_CATEGORY_LABELS:
            cat = "business_other"
        assets.append(
            {
                "id": str(a.get("id") or f"asset-{idx + 1}")[:40],
                "category": cat,
                "label": label,
                "estimated_value": _safe_nonneg_float(a.get("estimated_value")),
                "estimated_debt": _safe_nonneg_float(a.get("estimated_debt")),
                "ownership_note": str(a.get("ownership_note") or "").strip()[:120],
            }
        )

    recipients = []
    for idx, r in enumerate((raw.get("recipients") or [])[:40]):
        if not isinstance(r, dict):
            continue
        name = str(r.get("name") or "").strip()[:140]
        if not name:
            continue
        rtype = str(r.get("type") or "family").strip()
        if rtype not in RECIPIENT_TYPE_LABELS:
            rtype = "family"
        pct = _safe_nonneg_float(r.get("share_percent"))
        pct = min(pct, 100.0)
        recipients.append(
            {
                "id": str(r.get("id") or f"rec-{idx + 1}")[:40],
                "name": name,
                "type": rtype,
                "relationship": str(r.get("relationship") or "").strip()[:100],
                "share_percent": round(pct, 1),
            }
        )

    specific_gifts = []
    for idx, g in enumerate((raw.get("specific_gifts") or [])[:40]):
        if not isinstance(g, dict):
            continue
        item = str(g.get("item") or "").strip()[:180]
        rec_name = str(g.get("recipient_name") or "").strip()[:140]
        if not item:
            continue
        specific_gifts.append(
            {
                "id": str(g.get("id") or f"gift-{idx + 1}")[:40],
                "item": item,
                "recipient_name": rec_name or "To be decided",
                "recipient_type": str(g.get("recipient_type") or "family")
                if str(g.get("recipient_type") or "") in RECIPIENT_TYPE_LABELS
                else "family",
                "cash_value": _safe_nonneg_float(g.get("cash_value")),
                "note": str(g.get("note") or "").strip()[:200],
            }
        )

    checked_q = [str(q).strip()[:240] for q in (raw.get("checked_questions") or []) if str(q).strip()][:20]

    return {
        "assets": assets,
        "recipients": recipients,
        "specific_gifts": specific_gifts,
        "checked_questions": checked_q,
    }


def compute_estate_summary(data: dict[str, Any]) -> dict[str, Any]:
    """Compute live asset tally, net estate, specific cash gifts, and per-recipient allocations."""
    assets = data.get("assets") or []
    recipients = data.get("recipients") or []
    specific_gifts = data.get("specific_gifts") or []

    total_assets = round(sum(float(a.get("estimated_value") or 0) for a in assets), 2)
    total_debt = round(sum(float(a.get("estimated_debt") or 0) for a in assets), 2)
    net_estate = max(0.0, round(total_assets - total_debt, 2))

    total_specific_cash = round(sum(float(g.get("cash_value") or 0) for g in specific_gifts), 2)
    residuary_pool = max(0.0, round(net_estate - total_specific_cash, 2))

    # Breakdown by asset category
    cat_totals: dict[str, float] = {}
    for a in assets:
        cat = a.get("category") or "business_other"
        net_item = max(0.0, float(a.get("estimated_value") or 0) - float(a.get("estimated_debt") or 0))
        cat_totals[cat] = round(cat_totals.get(cat, 0.0) + net_item, 2)

    category_breakdown = []
    for cat_key, cat_label in ASSET_CATEGORIES:
        amt = cat_totals.get(cat_key, 0.0)
        if amt > 0:
            pct = round((amt / net_estate) * 100, 1) if net_estate > 0 else 0.0
            category_breakdown.append({"key": cat_key, "label": cat_label, "amount": amt, "percent": pct})

    # Per-recipient allocations and group totals (Family / Friends / Causes)
    total_allocated_pct = round(sum(float(r.get("share_percent") or 0) for r in recipients), 1)
    remaining_pct = round(100.0 - total_allocated_pct, 1)

    group_totals = {"family": {"pct": 0.0, "amount": 0.0}, "friend": {"pct": 0.0, "amount": 0.0}, "cause": {"pct": 0.0, "amount": 0.0}}
    recipient_rows = []
    for r in recipients:
        pct = float(r.get("share_percent") or 0)
        est_amount = round(residuary_pool * (pct / 100.0), 2)
        rtype = r.get("type") if r.get("type") in group_totals else "family"
        group_totals[rtype]["pct"] = round(group_totals[rtype]["pct"] + pct, 1)
        group_totals[rtype]["amount"] = round(group_totals[rtype]["amount"] + est_amount, 2)
        recipient_rows.append(
            {
                **r,
                "type_label": RECIPIENT_TYPE_LABELS.get(rtype, "Family"),
                "estimated_amount": est_amount,
            }
        )

    # Human-readable text sync for worksheet export / legacy fields
    asset_lines = [
        f"- {a['label']} ({ASSET_CATEGORY_LABELS.get(a['category'], a['category'])}): "
        f"${a['estimated_value']:,.0f} est."
        + (f" (less ${a['estimated_debt']:,.0f} debt)" if a.get("estimated_debt") else "")
        + (f" — {a['ownership_note']}" if a.get("ownership_note") else "")
        for a in assets
    ]
    gift_lines = []
    for g in specific_gifts:
        line = f"- Specific gift: {g['item']} -> {g['recipient_name']}"
        if g.get("cash_value"):
            line += f" (${g['cash_value']:,.0f})"
        if g.get("note"):
            line += f" ({g['note']})"
        gift_lines.append(line)
    for row in recipient_rows:
        if row["share_percent"] > 0:
            gift_lines.append(
                f"- Remainder share ({row['type_label']}): {row['name']} — {row['share_percent']:g}% "
                f"(~${row['estimated_amount']:,.0f} est.)"
            )

    return {
        "asset_count": len(assets),
        "recipient_count": len(recipients),
        "specific_gift_count": len(specific_gifts),
        "total_assets": total_assets,
        "total_debt": total_debt,
        "net_estate": net_estate,
        "total_specific_cash": total_specific_cash,
        "residuary_pool": residuary_pool,
        "total_allocated_pct": total_allocated_pct,
        "remaining_pct": remaining_pct,
        "is_balanced": abs(total_allocated_pct - 100.0) < 0.05 and len(recipients) > 0,
        "category_breakdown": category_breakdown,
        "recipient_rows": recipient_rows,
        "group_totals": group_totals,
        "asset_categories_text": "\n".join(asset_lines),
        "intended_gifts_text": "\n".join(gift_lines),
    }
