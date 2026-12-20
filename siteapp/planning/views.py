"""Views for My Plan workspace, interactive Funeral & Estate wizards, memories, media serving, and exports."""
from __future__ import annotations

import io
import json
import zipfile
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import FileResponse, Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.utils import timezone
from django.views.decorators.http import require_POST

from siteapp.accounts.models import AccessGrant, record_audit
from siteapp.jobs.tasks import enqueue_photo_processing
from siteapp.stewardship.models import StewardAssignment

from .forms import LifePlanForm, PlanMemoryForm, WishesWorksheetForm
from .models import LifePlan, PlanMemory, WishesWorksheet
from .wizards import (
    ASHES_OPTIONS,
    ASSET_CATEGORIES,
    CASKET_VIEWING_OPTIONS,
    COUNSEL_QUESTION_SUGGESTIONS,
    DISPOSITION_OPTIONS,
    FLOWERS_OPTIONS,
    GATHERING_STYLE_OPTIONS,
    GUEST_SIZE_OPTIONS,
    LIVESTREAM_OPTIONS,
    RECEPTION_OPTIONS,
    RECIPIENT_TYPES,
    TONE_OPTIONS,
    VENUE_OPTIONS,
    compute_estate_summary,
    default_estate_plan_data,
    default_funeral_wizard_data,
    sanitize_estate_plan_payload,
    sanitize_funeral_wizard_payload,
    summarize_funeral_wizard,
)


def get_or_create_plan(user) -> LifePlan:
    plan, _ = LifePlan.objects.get_or_create(
        owner=user,
        defaults={"memorial_preferred_name": user.full_display_name},
    )
    return plan


@login_required
def dashboard_view(request):
    """Main 'My Plan' private workspace screen with interactive wizard summaries."""
    plan = get_or_create_plan(request.user)
    memories = plan.memories.all()
    stewards = StewardAssignment.objects.filter(owner=request.user).exclude(
        status=StewardAssignment.Status.REVOKED
    )
    active_grants = AccessGrant.objects.filter(owner=request.user, revoked_at__isnull=True)
    incoming_grants = [
        g
        for g in AccessGrant.objects.filter(
            recipient_email__iexact=request.user.email, revoked_at__isnull=True
        ).select_related("owner")
        if g.is_currently_accessible_by(request.user)
    ]
    steward_for = StewardAssignment.objects.filter(
        steward_user=request.user,
        status=StewardAssignment.Status.ACCEPTED,
    ).select_related("owner")

    worksheet = WishesWorksheet.objects.filter(owner=request.user).first()
    funeral_data = default_funeral_wizard_data(plan)
    funeral_summary = summarize_funeral_wizard(plan.funeral_wizard_data or {})
    estate_data = default_estate_plan_data(worksheet)
    estate_summary = compute_estate_summary(estate_data)

    return render(
        request,
        "planning/dashboard.html",
        {
            "plan": plan,
            "memories": memories,
            "stewards": stewards,
            "active_grants": active_grants,
            "incoming_grants": incoming_grants,
            "steward_for": steward_for,
            "worksheet": worksheet,
            "funeral_data": funeral_data,
            "funeral_summary": funeral_summary,
            "estate_summary": estate_summary,
        },
    )


