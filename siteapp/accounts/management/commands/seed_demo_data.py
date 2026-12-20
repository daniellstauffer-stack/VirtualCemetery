"""Seed fictional Washington, DC pilot data & 12 illustrative public memorials.

Uses ONLY fictional names and royalty-free local images from static/images/.
All 12 public example memorials are explicitly flagged `is_illustrative_demo=True`
so end users always see a clear disclaimer explaining they are illustrative examples.
Safe to run multiple times (idempotent) and upgrades prior Oregon pilot rows cleanly.
"""
from __future__ import annotations

from datetime import timedelta
from decimal import Decimal
from django.core.management.base import BaseCommand
from django.utils import timezone

from siteapp.accounts.models import AccessGrant, User
from siteapp.events.models import FuneralContact
from siteapp.integrations.models import DirectoryProvider
from siteapp.memorials.models import (
    GuestbookEntry,
    Memorial,
    MemorialRelationship,
    PublishedMemory,
)
from siteapp.planning.models import LifePlan, PlanMemory, WishesWorksheet
from siteapp.stewardship.models import StewardAssignment


class Command(BaseCommand):
    help = "Populate Washington, DC pilot family records, 12 illustrative public memorials with synthetic interactions, and DC directory providers."

    def handle(self, *args, **options):
        now = timezone.now()

        # ---------------------------------------------------------------------
        # 1. Core fictional pilot family accounts (living owner, steward, family, staff)
        # ---------------------------------------------------------------------
        arthur, _ = User.objects.get_or_create(
            email="arthur@example.org",
            defaults={
                "username": "arthur@example.org",
                "display_name": "Arthur Pendelton",
                "email_verified": True,
                "verified_phone_hint": "(202) 555-0142 (fictional)",
                "jurisdiction": "Washington, DC",
                "mfa_enabled": True,
            },
        )
        arthur.jurisdiction = "Washington, DC"
        arthur.verified_phone_hint = "(202) 555-0142 (fictional)"
        arthur.set_password("PilotFamily2026!")
        arthur.save()

        clara, _ = User.objects.get_or_create(
            email="clara@example.org",
            defaults={
                "username": "clara@example.org",
                "display_name": "Clara Pendelton",
                "email_verified": True,
                "jurisdiction": "Washington, DC",
                "mfa_enabled": True,
            },
        )
        clara.jurisdiction = "Washington, DC"
        clara.set_password("PilotFamily2026!")
        clara.save()

        elena, _ = User.objects.get_or_create(
            email="elena@example.org",
            defaults={
                "username": "elena@example.org",
                "display_name": "Elena Pendelton",
                "email_verified": True,
                "jurisdiction": "Washington, DC",
                "mfa_enabled": True,
            },
        )
        elena.jurisdiction = "Washington, DC"
        elena.set_password("PilotFamily2026!")
        elena.save()

        reviewer, _ = User.objects.get_or_create(
            email="reviewer@example.org",
            defaults={
                "username": "reviewer@example.org",
                "display_name": "Hannah Brooks",
                "email_verified": True,
                "jurisdiction": "Washington, DC",
                "is_staff": True,
                "is_verified_reviewer": True,
                "mfa_enabled": True,
            },
        )
        reviewer.jurisdiction = "Washington, DC"
        reviewer.set_password("StaffReview2026!")
        reviewer.save()

        # Synthetic community visitors who interact across the 12 illustrative memorials
        visitor_specs = [
            ("marcus.holloway@example.org", "Marcus Holloway"),
            ("sofia.delgado@example.org", "Sofia Delgado"),
            ("devon.brooks@example.org", "Devon Brooks"),
            ("priya.nair@example.org", "Priya Nair"),
            ("owen.mccarthy@example.org", "Owen McCarthy"),
            ("keiko.tanaka@example.org", "Keiko Tanaka"),
            ("darnell.washington@example.org", "Darnell Washington"),
            ("rachel.goldstein@example.org", "Rachel Goldstein"),
            ("dawit.bekele@example.org", "Dawit Bekele"),
            ("lauren.albright@example.org", "Lauren Albright"),
            ("simone.carter@example.org", "Simone Carter"),
            ("tariq.mansour@example.org", "Tariq Mansour"),
            ("nora.lindholm@example.org", "Nora Lindholm"),
            ("graham.whitaker@example.org", "Graham Whitaker"),
        ]
        visitors: dict[str, User] = {
            "arthur@example.org": arthur,
            "clara@example.org": clara,
            "elena@example.org": elena,
        }
        for v_email, v_name in visitor_specs:
            v_user, v_created = User.objects.get_or_create(
                email=v_email,
                defaults={
                    "username": v_email,
                    "display_name": v_name,
                    "email_verified": True,
                    "jurisdiction": "Washington, DC",
                },
            )
            if v_created:
                v_user.set_unusable_password()
                v_user.save(update_fields=["password"])
            visitors[v_email] = v_user

        # ---------------------------------------------------------------------
        # 2. Arthur's private Life Plan (Washington, DC pilot owner)
        # ---------------------------------------------------------------------
        arthur_funeral_wizard = {
            "disposition": "green_burial",
            "casket_viewing": "simple_pine_shroud",
            "cemetery_status": "Preferred natural burial meadow outside Washington, DC",
            "ashes_preference": "",
            "resting_location_notes": "Simple pine box in a quiet woodland meadow near the Potomac Valley. No embalming.",
            "gathering_style": "graveside_woodland",
            "guest_size": "intimate",
            "tone": "secular_nature",
            "livestream": "yes_private",
            "venue_type": "outdoor_garden",
            "venue_name": "Rock Creek Nature Grove Pavilion",
            "venue_city": "Washington, DC",
            "reception": "coffee_pastries",
            "songs": ["Schubert — Piano Trio No. 2 in E-flat", "Duke Ellington — In a Sentimental Mood"],
            "readings": "Mary Oliver — 'When Death Comes'",
            "speakers": "Clara Pendelton and longtime neighbor Nora Lindholm",
            "flowers_preference": "charity_in_lieu",
            "charity_name": "Rock Creek Conservancy & Capitol Hill Community Garden",
            "dress_or_special_note": "Wear comfortable walking shoes and bring a favorite story.",
            "extra_service_notes": "Serve strong coffee and Evelyn's apple cake afterward.",
            "completed": True,
        }
        plan, _ = LifePlan.objects.update_or_create(
            owner=arthur,
            defaults={
                "memorial_preferred_name": "Arthur H. Pendelton",
                "birth_year": 1944,
                "biography_draft": (
                    "Born in Washington, DC and raised blocks from Lincoln Park, I spent forty-one years as a cabinetmaker "
                    "and weekend boatbuilder along the Anacostia. My proudest work was never in the shop—it was teaching my daughter "
                    "Clara how to read the river currents and watching my granddaughter Elena learn to sketch at the National Arboretum."
                ),
                "portrait_static_asset": "portrait-arthur.jpg",
                "portrait_alt_text": "Warm close-up portrait of Arthur Pendelton wearing round glasses.",
                "disposition_preference": LifePlan.DispositionChoice.GREEN_BURIAL,
                "disposition_notes": "Simple pine box in a quiet woodland meadow near the Potomac Valley. No embalming.",
                "service_wishes": "Keep the gathering small and outdoors near Rock Creek if the weather holds. Play Schubert's Trio in E-flat and serve strong coffee.",
                "emergency_contacts": "Clara Pendelton (Daughter) — (202) 555-0199 (fictional)\nDr. Miriam Okafor (Primary physician) — (202) 555-0114 (fictional)",
                "important_document_locations": "Signed will and house deed are in the green fireproof box on the top closet shelf in the study. Estate attorney is Potomac Elder & Estate Law in Washington, DC.",
                "memorial_audience_ceiling": LifePlan.MemorialAudienceCeiling.INVITED_ONLY,
                "allow_site_search": False,
                "guestbook_requires_approval": True,
                "funeral_wizard_data": arthur_funeral_wizard,
            },
        )

        if not plan.memories.exists():
            PlanMemory.objects.create(
                plan=plan,
                title="Autumn mornings by the willow boat",
                year_taken="1998",
                story=(
                    "Every October, Evelyn and I drove out before sunrise to row along a quiet Potomac cove. "
                    "We brought wool blankets and a thermos of apple cider and never said a word until the mist cleared."
                ),
                alt_text="A wooden rowboat resting beside calm water under drooping willow branches.",
                static_sample_image="memory-lake.jpg",
                audience=PlanMemory.Audience.INVITED_MEMORIAL,
                owner_confirmed_rights=True,
                source_label="Added directly",
            )
            PlanMemory.objects.create(
                plan=plan,
                title="Forty years at the cedar workbench",
                year_taken="2014",
                story=(
                    "The old carriage-house window on Capitol Hill still catches afternoon light just the way it did in 1973. "
                    "Every chisel on that bench was sharpened by hand."
                ),
                alt_text="Hand tools, jars, and woodworking supplies resting on a sunlit rustic workbench beside a window.",
                static_sample_image="memory-woodshop.jpg",
                audience=PlanMemory.Audience.INVITED_MEMORIAL,
                owner_confirmed_rights=True,
                source_label="Added directly",
            )
            PlanMemory.objects.create(
                plan=plan,
                title="Private letter to Clara (Steward only after death)",
                year_taken="2025",
                story="Clara, thank you for looking after the shop tools. Please give the brass compass to Elena on her graduation.",
                alt_text="Private written note from Arthur to his daughter Clara.",
                audience=PlanMemory.Audience.STEWARD_AFTER_DEATH,
                owner_confirmed_rights=True,
                source_label="Added directly",
            )
            PlanMemory.objects.create(
                plan=plan,
                title="Personal journal reflection (Only me)",
                year_taken="2026",
                story="A private reflection I am keeping strictly for myself and never releasing.",
                alt_text="Private personal journal entry.",
                audience=PlanMemory.Audience.PRIVATE_ONLY,
                owner_confirmed_rights=True,
                source_label="Added directly",
            )

        arthur_estate_data = {
            "assets": [
                {"id": "a1", "category": "real_estate", "label": "Capitol Hill rowhouse (paid off)", "estimated_value": 420000, "estimated_debt": 0, "ownership_note": "Sole owner — discuss DC transfer-on-death deed"},
                {"id": "a2", "category": "retirement", "label": "Retirement IRA savings", "estimated_value": 165000, "estimated_debt": 0, "ownership_note": "Has beneficiary form on file"},
                {"id": "a3", "category": "bank_cash", "label": "Credit union checking & emergency savings", "estimated_value": 32000, "estimated_debt": 0, "ownership_note": "Payable on death"},
                {"id": "a4", "category": "keepsakes", "label": "Woodworking tools, cherry furniture & cedar skiff", "estimated_value": 18000, "estimated_debt": 0, "ownership_note": "In carriage-house workshop"},
            ],
            "recipients": [
                {"id": "r1", "name": "Clara Pendelton", "type": "family", "relationship": "Daughter", "share_percent": 55.0},
                {"id": "r2", "name": "Elena Pendelton", "type": "family", "relationship": "Granddaughter", "share_percent": 25.0},
                {"id": "r3", "name": "Nora Lindholm", "type": "friend", "relationship": "Longtime neighbor & friend", "share_percent": 5.0},
                {"id": "r4", "name": "Rock Creek Conservancy & Community Garden", "type": "cause", "relationship": "Local Washington, DC park conservancy", "share_percent": 15.0},
            ],
            "specific_gifts": [
                {"id": "g1", "item": "Handcrafted cherry bookshelf & brass marine compass", "recipient_name": "Elena Pendelton", "recipient_type": "family", "cash_value": 0, "note": "Keep in the family"},
                {"id": "g2", "item": "Seed funding for community greenhouse bench", "recipient_name": "Rock Creek Conservancy & Community Garden", "recipient_type": "cause", "cash_value": 10000, "note": "In Evelyn's memory"},
            ],
            "checked_questions": [
                "Review beneficiary forms on retirement accounts and life insurance so they match my overall plan.",
                "Discuss whether a revocable living trust or DC transfer-on-death deed makes sense for my rowhouse.",
            ],
        }
        WishesWorksheet.objects.update_or_create(
            owner=arthur,
            defaults={
                "jurisdiction": "Washington, DC",
                "dependants_summary": "No minor dependants. Barnaby (senior golden retriever) — Clara has agreed to care for him.",
                "asset_categories": "Capitol Hill rowhouse (paid off), modest IRA retirement savings, woodworking tools & cedar skiff.",
                "intended_gifts": "Handcrafted cherry bookshelf to Elena; brass marine compass to Elena; garden tools to local community garden.",
                "executor_preferences": "Primary: Clara Pendelton. Alternate: Thomas Pendelton (nephew).",
                "questions_for_counsel": "Confirm transfer-on-death deed rules in Washington, DC and verify witnesses needed for updated healthcare directive.",
                "estate_plan_data": arthur_estate_data,
            },
        )

        StewardAssignment.objects.get_or_create(
            owner=arthur,
            invitee_email=clara.email,
            defaults={
                "role": StewardAssignment.Role.PRIMARY,
                "invitee_name": clara.full_display_name,
                "steward_user": clara,
                "can_organize_funeral": True,
                "status": StewardAssignment.Status.ACCEPTED,
                "accepted_at": now,
            },
        )

        AccessGrant.objects.get_or_create(
            owner=arthur,
            recipient_email=clara.email,
            scope=AccessGrant.Scope.FUNERAL_INSTRUCTIONS,
            defaults={
                "recipient_user": clara,
                "release_timing": AccessGrant.ReleaseTiming.AFTER_VERIFIED_DEATH,
                "note_to_recipient": "For organizing the woodland gathering when the time comes.",
            },
        )

        for name, email, rel in [
            ("Elena Pendelton", "elena@example.org", "Granddaughter"),
            ("Thomas Pendelton", "thomas.pendelton@example.org", "Nephew"),
            ("Nora Lindholm", "nora.lindholm@example.org", "Longtime neighbor & friend"),
        ]:
            FuneralContact.objects.get_or_create(
                owner=arthur,
                email=email,
                defaults={"full_name": name, "relationship": rel, "source": "Manual entry"},
            )

        # ---------------------------------------------------------------------
        # 3. 12 Illustrative Public Memorials (Washington, DC) with Portraits,
        #    Photo Galleries, Synthetic Visitor Tributes & Connected Relationships
        # ---------------------------------------------------------------------
        illustrative_profiles = [
            {
                "slug": "evelyn-pendelton-1946",
                "full_name": "Evelyn Rose Pendelton",
                "birth_year": 1946,
                "death_year": 2023,
                "biography": (
                    "Evelyn taught botanical illustration in Washington, DC for thirty years and believed every Capitol Hill "
                    "alley deserved climbing roses along its brick walls. She volunteered weekly at the U.S. National Arboretum, "
                    "baked sourdough every Sunday morning, and left notebooks filled with pressed magnolia leaves for her grandchildren."
                ),
                "steward_tribute": (
                    "Mom, your roses still bloom every June by the garden gate. Thank you for teaching us "
                    "to slow down, notice the light on the Potomac, and leave things kinder than we found them."
                ),
                "steward_tribute_author": "Clara Pendelton",
                "portrait_static_asset": "portrait-evelyn.jpg",
                "portrait_alt_text": "Warm portrait of Evelyn Rose Pendelton smiling with glasses.",
                "is_family_created": False,
                "created_by_label": "",
                "days_ago": 1,
                "memories": [
                    {
                        "title": "Climbing roses on the Capitol Hill garden wall",
                        "year_taken": "2019",
                        "story": "Evelyn tended these pale pink climbing roses for twenty summers, sketching each bloom in watercolor before the bees arrived.",
                        "alt_text": "Pale pink climbing roses blooming atop a weathered red brick garden pier.",
                        "static_sample_image": "memory-garden-rose.jpg",
                    },
                    {
                        "title": "Early days on the garden bench",
                        "year_taken": "1968",
                        "story": "Our favorite photograph from the summer after the wedding, seated together on the cedar bench behind the conservatory.",
                        "alt_text": "Vintage black-and-white photograph of a smiling couple seated together on a wooden garden bench.",
                        "static_sample_image": "memory-family-bench.jpg",
                    },
                    {
                        "title": "Morning rowboat under the willows",
                        "year_taken": "2004",
                        "story": "Evelyn's favorite quiet spot to sketch water lilies at dawn along the cove.",
                        "alt_text": "A wooden rowboat moored beneath green willow branches on calm water.",
                        "static_sample_image": "memory-lake.jpg",
                    },
                ],
                "tributes": [
                    ("elena@example.org", "Granddaughter", GuestbookEntry.FlowerChoice.WILD_ROSE, "I still keep your box of colored pencils on my desk, Grandma. Thinking of you every time the garden roses open."),
                    ("clara@example.org", "Daughter", GuestbookEntry.FlowerChoice.WHITE_LILY, "Leaving a white lily today on your birthday. We shared your apple cake recipe with the whole block on East Capitol Street."),
                    ("tariq.mansour@example.org", "Family friend & Arboretum volunteer", GuestbookEntry.FlowerChoice.FORGET_ME_NOT, "My mother Nadia treasured every Saturday morning sketching beside you in the azalea valley. Two wonderful artists."),
                ],
            },
            {
                "slug": "samuel-mercer-1938",
                "full_name": "Samuel David Mercer",
                "birth_year": 1938,
                "death_year": 2021,
                "biography": (
                    "A retired DC public high-school orchestra teacher and luthier from Takoma who repaired violins for any student "
                    "who needed an instrument. Samuel helped found a neighborhood orchard near Fort Totten and spent decades "
                    "walking the shaded trails of Rock Creek Park with a pocket notebook of melody ideas."
                ),
                "steward_tribute": (
                    "Mr. Mercer believed every child deserved an instrument that stayed in tune and a mentor who listened without rushing."
                ),
                "steward_tribute_author": "Clara Pendelton",
                "portrait_static_asset": "portrait-samuel.jpg",
                "portrait_alt_text": "Portrait of Samuel David Mercer wearing wire-rimmed glasses and a warm knit cardigan beside bookshelves and an upright piano.",
                "is_family_created": True,
                "created_by_label": "Family-created by Clara Pendelton",
                "days_ago": 2,
                "memories": [
                    {
                        "title": "The Rock Creek arboretum path at sunrise",
                        "year_taken": "2016",
                        "story": "Samuel walked this tree-lined path almost every morning before school rehearsals, whistling Bach cello suites.",
                        "alt_text": "A sunlit paved path winding between lush green trees and foliage.",
                        "static_sample_image": "hero-garden.jpg",
                    },
                    {
                        "title": "Violin repair bench in the back sunroom",
                        "year_taken": "2012",
                        "story": "Hand planes, rosin jars, and spare bridges lined his sunlit workbench—always ready before winter concerts.",
                        "alt_text": "Hand tools and wooden craft supplies resting on a sunlit workbench beside a window.",
                        "static_sample_image": "memory-woodshop.jpg",
                    },
                ],
                "tributes": [
                    ("darnell.washington@example.org", "Former orchestra student (Class of 1994)", GuestbookEntry.FlowerChoice.OLIVE_BRANCH, "You fixed the bridge on my rented viola ten minutes before our spring recital and told me to breathe. I still play because of you."),
                    ("nora.lindholm@example.org", "Takoma neighbor", GuestbookEntry.FlowerChoice.MARIGOLD, "Listening to you tune violins with the porch window open was the sweetest soundtrack on our street."),
                    ("clara@example.org", "Family friend", GuestbookEntry.FlowerChoice.WHITE_LILY, "Thank you for thirty years of friendship with my parents and for always sharing pears from the community orchard."),
                ],
            },
            {
                "slug": "josephine-holloway-1934",
                "full_name": "Dr. Josephine Mae Holloway",
                "birth_year": 1934,
                "death_year": 2024,
                "biography": (
                    "For forty-six years, Dr. Josephine Holloway served as a pediatric nurse practitioner and community health advocate "
                    "in Brookland and Ward 5. She cared for three generations of Washington families, mentored dozens of Howard University "
                    "nursing students, and hosted legendary Sunday afternoon jazz listening sessions on her brick front porch."
                ),
                "steward_tribute": (
                    "Grandmother could calm a worried parent in ten seconds flat and never let anyone leave her porch without a warm mug and a good story."
                ),
                "steward_tribute_author": "Marcus Holloway",
                "portrait_static_asset": "portrait-josephine.jpg",
                "portrait_alt_text": "Warm portrait of Dr. Josephine Mae Holloway smiling in a soft sage sweater on her brick Washington, DC front porch.",
                "is_family_created": False,
                "created_by_label": "",
                "days_ago": 3,
                "memories": [
                    {
                        "title": "Sunday vinyl & brass afternoons in Brookland",
                        "year_taken": "2018",
                        "story": "After church, Josephine stacked Shirley Horn and Miles Davis records beside the front window while cousins dropped by.",
                        "alt_text": "Vintage brass saxophone and stacked jazz vinyl records on a sunlit wooden table.",
                        "static_sample_image": "memory-dc-jazz-vinyl.jpg",
                    },
                    {
                        "title": "Spring walk beneath the Tidal Basin blossoms",
                        "year_taken": "2015",
                        "story": "She insisted on beating the crowds at 6:30 a.m. every April to see the pink blossoms mirrored on the water.",
                        "alt_text": "Pale pink cherry blossoms leaning over calm early-morning water at the Tidal Basin.",
                        "static_sample_image": "memory-dc-cherry-blossoms.jpg",
                    },
                ],
                "tributes": [
                    ("marcus.holloway@example.org", "Grandson", GuestbookEntry.FlowerChoice.WHITE_LILY, "Every time I hear a trumpet echo down the block, I think of your porch swing and your laugh, Grandma."),
                    ("priya.nair@example.org", "Former nursing mentee", GuestbookEntry.FlowerChoice.WILD_ROSE, "Dr. Holloway taught me that medicine starts with sitting down and listening. I carry her grace into every clinic shift."),
                    ("simone.carter@example.org", "Brookland neighbor", GuestbookEntry.FlowerChoice.MARIGOLD, "She looked after both of my children from infancy to high school. Brookland feels quieter without her waving from the steps."),
                ],
            },
            {
                "slug": "hector-delgado-1951",
                "full_name": "Hector Manuel Delgado",
                "birth_year": 1951,
                "death_year": 2025,
                "biography": (
                    "Founder of La Palma Neighborhood Bakery in Columbia Heights and volunteer youth soccer coach at Banneker Field "
                    "for three decades. Hector woke at 4 a.m. six days a week to bake warm conchas and sourdough loaves, always setting "
                    "aside extra bags for teachers, bus drivers, and anyone having a hard week."
                ),
                "steward_tribute": (
                    "Papá measured a good day by how many people laughed across the bakery counter before nine in the morning."
                ),
                "steward_tribute_author": "Sofia Delgado",
                "portrait_static_asset": "portrait-hector.jpg",
                "portrait_alt_text": "Candid portrait of Hector Manuel Delgado laughing warmly in a linen shirt at a sunlit brick cafe table.",
                "is_family_created": False,
                "created_by_label": "",
                "days_ago": 4,
                "memories": [
                    {
                        "title": "Early morning quiet in the neighborhood garden",
                        "year_taken": "2021",
                        "story": "After the morning bake finished at noon, Hector loved taking his cafecito out to sit beneath the shade trees.",
                        "alt_text": "A sunlit paved path winding between lush green trees and foliage.",
                        "static_sample_image": "hero-garden.jpg",
                    },
                ],
                "tributes": [
                    ("sofia.delgado@example.org", "Daughter", GuestbookEntry.FlowerChoice.MARIGOLD, "We kept your starter alive, Papá. The bakery still smells like cinnamon and toasted sesame at five in the morning."),
                    ("dawit.bekele@example.org", "Adams Morgan friend", GuestbookEntry.FlowerChoice.OLIVE_BRANCH, "Hector and my mother Amina traded coffee beans for warm bread every Tuesday for fifteen years. Two giants of kindness."),
                    ("devon.brooks@example.org", "Former youth soccer player", GuestbookEntry.FlowerChoice.FORGET_ME_NOT, "Coach Delgado never cared about the scoreboard—only that everyone got a turn at forward and orange slices afterward."),
                ],
            },
            {
                "slug": "margaret-osullivan-1942",
                "full_name": "Margaret “Peggy” O’Sullivan",
                "birth_year": 1942,
                "death_year": 2024,
                "biography": (
                    "For thirty-eight years, Peggy served as a senior reference archivist at the Library of Congress, helping historians, "
                    "journalists, and curious ninth-graders locate forgotten maps and letters. Outside the reading room, she was an avid "
                    "birdwatcher on Theodore Roosevelt Island and a formidable Thursday-night Scrabble player in Glover Park."
                ),
                "steward_tribute": (
                    "Aunt Peggy believed no question was too small for a proper primary source—and no autumn walk was complete without binoculars."
                ),
                "steward_tribute_author": "Owen McCarthy",
                "portrait_static_asset": "portrait-margaret.jpg",
                "portrait_alt_text": "Portrait of Margaret Peggy O'Sullivan smiling gently in a tweed jacket and navy scarf along a leafy autumn park trail.",
                "is_family_created": False,
                "created_by_label": "",
                "days_ago": 5,
                "memories": [
                    {
                        "title": "Spring migration along the Tidal Basin",
                        "year_taken": "2020",
                        "story": "Peggy kept a small linen field journal noting the exact date the first warblers returned to the Potomac every spring.",
                        "alt_text": "Pale pink cherry blossom trees leaning over calm water at the Tidal Basin at sunrise.",
                        "static_sample_image": "memory-dc-cherry-blossoms.jpg",
                    },
                    {
                        "title": "Quiet cove on the C&O Canal towpath",
                        "year_taken": "2008",
                        "story": "Where she spotted a great blue heron standing motionless in the morning mist.",
                        "alt_text": "Wooden rowboat beside calm water under willow branches.",
                        "static_sample_image": "memory-lake.jpg",
                    },
                ],
                "tributes": [
                    ("owen.mccarthy@example.org", "Nephew", GuestbookEntry.FlowerChoice.FORGET_ME_NOT, "Still missing your sharp wit at the Scrabble board, Aunt Peggy. Nobody else could drop a 60-point word so politely."),
                    ("rachel.goldstein@example.org", "Daughter of Library colleague", GuestbookEntry.FlowerChoice.WHITE_LILY, "My dad Walter spoke of you with such admiration—two librarians who knew where every footnote in Washington lived."),
                    ("graham.whitaker@example.org", "Glover Park birding group", GuestbookEntry.FlowerChoice.OLIVE_BRANCH, "We dedicated our spring bird count on Roosevelt Island to Peggy this year. We heard a wood thrush right by her favorite footbridge."),
                ],
            },
            {
                "slug": "raymond-boone-1948",
                "full_name": "Raymond “Ray” Wallace Boone",
                "birth_year": 1948,
                "death_year": 2023,
                "biography": (
                    "A Shaw and LeDroit Park institution, Ray delivered mail across Northwest DC for thirty-two years by day and "
                    "played warm, unhurried tenor saxophone along U Street on Friday nights. He loaned mouthpieces and method books "
                    "to generations of young DC brass players and knew every neighbor's dog by name."
                ),
                "steward_tribute": (
                    "Uncle Ray played every ballad like he was telling you a secret you needed to hear."
                ),
                "steward_tribute_author": "Devon Brooks",
                "portrait_static_asset": "portrait-raymond.jpg",
                "portrait_alt_text": "Portrait of Raymond Wallace Boone wearing a flat cap and herringbone tweed blazer on the stoop of a brick Washington, DC rowhouse.",
                "is_family_created": False,
                "created_by_label": "",
                "days_ago": 6,
                "memories": [
                    {
                        "title": "The 1966 brass tenor & handwritten charts",
                        "year_taken": "2019",
                        "story": "Ray's beloved horn and his penciled lead sheets for Sunday porch jam sessions in LeDroit Park.",
                        "alt_text": "Vintage brass tenor saxophone resting beside vinyl jazz records and handwritten sheet music on an oak table.",
                        "static_sample_image": "memory-dc-jazz-vinyl.jpg",
                    },
                ],
                "tributes": [
                    ("devon.brooks@example.org", "Nephew", GuestbookEntry.FlowerChoice.OLIVE_BRANCH, "Thank you for teaching me how to hold a long tone and how to greet every elder on the block, Uncle Ray."),
                    ("marcus.holloway@example.org", "Cousin", GuestbookEntry.FlowerChoice.MARIGOLD, "You and Grandma Josephine trading Ellington stories on Sunday afternoons are some of my happiest memories."),
                    ("simone.carter@example.org", "Petworth choir family", GuestbookEntry.FlowerChoice.WHITE_LILY, "When you brought your horn to Easter sunrise service, the whole sanctuary lifted off the ground."),
                ],
            },
            {
                "slug": "meiling-chen-kowalski-1955",
                "full_name": "Dr. Mei-Ling Chen-Kowalski",
                "birth_year": 1955,
                "death_year": 2025,
                "biography": (
                    "Conservation scientist at the Smithsonian and master stoneware potter in Cleveland Park. Mei-Ling spent her "
                    "weekdays studying historic Asian celadon glazes and her weekends teaching free wheel-throwing sessions to "
                    "neighborhood teens in her sunlit backyard studio."
                ),
                "steward_tribute": (
                    "Mom reminded us that clay remembers every hurried movement—slow hands make vessels that last a century."
                ),
                "steward_tribute_author": "Keiko Tanaka",
                "portrait_static_asset": "portrait-meiling.jpg",
                "portrait_alt_text": "Portrait of Dr. Mei-Ling Chen-Kowalski smiling serenely in a linen apron inside her sunlit pottery studio.",
                "is_family_created": False,
                "created_by_label": "",
                "days_ago": 7,
                "memories": [
                    {
                        "title": "Autumn kiln opening by the studio window",
                        "year_taken": "2023",
                        "story": "Celadon bud vases and speckled tea bowls cooling on the cedar shelf after her annual October firing.",
                        "alt_text": "Hand-thrown celadon and stoneware ceramic vases and tea bowls lined on a sunlit wooden shelf by a garden window.",
                        "static_sample_image": "memory-dc-ceramics.jpg",
                    },
                    {
                        "title": "Climbing roses beside the kiln shed",
                        "year_taken": "2022",
                        "story": "She cut a single rose stem every Monday morning to test the balance of her newest bud vase.",
                        "alt_text": "Pale pink climbing roses blooming on a weathered brick garden wall.",
                        "static_sample_image": "memory-garden-rose.jpg",
                    },
                ],
                "tributes": [
                    ("keiko.tanaka@example.org", "Studio apprentice & close friend", GuestbookEntry.FlowerChoice.WHITE_LILY, "I still drink my morning sencha from the speckled cup you threw for my birthday. Every ridge feels like your steadiness."),
                    ("priya.nair@example.org", "Cleveland Park neighbor", GuestbookEntry.FlowerChoice.WILD_ROSE, "Thank you for opening your kiln shed to my daughter every Saturday. You gave her patience and joy she will carry forever."),
                ],
            },
            {
                "slug": "walter-goldstein-1931",
                "full_name": "Walter Ephraim Goldstein",
                "birth_year": 1931,
                "death_year": 2022,
                "biography": (
                    "Retired constitutional law librarian, proud grandfather of five, and beloved Dupont Circle chess regular for "
                    "half a century. Every mild Saturday afternoon, Walter set up his weighted wooden Staunton pieces near the "
                    "fountain and patiently taught beginners how to see three moves ahead."
                ),
                "steward_tribute": (
                    "Dad never beat a ten-year-old without first letting them take back a blunder and talk through the board together."
                ),
                "steward_tribute_author": "Rachel Goldstein",
                "portrait_static_asset": "portrait-walter.jpg",
                "portrait_alt_text": "Portrait of Walter Ephraim Goldstein wearing tortoiseshell glasses and a corduroy blazer seated on a bench in a leafy Washington, DC park circle.",
                "is_family_created": False,
                "created_by_label": "",
                "days_ago": 8,
                "memories": [
                    {
                        "title": "Bench by the conservatory lawn",
                        "year_taken": "1964",
                        "story": "Walter and Miriam during their first summer in Washington after moving to Dupont Circle.",
                        "alt_text": "Vintage black-and-white photograph of a smiling couple seated together on a wooden garden bench.",
                        "static_sample_image": "memory-family-bench.jpg",
                    },
                ],
                "tributes": [
                    ("rachel.goldstein@example.org", "Daughter", GuestbookEntry.FlowerChoice.OLIVE_BRANCH, "We walked past your bench in Dupont Circle this morning, Dad. Someone had left two white pawns on the corner of the table."),
                    ("owen.mccarthy@example.org", "Family friend", GuestbookEntry.FlowerChoice.FORGET_ME_NOT, "My aunt Peggy always said Walter was the sharpest mind and kindest gentleman in the reading room."),
                    ("graham.whitaker@example.org", "Saturday chess partner", GuestbookEntry.FlowerChoice.WHITE_LILY, "Thirty years of Ruy Lopez openings and warm rye bread sandwiches. Rest easy, my friend."),
                ],
            },
            {
                "slug": "amina-bekele-1962",
                "full_name": "Amina Tesfaye Bekele",
                "birth_year": 1962,
                "death_year": 2025,
                "biography": (
                    "Owner of a beloved Adams Morgan coffee roastery, volunteer court and clinic interpreter, and warm host of "
                    "traditional Ethiopian bunna ceremonies. Amina welcomed students, diplomats, and newly arrived families alike, "
                    "insisting that no conversation in Washington should begin without freshly roasted coffee and sweet cardamom."
                ),
                "steward_tribute": (
                    "Our mother built a living room for an entire neighborhood. Her table always had room for one more chair."
                ),
                "steward_tribute_author": "Dawit Bekele",
                "portrait_static_asset": "portrait-amina.jpg",
                "portrait_alt_text": "Joyful portrait of Amina Tesfaye Bekele wearing a woven cotton scarf seated beside a stoneware coffee mug in her sunlit Adams Morgan cafe.",
                "is_family_created": False,
                "created_by_label": "",
                "days_ago": 9,
                "memories": [
                    {
                        "title": "Handmade coffee cups from Cleveland Park",
                        "year_taken": "2024",
                        "story": "Amina commissioned small stoneware cups from local DC potters so every guest held something crafted by hand.",
                        "alt_text": "Hand-thrown stoneware cups and ceramic vessels on a sunlit wooden shelf.",
                        "static_sample_image": "memory-dc-ceramics.jpg",
                    },
                ],
                "tributes": [
                    ("dawit.bekele@example.org", "Son", GuestbookEntry.FlowerChoice.MARIGOLD, "Every time we roast Yirgacheffe beans on 18th Street, the whole block smiles and says your name, Mom."),
                    ("sofia.delgado@example.org", "Columbia Heights neighbor", GuestbookEntry.FlowerChoice.WILD_ROSE, "Thank you for being such a steadfast friend to my father Hector and welcoming our whole family like kin."),
                    ("tariq.mansour@example.org", "Adams Morgan regular", GuestbookEntry.FlowerChoice.WHITE_LILY, "When I first moved to DC knowing nobody, you remembered my name on my second visit. I will never forget that kindness."),
                ],
            },
            {
                "slug": "thomas-albright-1940",
                "full_name": "Thomas “Tom” Franklin Albright",
                "birth_year": 1940,
                "death_year": 2024,
                "biography": (
                    "Retired civil engineer, longtime volunteer rowing coach at the Anacostia Community Boathouse, and amateur "
                    "telescope maker. Tom spent mornings launching wooden sculls at sunrise and clear autumn evenings setting up "
                    "his hand-ground reflector telescope on the National Mall so passersby could see Saturn's rings."
                ),
                "steward_tribute": (
                    "Dad loved early water, steady oars, and the moment a stranger gasped the first time they saw Jupiter's moons."
                ),
                "steward_tribute_author": "Lauren Albright",
                "portrait_static_asset": "portrait-thomas.jpg",
                "portrait_alt_text": "Golden-hour portrait of Thomas Franklin Albright standing on a wooden river dock in a navy canvas jacket.",
                "is_family_created": False,
                "created_by_label": "",
                "days_ago": 10,
                "memories": [
                    {
                        "title": "Still water before the 6 a.m. row",
                        "year_taken": "2017",
                        "story": "Tom's favorite wooden skiff tied up beneath the riverside willows just as dawn broke over the Anacostia.",
                        "alt_text": "Wooden rowboat moored beside calm water under willow branches.",
                        "static_sample_image": "memory-lake.jpg",
                    },
                    {
                        "title": "Workshop bench for hand-grinding telescope mirrors",
                        "year_taken": "2013",
                        "story": "Hours of patient sanding and polishing in his basement shop near Navy Yard.",
                        "alt_text": "Hand tools and jars arranged on a sunlit rustic workbench.",
                        "static_sample_image": "memory-woodshop.jpg",
                    },
                ],
                "tributes": [
                    ("lauren.albright@example.org", "Daughter", GuestbookEntry.FlowerChoice.FORGET_ME_NOT, "We took your scull out at sunrise this Saturday, Dad. The river was glass from bank to bank."),
                    ("darnell.washington@example.org", "Boathouse rowing crew", GuestbookEntry.FlowerChoice.OLIVE_BRANCH, "Coach Tom taught half of Ward 6 how to feather an oar without splashing. Best calm voice on the river."),
                ],
            },
            {
                "slug": "beatrice-carter-1936",
                "full_name": "Beatrice “Bea” Louise Carter",
                "birth_year": 1936,
                "death_year": 2023,
                "biography": (
                    "Choir director in Petworth for forty-five years, master hand-quilter, and keeper of the family sweet-potato "
                    "pie recipe. Miss Bea stitched a patchwork baby quilt for every child born in her congregation and led "
                    "Thursday night choir rehearsals with equal parts precision and belly laughter."
                ),
                "steward_tribute": (
                    "Every quilt Grandma stitched has a tiny golden thread tucked in the corner—her reminder that grace holds the seams together."
                ),
                "steward_tribute_author": "Simone Carter",
                "portrait_static_asset": "portrait-beatrice.jpg",
                "portrait_alt_text": "Warm portrait of Beatrice Louise Carter smiling in a cream cardigan in her sunlit parlor with a handmade patchwork quilt behind her.",
                "is_family_created": False,
                "created_by_label": "",
                "days_ago": 11,
                "memories": [
                    {
                        "title": "Roses along the church courtyard walk",
                        "year_taken": "2018",
                        "story": "Beatrice paused by these roses after every choir rehearsal in June to share cuttings with the sopranos.",
                        "alt_text": "Pale pink climbing roses blooming on a red brick garden wall.",
                        "static_sample_image": "memory-garden-rose.jpg",
                    },
                ],
                "tributes": [
                    ("simone.carter@example.org", "Granddaughter", GuestbookEntry.FlowerChoice.WILD_ROSE, "My baby girl still sleeps under the star quilt you made for her, Grandma. We sing your favorite hymn every Sunday."),
                    ("devon.brooks@example.org", "Choir accompanist & friend", GuestbookEntry.FlowerChoice.MARIGOLD, "Miss Bea could hear a flat alto from across the sanctuary and still make you feel like royalty."),
                    ("marcus.holloway@example.org", "Neighbor", GuestbookEntry.FlowerChoice.WHITE_LILY, "Nobody in Petworth baked a sweeter pie or led a warmer Christmas Eve choir. Thank you for decades of light."),
                ],
            },
            {
                "slug": "nadia-mansour-1958",
                "full_name": "Nadia Farah Mansour",
                "birth_year": 1958,
                "death_year": 2025,
                "biography": (
                    "Urban botanist, Foggy Bottom neighbor, and watercolor chronicler of Washington's cherry blossoms and native "
                    "wildflowers. Nadia organized monthly Potomac shoreline cleanups, taught elementary students how to press "
                    "autumn leaves, and filled thirty sketchbooks with quiet paintings of DC's parks through every season."
                ),
                "steward_tribute": (
                    "Mom taught us that knowing the names of the trees on your street turns a city into a home."
                ),
                "steward_tribute_author": "Tariq Mansour",
                "portrait_static_asset": "portrait-nadia.jpg",
                "portrait_alt_text": "Portrait of Nadia Farah Mansour smiling warmly with her watercolor sketchbook beneath blooming pink cherry blossom trees.",
                "is_family_created": False,
                "created_by_label": "",
                "days_ago": 12,
                "memories": [
                    {
                        "title": "First light at the Tidal Basin",
                        "year_taken": "2024",
                        "story": "Nadia's favorite morning of the year—painting peak bloom before the wind scattered petals across the water.",
                        "alt_text": "Pale pink cherry blossom trees leaning over calm Tidal Basin water at sunrise.",
                        "static_sample_image": "memory-dc-cherry-blossoms.jpg",
                    },
                    {
                        "title": "Shaded path through the Arboretum",
                        "year_taken": "2022",
                        "story": "Where Nadia led seasonal tree-identification walks for neighborhood families.",
                        "alt_text": "Sunlit paved path winding through lush green trees.",
                        "static_sample_image": "hero-garden.jpg",
                    },
                ],
                "tributes": [
                    ("tariq.mansour@example.org", "Son", GuestbookEntry.FlowerChoice.WHITE_LILY, "We planted a native redbud tree in your honor by the trailhead this spring, Mom. Its blossoms opened right on schedule."),
                    ("elena@example.org", "Botanical sketching friend", GuestbookEntry.FlowerChoice.WILD_ROSE, "You and my grandmother Evelyn taught me how to mix sap green and notice the undersides of leaves. Thank you both."),
                    ("lauren.albright@example.org", "Potomac watershed volunteer", GuestbookEntry.FlowerChoice.OLIVE_BRANCH, "Saturday river cleanups will never feel the same without your thermos of mint tea and your endless cheer."),
                ],
            },
        ]

        memorial_by_slug: dict[str, Memorial] = {}
        for idx, spec in enumerate(illustrative_profiles):
            mem, _ = Memorial.objects.update_or_create(
                slug=spec["slug"],
                defaults={
                    "full_name": spec["full_name"],
                    "birth_year": spec["birth_year"],
                    "death_year": spec["death_year"],
                    "biography": spec["biography"],
                    "steward_tribute": spec["steward_tribute"],
                    "steward_tribute_author": spec["steward_tribute_author"],
                    "portrait_static_asset": spec["portrait_static_asset"],
                    "portrait_alt_text": spec["portrait_alt_text"],
                    "status": Memorial.Status.PUBLISHED,
                    "audience": Memorial.Audience.PUBLIC,
                    "allow_site_search": True,
                    "guestbook_open": True,
                    "guestbook_requires_approval": True,
                    "is_family_created": spec["is_family_created"],
                    "created_by_label": spec["created_by_label"],
                    "is_illustrative_demo": True,
                    "published_by": clara,
                    "published_at": now - timedelta(days=spec["days_ago"], hours=idx),
                },
            )
            memorial_by_slug[spec["slug"]] = mem

            # Idempotent published gallery memories (keyed by memorial + display_order)
            for m_order, m_spec in enumerate(spec["memories"], start=1):
                PublishedMemory.objects.update_or_create(
                    memorial=mem,
                    display_order=m_order,
                    defaults={
                        "title": m_spec["title"],
                        "year_taken": m_spec["year_taken"],
                        "story": m_spec["story"],
                        "alt_text": m_spec["alt_text"],
                        "static_sample_image": m_spec["static_sample_image"],
                    },
                )

            # Idempotent synthetic visitor guestbook tributes
            for author_email, rel_note, flower, msg in spec["tributes"]:
                author_user = visitors[author_email]
                GuestbookEntry.objects.get_or_create(
                    memorial=mem,
                    author=author_user,
                    defaults={
                        "author_display_name": author_user.full_display_name,
                        "relationship_note": rel_note,
                        "flower": flower,
                        "message": msg,
                        "status": GuestbookEntry.ModerationStatus.APPROVED,
                    },
                )

        # Consensual accepted bilateral relationships connecting illustrative DC memorials
        relationship_pairs = [
            (
                "evelyn-pendelton-1946",
                "samuel-mercer-1938",
                "Lifelong neighbor & orchard partner of",
                "Lifelong neighbor & orchard partner of",
            ),
            (
                "evelyn-pendelton-1946",
                "nadia-mansour-1958",
                "Arboretum botanical sketching companion of",
                "Arboretum botanical sketching companion of",
            ),
            (
                "josephine-holloway-1934",
                "raymond-boone-1948",
                "Cousin & Sunday jazz partner of",
                "Cousin & Sunday jazz partner of",
            ),
            (
                "margaret-osullivan-1942",
                "walter-goldstein-1931",
                "Library of Congress colleague & friend of",
                "Library of Congress colleague & friend of",
            ),
            (
                "hector-delgado-1951",
                "amina-bekele-1962",
                "Neighborhood business partner & friend of",
                "Neighborhood business partner & friend of",
            ),
            (
                "raymond-boone-1948",
                "beatrice-carter-1936",
                "Choir & neighborhood music friend of",
                "Choir & neighborhood music friend of",
            ),
        ]
        for from_slug, to_slug, lbl_ft, lbl_tf in relationship_pairs:
            MemorialRelationship.objects.update_or_create(
                from_memorial=memorial_by_slug[from_slug],
                to_memorial=memorial_by_slug[to_slug],
                defaults={
                    "label_from_to": lbl_ft,
                    "label_to_from": lbl_tf,
                    "proposed_by": clara,
                    "from_approved": True,
                    "to_approved": True,
                    "status": MemorialRelationship.Status.ACCEPTED,
                },
            )

        # ---------------------------------------------------------------------
        # 4. Curated Local Professional Directory entries for Washington, DC
        # ---------------------------------------------------------------------
        # Clean up legacy Oregon sample entries if re-seeding an existing DB
        DirectoryProvider.objects.filter(state="OR", name__icontains="(Sample)").delete()

        providers = [
            {
                "category": DirectoryProvider.Category.FUNERAL_HOME,
                "name": "Capitol Hill & Rock Creek Green Burial Care (Sample)",
                "city": "Washington",
                "state": "DC",
                "postal_code": "20003",
                "verified_specialty": "Natural / green burial, cremation, family-led home vigils",
                "phone": "(202) 555-0180",
                "website": "https://example.org/capitol-green-burial",
                "rating": Decimal("4.9"),
                "review_count": 84,
                "review_source": "Curated Washington, DC pilot listing (placeholder for Google Places)",
                "licensing_lookup_url": "https://dchealth.dc.gov/service/funeral-directors-licensing",
                "is_paid_placement": False,
            },
            {
                "category": DirectoryProvider.Category.FUNERAL_HOME,
                "name": "Brookland Memorial Chapel & Heritage Services (Sample)",
                "city": "Washington",
                "state": "DC",
                "postal_code": "20017",
                "verified_specialty": "Traditional services, livestream coordination, veterans honors",
                "phone": "(202) 555-0162",
                "website": "https://example.org/brookland-chapel",
                "rating": Decimal("4.8"),
                "review_count": 67,
                "review_source": "Curated Washington, DC pilot listing (placeholder for Google Places)",
                "licensing_lookup_url": "https://dchealth.dc.gov/service/funeral-directors-licensing",
                "is_paid_placement": False,
            },
            {
                "category": DirectoryProvider.Category.ESTATE_LAWYER,
                "name": "Potomac Elder & Estate Planning Law (Sample)",
                "city": "Washington",
                "state": "DC",
                "postal_code": "20036",
                "verified_specialty": "Wills, revocable living trusts, DC transfer-on-death deeds & healthcare directives",
                "phone": "(202) 555-0128",
                "website": "https://example.org/potomac-estate-law",
                "rating": Decimal("4.9"),
                "review_count": 58,
                "review_source": "D.C. Bar verified member (placeholder)",
                "licensing_lookup_url": "https://www.dcbar.org/for-the-public/hiring-a-lawyer/find-a-member",
                "is_paid_placement": False,
            },
            {
                "category": DirectoryProvider.Category.ESTATE_LAWYER,
                "name": "Dupont Circle Family Trusts & Probate Counsel (Sample)",
                "city": "Washington",
                "state": "DC",
                "postal_code": "20009",
                "verified_specialty": "Small-estate administration, guardianship nominations, DC probate",
                "phone": "(202) 555-0194",
                "website": "https://example.org/dupont-trusts",
                "rating": Decimal("4.7"),
                "review_count": 36,
                "review_source": "D.C. Bar verified member (placeholder)",
                "licensing_lookup_url": "https://www.dcbar.org/for-the-public/hiring-a-lawyer/find-a-member",
                "is_paid_placement": False,
            },
        ]
        for p in providers:
            DirectoryProvider.objects.update_or_create(name=p["name"], defaults=p)

        self.stdout.write(
            self.style.SUCCESS(
                "Seeded Washington, DC pilot family, 12 illustrative public memorials with synthetic interactions, and DC directory providers."
            )
        )