@login_required
def funeral_wizard_view(request):
    """Interactive 5-step Funeral & Service Wishes Wizard."""
    plan = get_or_create_plan(request.user)
    initial_data = default_funeral_wizard_data(plan)

    if request.method == "POST":
        raw_json = request.POST.get("wizard_payload", "").strip()
        if raw_json:
            try:
                parsed = json.loads(raw_json)
            except json.JSONDecodeError:
                parsed = {}
        else:
            # Progressive-enhancement fallback if JS is disabled
            parsed = {
                "disposition": request.POST.get("disposition", plan.disposition_preference),
                "casket_viewing": request.POST.get("casket_viewing", ""),
                "cemetery_status": request.POST.get("cemetery_status", ""),
                "ashes_preference": request.POST.get("ashes_preference", ""),
                "resting_location_notes": request.POST.get("resting_location_notes", ""),
                "gathering_style": request.POST.get("gathering_style", ""),
                "guest_size": request.POST.get("guest_size", ""),
                "tone": request.POST.get("tone", ""),
                "livestream": request.POST.get("livestream", ""),
                "venue_type": request.POST.get("venue_type", ""),
                "venue_name": request.POST.get("venue_name", ""),
                "venue_city": request.POST.get("venue_city", ""),
                "reception": request.POST.get("reception", ""),
                "songs": [s for s in request.POST.getlist("songs") if s.strip()],
                "readings": request.POST.get("readings", ""),
                "speakers": request.POST.get("speakers", ""),
                "flowers_preference": request.POST.get("flowers_preference", ""),
                "charity_name": request.POST.get("charity_name", ""),
                "dress_or_special_note": request.POST.get("dress_or_special_note", ""),
                "extra_service_notes": request.POST.get("extra_service_notes", ""),
            }

        cleaned = sanitize_funeral_wizard_payload(parsed)
        summary = summarize_funeral_wizard(cleaned)

        plan.funeral_wizard_data = cleaned
        plan.disposition_preference = cleaned["disposition"]
        if summary["disposition_text"]:
            plan.disposition_notes = summary["disposition_text"]
        if summary["service_text"]:
            plan.service_wishes = summary["service_text"]
        plan.save(
            update_fields=[
                "funeral_wizard_data",
                "disposition_preference",
                "disposition_notes",
                "service_wishes",
                "updated_at",
            ]
        )

        record_audit(
            action="plan.funeral_wizard_saved",
            summary="Structured funeral and service wishes updated via guided wizard.",
            actor=request.user,
            subject_person_id=request.user.person_id,
            target_type="LifePlan",
            target_id=plan.id,
        )
        messages.success(
            request,
            "Your funeral and service wishes have been saved privately to My Plan.",
        )
        return redirect("planning:dashboard")

    return render(
        request,
        "planning/funeral_wizard.html",
        {
            "plan": plan,
            "wizard_data": initial_data,
            "wizard_data_json": json.dumps(initial_data),
            "disposition_options": DISPOSITION_OPTIONS,
            "casket_viewing_options": CASKET_VIEWING_OPTIONS,
            "ashes_options": ASHES_OPTIONS,
            "gathering_style_options": GATHERING_STYLE_OPTIONS,
            "guest_size_options": GUEST_SIZE_OPTIONS,
            "tone_options": TONE_OPTIONS,
            "venue_options": VENUE_OPTIONS,
            "reception_options": RECEPTION_OPTIONS,
            "flowers_options": FLOWERS_OPTIONS,
            "livestream_options": LIVESTREAM_OPTIONS,
        },
    )


@login_required
def edit_plan_view(request):
    plan = get_or_create_plan(request.user)
    form = LifePlanForm(request.POST or None, request.FILES or None, instance=plan)
    if request.method == "POST" and form.is_valid():
        plan = form.save()
        record_audit(
            action="plan.updated",
            summary="Private plan preferences updated.",
            actor=request.user,
            subject_person_id=request.user.person_id,
            target_type="LifePlan",
            target_id=plan.id,
        )
        messages.success(
            request,
            "Your private plan has been saved. Remember: changing your plan never publishes anything automatically.",
        )
        return redirect("planning:dashboard")
    return render(request, "planning/edit_plan.html", {"form": form, "plan": plan})


@login_required
def add_memory_view(request):
    plan = get_or_create_plan(request.user)
    form = PlanMemoryForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        memory = form.save(commit=False)
        memory.plan = plan
        memory.save()
        if memory.photo_original:
            enqueue_photo_processing(str(memory.id))
        record_audit(
            action="plan.memory_added",
            summary=f"Memory added with audience '{memory.audience}'.",
            actor=request.user,
            subject_person_id=request.user.person_id,
            target_type="PlanMemory",
            target_id=memory.id,
        )
        messages.success(
            request,
            f"Memory saved. Audience: {memory.get_audience_display()}.",
        )
        return redirect("planning:dashboard")
    return render(request, "planning/memory_form.html", {"form": form, "plan": plan, "is_edit": False})


@login_required
def edit_memory_view(request, memory_id):
    plan = get_or_create_plan(request.user)
    memory = get_object_or_404(PlanMemory, id=memory_id, plan=plan)
    form = PlanMemoryForm(request.POST or None, request.FILES or None, instance=memory)
    if request.method == "POST" and form.is_valid():
        memory = form.save()
        if "photo_original" in request.FILES:
            enqueue_photo_processing(str(memory.id))
        record_audit(
            action="plan.memory_updated",
            summary=f"Memory updated with audience '{memory.audience}'.",
            actor=request.user,
            subject_person_id=request.user.person_id,
            target_type="PlanMemory",
            target_id=memory.id,
        )
        messages.success(request, "Memory updated.")
        return redirect("planning:dashboard")
    return render(
        request,
        "planning/memory_form.html",
        {"form": form, "plan": plan, "memory": memory, "is_edit": True},
    )


@login_required
@require_POST
def delete_memory_view(request, memory_id):
    plan = get_or_create_plan(request.user)
    memory = get_object_or_404(PlanMemory, id=memory_id, plan=plan)
    if memory.photo_original:
        memory.photo_original.delete(save=False)
    if memory.photo_display:
        memory.photo_display.delete(save=False)
    memory.delete()
    record_audit(
        action="plan.memory_deleted",
        summary="Private plan memory and its processed files were deleted.",
        actor=request.user,
        subject_person_id=request.user.person_id,
        target_type="PlanMemory",
        target_id=memory_id,
    )
    messages.success(request, "Memory and associated photo files permanently deleted.")
    return redirect("planning:dashboard")


@login_required
def plan_memory_media_view(request, memory_id):
    """Authenticated, permission-checked file handler for private plan memories.

    Only the owner OR an active accepted steward after verified death (for
    non-PRIVATE_ONLY memories) may fetch this image. Direct URLs never bypass checks.
    """
    memory = get_object_or_404(PlanMemory.objects.select_related("plan__owner"), id=memory_id)
    owner = memory.plan.owner

    allowed = False
    if request.user.id == owner.id:
        allowed = True
    elif owner.is_deceased_verified and memory.is_released_to_steward_after_death:
        allowed = StewardAssignment.objects.filter(
            owner=owner,
            steward_user=request.user,
            status=StewardAssignment.Status.ACCEPTED,
        ).exists()

    if not allowed:
        raise Http404("File not found.")

    field = memory.photo_display if memory.photo_display else memory.photo_original
    if not field or not field.name:
        raise Http404("No uploaded photograph for this memory.")

    resp = FileResponse(field.open("rb"), content_type="image/jpeg")
    resp["Cache-Control"] = "private, no-store"
    resp["X-Robots-Tag"] = "noindex, nofollow"
    return resp


@login_required
def shared_plan_view(request, owner_person_id):
    """View specific private planning instructions explicitly granted to the signed-in user."""
    from siteapp.accounts.models import User

    owner = get_object_or_404(User, person_id=owner_person_id)
    plan = get_object_or_404(LifePlan, owner=owner)

    grants = [
        g
        for g in AccessGrant.objects.filter(
            owner=owner,
            recipient_email__iexact=request.user.email,
            revoked_at__isnull=True,
        )
        if g.is_currently_accessible_by(request.user)
    ]
    if not grants:
        raise Http404("You do not have an active grant for this plan.")

    scopes = {g.scope for g in grants}
    from siteapp.events.models import FuneralContact

    contacts = (
        FuneralContact.objects.filter(owner=owner)
        if AccessGrant.Scope.CONTACT_LIST in scopes
        else []
    )

    resp = render(
        request,
        "planning/shared_plan.html",
        {
            "owner": owner,
            "plan": plan,
            "scopes": scopes,
            "grants": grants,
            "contacts": contacts,
            "funeral_summary": summarize_funeral_wizard(plan.funeral_wizard_data or {}),
        },
    )
    resp.vc_restricted = True
    return resp


@login_required
def wishes_wizard_view(request):
    """Interactive 5-step Estate & Asset Distribution Planner ('Draft my wishes' — NOT a legal will)."""
    worksheet, _ = WishesWorksheet.objects.get_or_create(
        owner=request.user,
        defaults={"jurisdiction": request.user.jurisdiction},
    )
    form = WishesWorksheetForm(request.POST or None, instance=worksheet)

    if request.method == "POST" and form.is_valid():
        ws = form.save(commit=False)

        raw_estate = request.POST.get("estate_payload", "").strip()
        if raw_estate:
            try:
                parsed = json.loads(raw_estate)
            except json.JSONDecodeError:
                parsed = {}
            cleaned_estate = sanitize_estate_plan_payload(parsed)
            summary = compute_estate_summary(cleaned_estate)
            ws.estate_plan_data = cleaned_estate
            # Keep text summary fields synchronized for counsel export & portability
            if summary["asset_categories_text"]:
                ws.asset_categories = summary["asset_categories_text"]
            if summary["intended_gifts_text"]:
                ws.intended_gifts = summary["intended_gifts_text"]
            if cleaned_estate["checked_questions"]:
                existing_q = (ws.questions_for_counsel or "").strip()
                checked_block = "\n".join(f"- {q}" for q in cleaned_estate["checked_questions"])
                if not existing_q:
                    ws.questions_for_counsel = checked_block
        ws.save()
        record_audit(
            action="planning.worksheet_saved",
            summary="Interactive estate & asset distribution worksheet saved.",
            actor=request.user,
            subject_person_id=request.user.person_id,
            target_type="WishesWorksheet",
            target_id=ws.id,
        )
        messages.success(
            request,
            "Your private estate & asset planning worksheet has been saved. Download a dated copy anytime to bring to estate counsel.",
        )
        return redirect("planning:wishes_wizard")

    estate_data = default_estate_plan_data(worksheet)
    estate_summary = compute_estate_summary(estate_data)
    return render(
        request,
        "planning/wishes_wizard.html",
        {
            "form": form,
            "worksheet": worksheet,
            "estate_data": estate_data,
            "estate_data_json": json.dumps(estate_data),
            "estate_summary": estate_summary,
            "asset_categories": ASSET_CATEGORIES,
            "recipient_types": RECIPIENT_TYPES,
            "counsel_questions": COUNSEL_QUESTION_SUGGESTIONS,
        },
    )


@login_required
def download_worksheet_view(request):
    """Download a readable, dated HTML worksheet (with asset tally & distribution) to bring to an estate attorney."""
    worksheet, _ = WishesWorksheet.objects.get_or_create(
        owner=request.user,
        defaults={"jurisdiction": request.user.jurisdiction},
    )
    estate_data = default_estate_plan_data(worksheet)
    estate_summary = compute_estate_summary(estate_data)
    html = render_to_string(
        "planning/worksheet_export.html",
        {
            "worksheet": worksheet,
            "owner": request.user,
            "estate_data": estate_data,
            "estate_summary": estate_summary,
            "generated_at": timezone.now(),
        },
    )
    resp = HttpResponse(html, content_type="text/html; charset=utf-8")
    resp["Content-Disposition"] = 'attachment; filename="virtual-cemetery-wishes-worksheet.html"'
    resp["Cache-Control"] = "private, no-store"
    return resp


@login_required
def export_plan_archive_view(request):
    """Portability: export a readable HTML summary, structured JSON, and owned memory photos in a ZIP."""
    plan = get_or_create_plan(request.user)
    memories = list(plan.memories.all())
    worksheet = WishesWorksheet.objects.filter(owner=request.user).first()
    funeral_summary = summarize_funeral_wizard(plan.funeral_wizard_data or {})
    estate_data = default_estate_plan_data(worksheet)
    estate_summary = compute_estate_summary(estate_data)

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        readable_html = render_to_string(
            "planning/plan_export.html",
            {
                "owner": request.user,
                "plan": plan,
                "memories": memories,
                "worksheet": worksheet,
                "funeral_summary": funeral_summary,
                "estate_data": estate_data,
                "estate_summary": estate_summary,
                "generated_at": timezone.now(),
            },
        )
        zf.writestr("my-plan-readable.html", readable_html)

        payload = {
            "exported_at": timezone.now().isoformat(),
            "person_id": str(request.user.person_id),
            "display_name": request.user.full_display_name,
            "jurisdiction": request.user.jurisdiction,
            "plan": {
                "memorial_preferred_name": plan.memorial_preferred_name,
                "birth_year": plan.birth_year,
                "biography_draft": plan.biography_draft,
                "disposition_preference": plan.disposition_preference,
                "disposition_notes": plan.disposition_notes,
                "service_wishes": plan.service_wishes,
                "funeral_wizard_data": plan.funeral_wizard_data,
                "emergency_contacts": plan.emergency_contacts,
                "important_document_locations": plan.important_document_locations,
                "memorial_audience_ceiling": plan.memorial_audience_ceiling,
                "allow_site_search": plan.allow_site_search,
                "updated_at": plan.updated_at.isoformat(),
            },
            "estate_worksheet": {
                "jurisdiction": worksheet.jurisdiction if worksheet else request.user.jurisdiction,
                "estate_plan_data": estate_data,
                "summary": {
                    "total_assets": estate_summary["total_assets"],
                    "total_debt": estate_summary["total_debt"],
                    "net_estate": estate_summary["net_estate"],
                    "total_allocated_pct": estate_summary["total_allocated_pct"],
                },
            },
            "memories": [
                {
                    "id": str(m.id),
                    "title": m.title,
                    "year_taken": m.year_taken,
                    "story": m.story,
                    "alt_text": m.alt_text,
                    "audience": m.audience,
                    "source_label": m.source_label,
                }
                for m in memories
            ],
        }
        zf.writestr("my-plan-data.json", json.dumps(payload, indent=2))

        for m in memories:
            field = m.photo_display or m.photo_original
            if field and field.name:
                try:
                    with field.open("rb") as f:
                        zf.writestr(f"photos/{m.id}.jpg", f.read())
                except OSError:
                    pass

    record_audit(
        action="plan.exported",
        summary="Owner downloaded readable plan and memory archive.",
        actor=request.user,
        subject_person_id=request.user.person_id,
    )
    resp = HttpResponse(buf.getvalue(), content_type="application/zip")
    resp["Content-Disposition"] = 'attachment; filename="virtual-cemetery-my-plan-archive.zip"'
    resp["Cache-Control"] = "private, no-store"
    return resp
