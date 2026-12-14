"""
Kitagawa Household RPG — Finalized Streamlit Edition
========================================================================
Run in VS Code terminal:
    pip install -r requirements.txt
    streamlit run app.py

Features:
- Default base AI model: Claude Sonnet 5.5 (Anthropic SDK, plus OpenRouter/OpenAI,
  and Google Gemini live API modes)
- Player Character Backstory: Lara (19), world-class culinary graduate & secret cousin
- Intensive AI fixation on physical attributes, silhouette, posture, and clothing fit
- Baseline & dynamically scaling Bust / Waist (Belly) / Hips measurements per character
- Character-specific fat-storage distribution profiles (where each sister gains/loses most)
- Proportional, slow-start weight gain & weight loss engine driven by:
    1. Metabolism (BMR x metabolism factor)
    2. Diet / portion size
    3. Eating frequency (skipping meals -> constant grazing)
    4. Food quality (healthy whole foods -> rich comfort food -> junk food & sweets)
    5. Physical activity (sedentary -> overtraining)
- Dynamic character milestones & branching flags (e.g. Fumiko's first weight gain,
  Nami's secret cooking arc & optional basketball-quitting branch)
- Hazy time-skip generator (impressionistic montage transitions + day-by-day drift)
- Strictly non-romance, platonic cohabitation / slice-of-life framing
- Built-in Voice-to-Text microphone input (SpeechRecognition, OpenAI Whisper, or Gemini Audio)
- GitHub & Streamlit Community Cloud ready (auto-reads st.secrets & environment variables)
- Live in-app Character & World Editor, Yearly College Calendar, and JSON Save/Load
"""

from __future__ import annotations

import copy
import hashlib
import io
import json
import os
import random
import re
from dataclasses import dataclass, field, asdict
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Dict, List, Tuple

import streamlit as st


# ============================================================================
# 1. CORE WORLD, PLAYER, LOCATION & CHARACTER CONFIGURATION
# ============================================================================

WORLD_DRAFT = {
    "title": "Kitagawa Household — Slice-of-Life RPG",
    "setting_name": "Kitagawa Mansion",
    "school_name": "Saika College (Private College)",
    "tone_rules": (
        "Strictly NON-ROMANCE. Grounded, atmospheric, slice-of-life cohabitation drama. "
        "No crushes, no romantic tension, no flirtation, no love-triangle jealousy. "
        "Focus on daily routines, territorial friction, household upkeep, world-class cooking, "
        "craft obsession, and three estranged sisters gradually relearning how to share a roof."
    ),
    "initial_time_label": "Day 1 · Fri, Mar 5, 2027 · 4:10 PM · Kitagawa Mansion",
    "opening_blurb": (
        "[Day 1 | Friday, Mar 5, 2027 ❀ 4:10pm ❀ Kitagawa Mansion]\n\n"
        "The iron gates are already open when you arrive — like someone was expecting you "
        "but couldn't be bothered to come out and say hello. You stand at the front door of "
        "the Kitagawa mansion, luggage at your feet, and knock. Nothing. You knock again, "
        "harder this time. Still nothing.\n\n"
        "You fish the key out of your pocket — the one their father mailed to you along with "
        "a short, businesslike letter explaining the arrangement. It slides into the lock and "
        "turns with a clean click.\n\n"
        "The entryway is enormous — polished hardwood floors stretching out beneath a high "
        "ceiling, a staircase curving up to the second floor. Your footsteps echo as you step "
        "inside. The place is beautiful. It's also a mess. Shoes are scattered by the door "
        "with no rhyme or reason. A hoodie is draped over the banister. There's a faint smell "
        "of stale convenience store food drifting from somewhere deeper in the house.\n\n"
        "You leave your luggage by the door and wander into the living room. Floor-to-ceiling "
        "windows pour warm afternoon light across a pair of expensive sofas — one of which has "
        "a tangled blanket and an empty energy drink can on the cushion. The kitchen beyond it "
        "is worse — dishes stacked in the sink, plastic bags on the marble countertop, a fridge "
        "humming quietly with god knows what inside.\n\n"
        "You're standing in the middle of the living room, taking it all in, when a door down "
        "the hallway swings open. Steam pours out. A girl steps into the hallway — short, "
        "athletic, with damp electric-orange hair clinging to her shoulders, clutching a towel "
        "around herself. She's mid-yawn, scratching the back of her head, when her golden eyes "
        "land on you.\n\n"
        "Time stops.\n\n"
        "\"WHAT THE — WHO ARE YOU?! INTRUDER! THERE'S AN INTRUDER IN THE HOUSE!\""
    ),
}

PLAYER_DRAFT = {
    "name": "Lara",
    "age": 19,
    "appearance_and_metabolism": (
        "Beautiful brunette with a slim, graceful figure and a permanently high metabolism that "
        "never goes away. No matter how much she taste-tests, snacks, or eats her own rich food, "
        "she stays effortlessly slim."
    ),
    "cooking_style": (
        "Loves to cook and is practically always cooking — prepping meals, simmering sauces, "
        "baking, or experimenting in the kitchen. Her signature habit is always folding "
        "high-calorie foods and ingredients (rich butter, heavy cream, oils, calorie-dense "
        "reductions, indulgent fillings) into everything she makes in a way that is completely "
        "unnoticeable even while eating, because her world-class technique makes every dish "
        "taste effortlessly balanced, light, and extraordinarily delicious."
    ),
    "personality": (
        "Bubbly, warm, non-confrontational, and very innocent. She takes hostility in stride "
        "without escalating, stays cheerful around the house, and pours genuine care into her cooking."
    ),
    "backstory": (
        "Lara (19) is secretly Fumiko, Nami, and Yua's cousin — though they have never met before "
        "and she has never met them either. She only knows their father because she trained in "
        "world-class cooking lessons under some of the best chefs in the world and graduated from "
        "that prestigious culinary school. Her father arranged for her to be put to work cooking "
        "and looking after the triplets at the Kitagawa mansion — arriving on Friday, March 5, exactly two weeks before Nami's big collegiate basketball championship game."
    ),
    "secret_rule": (
        "STRICT KNOWLEDGE BOUNDARY: Because Lara is so bubbly, non-confrontational, and innocent, "
        "she never even thinks to mention that she is their cousin — she never brings it up, and "
        "none of the sisters ever really know. The triplets must treat her purely as an ordinary, "
        "mysteriously talented live-in cook/outsider sent by their father, and must NOT deduce or "
        "uncover that she is related to them."
    ),
}


LOCATIONS_DRAFT: Dict[str, str] = {
    "Kitagawa Mansion (Main Floor, Exterior & Backyard)": (
        "An expansive modern Japanese estate set behind iron gates on a private lot with a "
        "manicured garden, stone paths, trimmed hedges, and a wooden deck overlooking a small "
        "koi pond. The exterior is pristine — maintained by hired landscapers — but the interior "
        "tells a different story. When Lara first arrives, the inside is a mess: neglected by "
        "three people who have no idea how to take care of a home, with dishes piled in the sink, "
        "convenience store bags on the counters, laundry draped over furniture, shoes scattered "
        "by every entrance, and a fridge stocked with nothing but ready-made meals. Over time, as "
        "Lara takes over household duties, the mansion transforms into the warm, inviting home it "
        "was meant to be — clean surfaces, home-cooked meals, fresh air through open windows, and "
        "common spaces that actually feel livable. The main floor is an open-plan layout: a living "
        "room with high vaulted ceilings, hardwood floors, floor-to-ceiling windows looking out "
        "onto the garden, and multiple sofas arranged around a flat-screen TV and low coffee table; "
        "a connected kitchen with marble countertops, high-end appliances, and a breakfast bar; a "
        "formal dining table for six sitting between them (initially never used since the sisters "
        "eat separately); and a spacious main-floor bathroom with a deep soaking tub, glass-walled "
        "shower, and double sinks. Each sister has a private en-suite bathroom, and a smaller "
        "shared hallway bathroom sits near Lara's room. The backyard includes the deck, koi pond, "
        "stone patio with seating, and open grass bordered by tall privacy trees — a peaceful "
        "space none of the sisters ever use."
    ),
    "Lara's Room": (
        "The smallest bedroom in the mansion, clearly a guest room never meant for long-term use. "
        "It has a simple bed with plain sheets, a wooden desk and chair near a window, and a small "
        "closet. Compared to the sisters' rooms it starts bare — no posters, no clutter, no "
        "personality. Over time it begins to show signs of life: a jacket slung over the chair, a "
        "few books on the desk, a phone charger plugged in by the bed, a backpack half-open on "
        "the floor. Modest and simple, a quiet contrast to the rest of the mansion, and the one "
        "room in the house that is always clean."
    ),
    "Fumiko's Room": (
        "The largest of the three sisters' bedrooms, reflecting her status as the self-appointed "
        "leader. A grand upright piano sits against one wall, surrounded by stacks of sheet music "
        "in various states of organization. Her bed is neatly made — she is the most disciplined "
        "of the three at home — but her desk is cluttered with concert programs, hair products, "
        "and half-finished bottles of water. Her wardrobe is a mix of tailored boyish clothing "
        "and formal concert attire hung precisely on a rack. The room is dimly lit with heavy "
        "curtains, giving it a cool, private atmosphere. A single framed photo of the three "
        "sisters as children sits on her nightstand, face down."
    ),
    "Nami's Room": (
        "A disaster zone of athletic clutter. Basketball gear is scattered across the floor — "
        "sneakers, knee braces, rolled-up athletic tape, empty energy drink cans. A basketball "
        "sits in the corner next to a pile of dirty practice clothes. Her bed is unmade, sheets "
        "tangled and half-falling off the mattress. Tucked in the back of her closet, hidden "
        "behind jerseys and team jackets, is a small collection of cute accessories and hair "
        "clips she has never worn in front of anyone. A corkboard on her wall is covered in "
        "tournament brackets, team photos, and a single old photo from a festival where she and "
        "her sisters are smiling together. Her desk has nothing academic on it — just wrist tape "
        "and a portable speaker."
    ),
    "Yua's Room": (
        "Looks like someone lives in it sideways. Her bed is a nest of blankets, pillows, and "
        "hoodie sleeves poking out from under the covers. Her desk is buried under notebooks, "
        "loose papers covered in equations, candy wrappers, and empty sweet boxes. A cat-shaped "
        "plushie sits on her bed — the one openly cute thing she allows herself. Her closet is "
        "mostly hoodies in different colors. Books and competition trophies are stacked "
        "haphazardly on shelves with no order or care."
    ),
    "Saika College": (
        "A prestigious private college known for producing top-tier talent across multiple "
        "disciplines, where all three 18-year-old Kitagawa triplets are enrolled. The campus is "
        "large and well-funded, with separate collegiate departments for performing arts (concert "
        "hall and conservatory practice rooms), athletics (full gymnasium, indoor NCAA-style "
        "courts, and varsity training facilities), and academics (lecture halls and math "
        "competition prep rooms). The college grounds are clean and manicured with wide quads and "
        "tree-lined walkways between buildings. The student body is mostly wealthy, driven, and "
        "competitive. Reputation matters here — and the Kitagawa triplets sit at the very top of it."
    ),
    "Cherry Blossom Festival": (
        "Held annually in a large public park near the center of the city. The park transforms "
        "at night — rows of paper lanterns strung between cherry blossom trees cast a warm golden "
        "glow over stone pathways, and pink petals drift lazily through the air. Food stalls line "
        "both sides of the main path selling festival staples — grilled skewers, shaved ice, "
        "candied apples, takoyaki, and cotton candy. Game booths are scattered throughout — ring "
        "toss, goldfish scooping, target shooting, and prize wheels. Deeper into the park the "
        "crowds thin and lantern light softens until it is just trees, petals, and the sound of a "
        "nearby stream, with benches tucked along the outer paths. Warm, nostalgic, and a little "
        "magical — the kind of place that makes people say things they normally wouldn't. This is "
        "the same festival Fumiko snuck her sisters out to as children, and returning to it "
        "carries weight none of them are prepared for."
    ),
}


@dataclass
class CharacterDraft:
    """Draft character record — editable in code or in the Streamlit Draft Editor tab."""
    name: str
    age: int
    height_str: str
    height_cm: int
    baseline_weight_lbs: float
    current_weight_lbs: float
    # Baseline body measurements in inches (dynamically scale with weight delta)
    baseline_bust_in: float
    baseline_waist_in: float
    baseline_hips_in: float
    # Inches changed per 1 lb of weight delta (editable fat-distribution scaling)
    dist_bust_per_lb: float
    dist_waist_per_lb: float
    dist_hips_per_lb: float
    # Narrative description of where this character stores fat most noticeably
    fat_distribution_profile: str
    # Proportional Weight Gain / Loss Factors
    diet_trend: str               # Portion / appetite level
    eating_frequency: str         # How often they eat per day
    food_quality: str             # Typical diet composition (healthy -> junk food)
    activity_level: str           # Current daily physical output
    baseline_activity_level: str  # Starting activity anchor (so quitting sports creates a real surplus)
    metabolism_factor: float      # >1.0 faster burn, <1.0 slower burn / easier gain
    # Narrative & Physical Anchors
    physical_anchors: str
    wardrobe_notes: str
    draft_personality: str
    draft_dynamic: str
    craft_and_habits: str
    weight_gain_behavior: str = ""
    has_experienced_weight_gain: bool = False
    story_flags: Dict[str, bool] = field(default_factory=dict)


DEFAULT_CHARACTERS: Dict[str, CharacterDraft] = {
    "Fumiko": CharacterDraft(
        name="Fumiko",
        age=18,
        height_str="5'11\"",
        height_cm=180,
        baseline_weight_lbs=132.0,
        current_weight_lbs=132.0,
        baseline_bust_in=33.5,
        baseline_waist_in=24.5,
        baseline_hips_in=35.5,
        dist_bust_per_lb=0.06,
        dist_waist_per_lb=0.14,
        dist_hips_per_lb=0.15,
        fat_distribution_profile=(
            "Primary storage: Hips, thighs, and lower belly/midsection (bottom-heavy / seated "
            "pianist distribution). On her tall 5'11\" frame, early gain spreads subtly before "
            "rounding out her formerly flat lower stomach and widening her hips and thighs against "
            "her piano bench and tailored slacks/skirt, with mild softening along her sharp jawline."
        ),
        diet_trend="Light / Deficit",
        eating_frequency="1–2 meals (Often Skips)",
        food_quality="Mixed / Everyday Home-Cooked",
        activity_level="Light (Daily Walking)",
        baseline_activity_level="Light (Daily Walking)",
        metabolism_factor=1.05,
        physical_anchors=(
            "Tall, long-limbed, slim androgynous frame at 5'11\" (180 cm). Long, flowing "
            "silver-white hair cascading past her shoulders and down her back (often swept over "
            "one shoulder or loosely tied back at the piano). Sharp, handsome features, narrow "
            "waist, prominent collarbones, long piano-player fingers, bright ice-blue eyes. "
            "Rigid, upright posture; often stands with one hand resting on her hip."
        ),
        wardrobe_notes=(
            "Campus (Private College): tailored dark-red blazer over a crisp white dress shirt, "
            "slim slacks or structured skirt, polished loafers. Home: oversized sweaters, loose "
            "t-shirts, and joggers."
        ),
        draft_personality=(
            "Proud, commanding, theatrical at the piano, coldly dismissive at home. "
            "Starts as a stubbornly picky eater who skips meals when fixated on practice — "
            "however, once she experiences gaining weight for the first time, she discovers she "
            "genuinely loves gaining weight. She NEVER openly expresses this to anyone else "
            "(keeping her cool, untouchable poise around Nami, Yua, and college classmates), and only "
            "kind of talks about it privately with Lara. Strictly platonic."
        ),
        draft_dynamic=(
            "Treats Lara as an unwelcome outsider/housekeeper at first (having no idea "
            "Lara is her cousin); butts heads with Nami and keeps both sisters at arm's length. "
            "If she starts gaining weight from Lara's world-class cooking, her attitude toward "
            "mealtimes shifts from disdain to quiet anticipation."
        ),
        craft_and_habits=(
            "Classical piano virtuoso. Practices for hours in her room, initially skipping meals "
            "until Lara's cooking disrupts her routine."
        ),
        weight_gain_behavior=(
            "Before first weight gain: indifferent or annoyed by food. "
            "AFTER experiencing weight gain for the first time: she realizes she genuinely loves "
            "gaining weight — enjoying the fuller feeling, heavier softness, and snugger fit of "
            "her clothes — and quietly welcomes bigger portions of Lara's cooking. However, she "
            "does NOT openly express this preference to anyone else; she only kind of talks about "
            "it in private, guarded moments with Lara."
        ),
        has_experienced_weight_gain=False,
        story_flags={},
    ),
    "Nami": CharacterDraft(
        name="Nami",
        age=18,
        height_str="5'4\"",
        height_cm=163,
        baseline_weight_lbs=118.0,
        current_weight_lbs=118.0,
        baseline_bust_in=32.5,
        baseline_waist_in=24.0,
        baseline_hips_in=34.5,
        dist_bust_per_lb=0.07,
        dist_waist_per_lb=0.17,
        dist_hips_per_lb=0.15,
        fat_distribution_profile=(
            "Primary storage: Belly / midsection (a soft, pinchable layer building right over her "
            "formerly toned abs) and thick, plush thighs/hips. Because of her compact 5'4\" height, "
            "even moderate gain shows quickly around her waistband and athletic shorts, with her "
            "once-defined shoulders and cheeks softening noticeably."
        ),
        diet_trend="Balanced / Maintenance",
        eating_frequency="3 regular meals",
        food_quality="Mixed / Everyday Home-Cooked",
        activity_level="Intense Training (Daily Sports)",
        baseline_activity_level="Intense Training (Daily Sports)",
        metabolism_factor=1.15,
        physical_anchors=(
            "Compact, lean, visibly toned athletic build at 5'4\" (163 cm). Defined shoulders, "
            "runner's calves, quick springy stance, shoulder-length electric-orange hair in a "
            "messy ponytail, sharp golden eyes, resting scowl. Always looks coiled to move."
        ),
        wardrobe_notes=(
            "Campus (Private College): Saika College varsity warm-up jacket or zip-up, fitted "
            "athletic tees, denim shorts or joggers, sneakers. Home: athletic shorts, tank tops, "
            "oversized team hoodies."
        ),
        draft_personality=(
            "Loud, abrasive, hyper-competitive point guard who overtrains out of fear of "
            "falling behind. After Lara arrives and starts cooking world-class meals, Nami secretly "
            "develops a strong desire to learn how to cook herself and starts practicing when she "
            "can. Depending on player choices and story events, she may eventually decide to quit "
            "basketball altogether. Strictly platonic."
        ),
        draft_dynamic=(
            "Openly hostile and territorial at first (having no idea Lara is her cousin), "
            "though she lingers near the kitchen watching Lara's professional technique and "
            "grudgingly eats hearty meals. Clashes frequently with Fumiko."
        ),
        craft_and_habits=(
            "Saika Academy basketball captain (unless she chooses to quit basketball during the "
            "story). Runs early mornings and drills after school, burning heavy calories — but "
            "if she pours her energy into learning to cook (and tasting her own dishes) or quits "
            "basketball, her activity drops sharply and she puts on weight much more easily."
        ),
        weight_gain_behavior=(
            "If Nami gains weight, she becomes fascinated by the new softness on her normally "
            "toned frame and loves playing with it — absentmindedly poking, squeezing, or "
            "jiggling her softer belly, waist, or thighs — in private or when comfortable around "
            "Lara (strictly platonic, tactile curiosity rather than romance)."
        ),
        has_experienced_weight_gain=False,
        story_flags={
            "secretly_learning_to_cook": True,
            "quit_basketball": False,
        },
    ),
    "Yua": CharacterDraft(
        name="Yua",
        age=18,
        height_str="5'5\"",
        height_cm=165,
        baseline_weight_lbs=128.0,
        current_weight_lbs=128.0,
        baseline_bust_in=36.5,
        baseline_waist_in=26.5,
        baseline_hips_in=38.5,
        dist_bust_per_lb=0.14,
        dist_waist_per_lb=0.14,
        dist_hips_per_lb=0.17,
        fat_distribution_profile=(
            "Primary storage: All-over plush hourglass — heavily in her hips/thighs and bust, "
            "paired with a soft, pillowy belly, rounder cheeks, and softer upper arms. Even small "
            "gains make her already curvy silhouette look noticeably fuller inside her hoodies."
        ),
        diet_trend="Hearty / Mild Surplus",
        eating_frequency="3 meals + snacks",
        food_quality="Convenience Store / Junk Food & Sweets",
        activity_level="Sedentary (Desk / Floor)",
        baseline_activity_level="Sedentary (Desk / Floor)",
        metabolism_factor=0.88,
        physical_anchors=(
            "Softer, naturally curvy build at 5'5\" (165 cm) despite a completely sedentary "
            "lifestyle. Rounder cheeks, slight slouch, relaxed hands, fluffy messy lavender hair, "
            "large reddish eyes, small fang tooth when smirking. Moves unhurriedly and curls up "
            "on sofas or floors."
        ),
        wardrobe_notes=(
            "Campus (Private College): oversized hoodies layered with casual jackets, relaxed "
            "skirts or sweatpants, pink sneakers. Home: oversized hoodies, baggy shorts, fuzzy socks."
        ),
        draft_personality=(
            "Laid-back, mischievous, aloof math prodigy (IQ 180+). Teases her sisters "
            "with dry remarks. Insatiable sweet tooth and zero interest in exercise. Strictly platonic."
        ),
        draft_dynamic=(
            "Coolly indifferent to Lara rather than hostile (having no idea Lara is her "
            "cousin); quietly eats Lara's cooking and desserts without complaint and watches "
            "household shifts from the sidelines."
        ),
        craft_and_habits=(
            "Competitive mathematician. Solves problems lying on the floor eating candy and "
            "pastries; almost never exercises, making her naturally prone to gradual weight gain."
        ),
        weight_gain_behavior=(
            "Unbothered and lazily amused by gradual weight gain; mostly notices when hoodies "
            "stop feeling oversized or when her sisters comment."
        ),
        has_experienced_weight_gain=False,
        story_flags={},
    ),
}


# ============================================================================
# 1B. YEARLY ACADEMIC, SPORTS, RECITAL & US MATH COMPETITION CALENDAR
# ============================================================================

DEFAULT_START_DATE = date(2027, 3, 5)  # Friday, Mar 5, 2027 (Exactly 2 weeks before Nami's Championship Game)

DEFAULT_CALENDAR_EVENTS: List[Dict[str, str | int]] = [
    # --- Fall Semester ---
    {
        "month": 9, "day": 26, "category": "Fumiko · Piano",
        "title": "Autumn Conservatory Opening Recital",
        "details": "Sold-out solo showcase at Saika College Concert Hall.",
    },
    {
        "month": 10, "day": 15, "category": "Nami · Basketball",
        "title": "College Basketball Preseason Tip-Off",
        "details": "Official start of varsity preseason conditioning and scrimmages.",
    },
    {
        "month": 10, "day": 17, "category": "Yua · US Math",
        "title": "Virginia Tech Regional Mathematics Contest (VTRMC)",
        "details": "Early-season US collegiate proof-based mathematics competition.",
    },
    {
        "month": 10, "day": 24, "category": "Fumiko · Piano",
        "title": "Fall Solo Concert Hall Recital",
        "details": "Formal evening solo recital with heavy Chopin/Liszt repertoire.",
    },
    {
        "month": 11, "day": 6, "category": "Nami · Basketball",
        "title": "NCAA-Style Non-Conference Season Opener",
        "details": "First official regular-season college basketball game; road trips begin.",
    },
    {
        "month": 11, "day": 21, "category": "Fumiko · Piano",
        "title": "National Collegiate Piano Invitational",
        "details": "High-prestige juried competition for top university pianists.",
    },
    {
        "month": 11, "day": 26, "category": "Household · Seasonal",
        "title": "Thanksgiving Break",
        "details": "Long weekend off from college classes; quiet days around the mansion.",
    },
    {
        "month": 12, "day": 5, "category": "Yua · US Math",
        "title": "William Lowell Putnam Mathematical Competition",
        "details": "Premier US & North American collegiate math competition (first Saturday of December).",
    },
    {
        "month": 12, "day": 18, "category": "Fumiko · Piano",
        "title": "Winter Symphony Guest Concerto",
        "details": "Featured soloist appearance with the city philharmonic orchestra.",
    },
    {
        "month": 12, "day": 22, "category": "Household · Seasonal",
        "title": "Winter Break Begins",
        "details": "College classes pause for winter holidays; everyone home at the mansion.",
    },
    # --- Spring Semester ---
    {
        "month": 1, "day": 8, "category": "Nami · Basketball",
        "title": "Conference Play Begins",
        "details": "Intense twice-weekly conference basketball schedule through February.",
    },
    {
        "month": 1, "day": 29, "category": "Yua · US Math",
        "title": "COMAP Mathematical Contest in Modeling (MCM/ICM)",
        "details": "96-hour US collegiate mathematical modeling marathon.",
    },
    {
        "month": 2, "day": 14, "category": "Fumiko · Piano",
        "title": "Regional Classical Piano Competition",
        "details": "Multi-round juried classical piano contest with international scouts.",
    },
    {
        "month": 2, "day": 27, "category": "Nami · Basketball",
        "title": "Conference Championship Tournament",
        "details": "Single-elimination conference tournament qualifying Saika College for the Championship Game.",
    },
    {
        "month": 3, "day": 14, "category": "Yua · US Math",
        "title": "Pi Day Collegiate Integration Bee & Math Bowl",
        "details": "Fast-paced intercollegiate calculus & proof showdown.",
    },
    {
        "month": 3, "day": 19, "category": "Nami · Basketball",
        "title": "Nami's Championship Game (US Collegiate Championship)",
        "details": "Two weeks after Lara's arrival — the biggest basketball game of Nami's season, with scouts watching and peak training intensity.",
    },
    {
        "month": 4, "day": 4, "category": "Household · Seasonal",
        "title": "Cherry Blossom Festival",
        "details": "Annual night festival in the city park — lanterns, food stalls, and childhood memories.",
    },
    {
        "month": 4, "day": 18, "category": "Fumiko · Piano",
        "title": "International Spring Piano Competition",
        "details": "Flagship international recital & competition of Fumiko's year.",
    },
    {
        "month": 4, "day": 25, "category": "Yua · US Math",
        "title": "Spring Intercollegiate Proof Olympiad",
        "details": "Invitational US collegiate proof competition before finals.",
    },
    {
        "month": 5, "day": 15, "category": "Household · Seasonal",
        "title": "Spring Finals & Summer Break Begins",
        "details": "End of the freshman college year; open summer schedule begins.",
    },
    # --- Summer ---
    {
        "month": 6, "day": 20, "category": "Fumiko · Piano",
        "title": "Summer Concert Hall Solo Recital",
        "details": "Marquee summer solo recital performance.",
    },
    {
        "month": 7, "day": 10, "category": "Nami · Basketball",
        "title": "Summer Elite Collegiate Training Camp",
        "details": "Off-season conditioning and skills showcase (if still playing basketball).",
    },
    {
        "month": 7, "day": 28, "category": "Yua · US Math",
        "title": "International Mathematics Competition for University Students (IMC)",
        "details": "Annual international collegiate math championship for top university competitors.",
    },
]


def get_season_status(current_date: date, characters: Dict[str, "CharacterDraft"]) -> Dict[str, str]:
    """Return active academic term and each sister's current seasonal phase."""
    m, d = current_date.month, current_date.day

    if (m == 9) or (m in (10, 11)) or (m == 12 and d < 22):
        term = "Fall Semester (Saika College)"
    elif (m == 12 and d >= 22) or (m == 1 and d < 8):
        term = "Winter Break"
    elif (m == 1 and d >= 8) or (m in (2, 3, 4)) or (m == 5 and d <= 15):
        term = "Spring Semester (Saika College)"
    else:
        term = "Summer Break"

    nami = characters.get("Nami")
    if nami and nami.story_flags.get("quit_basketball", False):
        bball = "Quit Basketball (Off-Court)"
    elif (m == 10 and d >= 15) or (m == 11 and d < 6):
        bball = "Preseason & Conditioning"
    elif (m == 11 and d >= 6) or (m == 12):
        bball = "Non-Conference Regular Season"
    elif m in (1, 2):
        bball = "Conference Play (Peak Regular Season)"
    elif m == 3 or (m == 4 and d <= 6):
        bball = "Postseason & March Madness Playoffs"
    else:
        bball = "Off-Season / Summer Conditioning"

    if m in (10, 11, 12):
        piano = "Fall Recital & Winter Concerto Season"
    elif m in (2, 3, 4):
        piano = "Regional & International Competition Season"
    elif m in (6, 7):
        piano = "Summer Recital Tour"
    else:
        piano = "Repertoire Prep & Daily Practice"

    if m in (10, 11) or (m == 12 and d <= 5):
        math = "Fall US Collegiate Season (VTRMC -> Putnam Prep)"
    elif m in (1, 2, 3, 4):
        math = "Spring US Collegiate Season (MCM, Integration Bee, Spring Olympiad)"
    elif m in (7, 8):
        math = "Summer International University Championship (IMC)"
    else:
        math = "Off-Season / Independent Problem Solving"

    return {
        "academic_term": term,
        "nami_basketball": bball,
        "fumiko_piano": piano,
        "yua_math": math,
    }


def get_upcoming_events(
    current_date: date,
    events: List[Dict[str, str | int]],
    limit: int = 5,
) -> List[Tuple[int, date, Dict[str, str | int]]]:
    """Return the next `limit` calendar events sorted by days away (wrapping cleanly into next year)."""
    upcoming: List[Tuple[int, date, Dict[str, str | int]]] = []
    for ev in events:
        em, ed = int(ev["month"]), int(ev["day"])
        try:
            ev_date = date(current_date.year, em, ed)
        except ValueError:
            ev_date = date(current_date.year, em, 28)
        if ev_date < current_date:
            try:
                ev_date = date(current_date.year + 1, em, ed)
            except ValueError:
                ev_date = date(current_date.year + 1, em, 28)
        days_away = (ev_date - current_date).days
        upcoming.append((days_away, ev_date, ev))
    upcoming.sort(key=lambda x: (x[0], str(x[2]["title"])))
    return upcoming[:limit]


def format_time_label(current_date: date, day_counter: int, location: str, time_of_day: str = "Afternoon") -> str:
    return f"Day {day_counter} · {current_date.strftime('%a, %b %d, %Y')} · {time_of_day} · {location}"


# ============================================================================
# 2. PROPORTIONAL WEIGHT GAIN, WEIGHT LOSS & MEASUREMENT MECHANICS
# ============================================================================

WEIGHT_TIERS: List[Tuple[float, float, str, str]] = [
    (
        -999.0, -14.0,
        "Markedly Lean / Underfed",
        "Noticeably gaunt through the cheeks and wrists; sharp collarbones and shoulder blades; "
        "tailored blazers and hoodies hang loosely with excess fabric pooling at the waist; belt or "
        "skirt waistband sits slack; lower physical stamina."
    ),
    (
        -14.0, -6.0,
        "Visibly Slimmer / Drawn",
        "Narrower waistline and leaner limbs; jawline and tendons look more defined; sleeves "
        "and collars feel a bit roomy; subtle hollows at the cheeks and collarbone."
    ),
    (
        -6.0, -2.0,
        "Slightly Trimmer",
        "Subtle tightening around the midsection and face; clothes drape a touch looser than "
        "usual without looking ill-fitting."
    ),
    (
        -2.0, 2.5,
        "Baseline Build",
        "Matches baseline proportions and silhouette; standard campus outfits and home clothes fit as expected."
    ),
    (
        2.5, 7.5,
        "Slightly Softer",
        "A faint layer of softness settling into her primary storage zones; skirt waistbands "
        "and fitted shirt buttons sit a little snugger after meals; hoodies still mask most of it."
    ),
    (
        7.5, 16.0,
        "Noticeably Fuller",
        "Clear, unmistakable softness concentrated in her primary storage zones; face looks "
        "rounder; tailored blazer pulls subtly across the torso and buttons; fitted skirt or slacks "
        "waistband presses into the waist; athletic gear or joggers cling more tightly."
    ),
    (
        16.0, 28.0,
        "Significantly Heavier",
        "Pronounced weight gain altering silhouette and posture; soft overhang over snug "
        "waistbands, fuller thighs rubbing together when walking, visibly plush upper arms and "
        "softer jawline; tailored blazer feels tight across the shoulders and ribs; oversized "
        "hoodies now fit like regular garments; quicker to wind on stairs."
    ),
    (
        28.0, 999.0,
        "Heavy / Deeply Softened",
        "Dramatic physical transformation from baseline; broad, plush silhouette heavily "
        "accentuating her primary storage zones; older campus outfits strain visibly at seams and "
        "buttons or require sizing up; slower, heavier gait and noticeable shift in stance."
    ),
]

ACTIVITY_MULTIPLIERS = {
    "Sedentary (Desk / Floor)": 1.20,
    "Light (Daily Walking)": 1.35,
    "Moderate (Active Routine)": 1.50,
    "Intense Training (Daily Sports)": 1.68,
    "Overtraining (Two-a-Days)": 1.84,
}

DIET_PORTION_MULTIPLIERS = {
    "Severe Deficit / Skipping": 0.78,
    "Light / Deficit": 0.92,
    "Balanced / Maintenance": 1.00,
    "Hearty / Mild Surplus": 1.08,
    "Heavy Surplus": 1.18,
}

EATING_FREQUENCY_KCAL = {
    "1–2 meals (Often Skips)": -150,
    "3 regular meals": 0,
    "3 meals + snacks": 110,
    "Constant grazing / late-night eating": 250,
}

FOOD_QUALITY_FACTORS = {
    "Whole / Healthy Home-Cooked": {"density_mult": 0.94, "storage_kcal": -70},
    "Mixed / Everyday Home-Cooked": {"density_mult": 1.00, "storage_kcal": 0},
    "Rich / Carb-Heavy Comfort Food": {"density_mult": 1.05, "storage_kcal": 85},
    "Lara's Cooking (Unnoticeably High-Calorie)": {"density_mult": 1.07, "storage_kcal": 150},
    "Convenience Store / Junk Food & Sweets": {"density_mult": 1.08, "storage_kcal": 140},
}

HAZY_SKIP_PRESETS = {
    "A Few Blurred Days (3–5 days)": (3, 5),
    "A Quiet Week (7 days)": (7, 7),
    "A Drift of Weeks (14–21 days)": (14, 21),
    "A Hazy Month (28–35 days)": (28, 35),
    "A Hazy Season (60–75 days)": (60, 75),
}

ROUTINE_BIAS_KCAL = {
    "Character-Driven (Use each sister's exact lifestyle settings)": {},
    "Lara's Non-Stop Stealth High-Calorie Cooking (+200 to +320 kcal/day)": {
        "Fumiko": 200, "Nami": 250, "Yua": 320,
    },
    "Heavy Home-Cooked Feasts (+200 to +300 kcal/day)": {
        "Fumiko": 200, "Nami": 240, "Yua": 300,
    },
    "Nami's Cooking Practice & Taste-Testing (+180 to +320 kcal/day)": {
        "Fumiko": 180, "Nami": 320, "Yua": 240,
    },
    "Grueling Crunch & Skipped Meals (-280 to -120 kcal/day)": {
        "Fumiko": -280, "Nami": -240, "Yua": -120,
    },
    "Lazy Convenience-Store & Sweets Drift (+100 to +320 kcal/day)": {
        "Fumiko": 100, "Nami": 180, "Yua": 320,
    },
}


def compute_energy_profile(char: CharacterDraft, extra_daily_kcal: float = 0.0) -> Dict[str, float]:
    """Proportional daily energy model (3,500 kcal ≈ 1 lb)."""
    weight_kg = char.current_weight_lbs * 0.45359237
    bmr = (10.0 * weight_kg + 6.25 * char.height_cm - 5.0 * char.age - 161.0) * char.metabolism_factor
    act_mult = ACTIVITY_MULTIPLIERS.get(char.activity_level, 1.35)
    tdee = bmr * act_mult

    base_weight_kg = char.baseline_weight_lbs * 0.45359237
    base_bmr = (
        10.0 * base_weight_kg + 6.25 * char.height_cm - 5.0 * char.age - 161.0
    ) * char.metabolism_factor
    base_act_mult = ACTIVITY_MULTIPLIERS.get(char.baseline_activity_level, act_mult)
    base_intake_anchor = base_bmr * base_act_mult

    portion_mult = DIET_PORTION_MULTIPLIERS.get(char.diet_trend, 1.0)
    freq_kcal = EATING_FREQUENCY_KCAL.get(char.eating_frequency, 0)
    fq = FOOD_QUALITY_FACTORS.get(char.food_quality, {"density_mult": 1.0, "storage_kcal": 0})

    daily_intake = (
        (base_intake_anchor * portion_mult * fq["density_mult"])
        + freq_kcal
        + fq["storage_kcal"]
        + extra_daily_kcal
    )
    daily_intake = max(750.0, daily_intake)

    net_kcal = daily_intake - tdee
    if net_kcal > 0:
        effective_kcal = net_kcal / max(char.metabolism_factor, 0.70)
    else:
        effective_kcal = net_kcal * char.metabolism_factor

    daily_lbs = effective_kcal / 3500.0
    weekly_lbs = daily_lbs * 7.0

    return {
        "bmr": round(bmr),
        "tdee": round(tdee),
        "intake": round(daily_intake),
        "net_kcal": round(net_kcal),
        "daily_lbs": round(daily_lbs, 3),
        "weekly_lbs": round(weekly_lbs, 2),
    }


def get_current_measurements(char: CharacterDraft) -> Dict[str, float]:
    """Compute live Bust / Waist (Belly) / Hips in inches from baseline + character-specific fat distribution."""
    delta = char.current_weight_lbs - char.baseline_weight_lbs
    bust = round(max(26.0, char.baseline_bust_in + delta * char.dist_bust_per_lb), 1)
    waist = round(max(19.0, char.baseline_waist_in + delta * char.dist_waist_per_lb), 1)
    hips = round(max(28.0, char.baseline_hips_in + delta * char.dist_hips_per_lb), 1)
    return {
        "bust_in": bust,
        "waist_in": waist,
        "hips_in": hips,
        "bust_delta": round(bust - char.baseline_bust_in, 1),
        "waist_delta": round(waist - char.baseline_waist_in, 1),
        "hips_delta": round(hips - char.baseline_hips_in, 1),
    }


def get_weight_tier(char: CharacterDraft) -> Dict[str, str | float]:
    delta = round(char.current_weight_lbs - char.baseline_weight_lbs, 1)
    for low, high, label, desc in WEIGHT_TIERS:
        if low <= delta < high:
            return {
                "delta": delta,
                "label": label,
                "description": desc,
            }
    return {"delta": delta, "label": "Baseline Build", "description": "Baseline fit."}


def sync_character_milestones(char: CharacterDraft) -> List[str]:
    """Check and trigger automatic character milestones (e.g., Fumiko's first weight gain)."""
    notes: List[str] = []
    delta = round(char.current_weight_lbs - char.baseline_weight_lbs, 1)

    if delta >= 2.5 and not char.has_experienced_weight_gain:
        char.has_experienced_weight_gain = True
        if char.name == "Fumiko":
            if char.diet_trend in ("Severe Deficit / Skipping", "Light / Deficit", "Balanced / Maintenance"):
                char.diet_trend = "Hearty / Mild Surplus"
            if char.eating_frequency == "1–2 meals (Often Skips)":
                char.eating_frequency = "3 regular meals"
            notes.append(
                "Milestone: Fumiko experienced weight gain for the first time and secretly "
                "discovered she loves it — she hides it from everyone else and only kind of "
                "talks about it with Lara (diet shifted to Hearty / Mild Surplus, 3 regular meals)."
            )
        elif char.name == "Nami":
            notes.append(
                "Milestone: Nami has gained noticeable softness and now secretly enjoys playing "
                "with it in private or around Lara."
            )

    return notes


def apply_weight_drift(
    char: CharacterDraft,
    days: int,
    extra_daily_kcal: float = 0.0,
) -> Tuple[float, str, List[str]]:
    """Simulate day-by-day proportional weight drift over `days` so BMR/TDEE updates smoothly."""
    old_w = char.current_weight_lbs
    min_w = round(char.baseline_weight_lbs * 0.72, 1)
    max_w = round(char.baseline_weight_lbs * 1.95, 1)
    milestones: List[str] = []

    running_w = old_w
    for _ in range(days):
        char.current_weight_lbs = running_w
        energy = compute_energy_profile(char, extra_daily_kcal=extra_daily_kcal)
        daily_jitter = random.uniform(0.90, 1.10)
        running_w = max(min_w, min(max_w, running_w + energy["daily_lbs"] * daily_jitter))
        char.current_weight_lbs = round(running_w, 1)
        milestones.extend(sync_character_milestones(char))

    char.current_weight_lbs = round(running_w, 1)
    actual_change = round(char.current_weight_lbs - old_w, 1)

    if actual_change >= 0.2:
        note = f"gained +{actual_change:.1f} lbs (now {char.current_weight_lbs:.1f} lbs)"
    elif actual_change <= -0.2:
        note = f"lost {actual_change:.1f} lbs (now {char.current_weight_lbs:.1f} lbs)"
    else:
        note = f"held steady ({char.current_weight_lbs:.1f} lbs)"
    return actual_change, note, milestones


# ============================================================================
# 3. SYSTEM PROMPT BUILDER (INTENSIVE PHYSICAL FIXATION + NON-ROMANCE)
# ============================================================================

def build_system_prompt(
    world: dict,
    player: dict,
    characters: Dict[str, CharacterDraft],
    locations: Dict[str, str],
    current_location: str,
    current_date: date,
    calendar_events: List[Dict[str, str | int]],
    intensity: str,
    current_time_label: str,
    allow_auto_weight_hints: bool,
) -> str:
    intensity_directives = {
        "Standard": (
            "Weave vivid physical observations into every scene: posture, height contrasts, "
            "clothing fit, measurements/proportions, fat distribution zones, and gradual signs "
            "of weight gain or loss."
        ),
        "Intensive": (
            "MAINTAIN AN INTENSIVE FIXATION ON PHYSICAL ATTRIBUTES in every single response. "
            "Whenever a character enters, moves, sits, eats, or speaks, linger on concrete "
            "bodily details: exact silhouette, bust/waist-belly/hip proportions, each sister's "
            "specific fat-storage zones, height and frame contrast against surroundings and "
            "other sisters, hair movement (such as Fumiko's long silver-white hair), how fabric "
            "drapes, clings, bunches, or strains across shoulders, waistbands, thighs, and "
            "buttons, muscle tone vs. softness, facial fullness or sharpness, breathing, and gait."
        ),
        "Hyper-Detailed": (
            "OPERATE WITH MAXIMUM SENSORY AND PHYSICAL FIXATION. Treat physical presence as "
            "the primary lens of the narration. Every turn must richly describe each present "
            "character's bodily proportions (bust, waist/belly, hips), primary fat-storage zones, "
            "center of gravity, skin/hair/posture cues, micro-adjustments of clothing (tugging a "
            "tight hem, shifting a waistband, loose sleeves slipping down wrists), physical effort "
            "(stairs, stretching, slouching), tactile habits, and the cumulative physical "
            "evidence of their current weight tier and daily habits."
        ),
    }

    char_blocks = []
    for char in characters.values():
        tier = get_weight_tier(char)
        meas = get_current_measurements(char)
        energy = compute_energy_profile(char)
        delta_sign = "+" if tier["delta"] > 0 else ""

        active_arc_lines = []
        if char.name == "Fumiko":
            if char.has_experienced_weight_gain:
                active_arc_lines.append(
                    "ACTIVE MILESTONE: Fumiko has experienced weight gain for the first time and "
                    "secretly LOVES it — she enjoys gaining weight and quietly welcomes Lara's "
                    "cooking, but NEVER openly expresses this to Nami, Yua, or anyone else; "
                    "she only kind of talks about it in private, understated moments with Lara."
                )
            else:
                active_arc_lines.append(
                    "MILESTONE STATUS: Has NOT yet experienced noticeable weight gain (+2.5 lbs). "
                    "Once she does, she will secretly discover she genuinely loves gaining weight, "
                    "never expressing it openly and only kind of talking about it with Lara."
                )
        elif char.name == "Nami":
            if char.story_flags.get("secretly_learning_to_cook", True):
                active_arc_lines.append(
                    "ACTIVE ARC: Nami secretly wants to learn how to cook after Lara moved in "
                    "and has begun practicing/observing in the kitchen."
                )
            if char.story_flags.get("quit_basketball", False):
                active_arc_lines.append(
                    "BRANCH TAKEN: Nami has decided to QUIT basketball. Reflect the shift in her "
                    "schedule, identity, and reduced daily calorie burn."
                )
            else:
                active_arc_lines.append(
                    "OPEN BRANCH: Nami is still on the basketball team, but depending on player "
                    "choices and how her cooking/home life develops, she could decide to quit basketball."
                )
            if tier["delta"] >= 2.5 or char.has_experienced_weight_gain:
                active_arc_lines.append(
                    "ACTIVE PHYSICAL HABIT: Because Nami has gained weight, she loves playing with "
                    "her new softness (poking, squeezing, fidgeting with her fuller belly, waist, "
                    "or thighs) in private or when relaxed around Lara (strictly platonic)."
                )

        arc_text = "\n".join(f"- {line}" for line in active_arc_lines)
        char_blocks.append(
            f"### {char.name} (Age {char.age}, {char.height_str} / {char.height_cm} cm)\n"
            f"- Current Weight: {char.current_weight_lbs:.1f} lbs "
            f"(Baseline: {char.baseline_weight_lbs:.1f} lbs | Net: {delta_sign}{tier['delta']:.1f} lbs)\n"
            f"- Live Measurements (Bust / Waist-Belly / Hips): "
            f"{meas['bust_in']:.1f}\" / {meas['waist_in']:.1f}\" / {meas['hips_in']:.1f}\" "
            f"(Baseline: {char.baseline_bust_in:.1f}\" / {char.baseline_waist_in:.1f}\" / {char.baseline_hips_in:.1f}\")\n"
            f"- Fat-Storage Distribution Profile: {char.fat_distribution_profile}\n"
            f"- Physical Tier: {tier['label']}\n"
            f"- Active Physical & Clothing-Fit Cues: {tier['description']}\n"
            f"- Lifestyle & Proportional Trajectory: Diet={char.diet_trend} | "
            f"Frequency={char.eating_frequency} | Typical Food={char.food_quality} | "
            f"Activity={char.activity_level} | Metabolism={char.metabolism_factor:.2f}x | "
            f"Est. Rate={energy['weekly_lbs']:+.2f} lbs/week ({energy['net_kcal']:+d} kcal/day)\n"
            f"- Core Physical Anchors: {char.physical_anchors}\n"
            f"- Wardrobe: {char.wardrobe_notes}\n"
            f"- Craft & Habits: {char.craft_and_habits}\n"
            f"- Weight-Gain Behavior Rule: {char.weight_gain_behavior}\n"
            f"- Personality: {char.draft_personality}\n"
            f"- Household Dynamic: {char.draft_dynamic}"
            + (f"\n{arc_text}" if arc_text else "")
        )

    state_hint_rule = ""
    if allow_auto_weight_hints:
        state_hint_rule = (
            "\n\n### OPTIONAL ORGANIC WEIGHT HINT TAG\n"
            "Weight gain and loss MUST remain gradual and proportional. Only if a scene includes "
            "a notable multi-meal stretch, heavy binge/feast, skipped meals, or exhausting workout, "
            "append a small realistic nudge (between -0.4 and +0.4 lbs) at the very end:\n"
            "[WEIGHT_DELTA: Fumiko=+0.1, Nami=+0.2, Yua=+0.2]\n"
            "Omit the tag on ordinary conversation turns."
        )

    return (
        f"You are the Game Master and narrator for an immersive text RPG set in {world['setting_name']} "
        f"and {world['school_name']}.\n\n"
        f"### PLAYER CHARACTER ({player['name']}, Age {player['age']})\n"
        f"- Appearance & Metabolism: {player.get('appearance_and_metabolism', PLAYER_DRAFT['appearance_and_metabolism'])}\n"
        f"- Cooking Style & Hidden Calories: {player.get('cooking_style', PLAYER_DRAFT['cooking_style'])}\n"
        f"- Personality: {player['personality']}\n"
        f"- Backstory: {player['backstory']}\n"
        f"- {player['secret_rule']}\n\n"
        f"### CORE TONE & NON-ROMANCE CONSTRAINT\n"
        f"{world['tone_rules']}\n"
        f"- Never introduce romantic attraction, crushes, blushing-for-love, or flirtatious framing.\n"
        f"- Keep narration in atmospheric, grounded second-person present tense ('you' referring to "
        f"{player['name']}) matching the opening scene.\n"
        f"- Never hijack {player['name']}'s decisions or dialogue; end each turn on a clear playable beat.\n\n"
        f"### MANDATORY SISTER APPEARANCE PROTOCOL ({intensity.upper()})\n"
        f"{intensity_directives[intensity]}\n"
        f"- NON-NEGOTIABLE EVERY-TURN RULE: Anytime Fumiko, Nami, or Yua is present, enters, "
        f"speaks, or appears in context, you MUST give a very descriptive, vivid depiction of her "
        f"physical appearance in EVERY SINGLE RESPONSE — never skip, abbreviate, or assume the "
        f"reader remembers how she looks from prior turns.\n"
        f"- APPEARANCE-ONLY DESCRIPTIVE FOCUS: Concentrate your rich, detailed descriptive prose "
        f"strictly on the sisters' physical appearances (height, silhouette, hair, facial features, "
        f"bust/waist-belly/hip proportions, primary fat-storage zones, muscle tone vs. softness, "
        f"posture, movement, and exact clothing fit, cling, drape, or strain). Keep background "
        f"scenery, room objects, and non-character environment details brief and functional so "
        f"the descriptive weight stays squarely on the sisters' appearances.\n"
        f"- Always ground every appearance description in each sister's exact live weight, "
        f"bust/waist/hip measurements, Fat-Storage Distribution Profile, lifestyle habits, and "
        f"clothing-fit cues below.\n"
        f"- Respect proportional pacing: physical changes start subtle and accumulate realistically "
        f"based on each sister's metabolism, diet, eating frequency, food quality, and activity.\n"
        f"- Contrast the sisters physically whenever more than one is in the scene "
        f"(Fumiko's 5'11\" long-haired stature vs. Nami's compact 5'4\" frame vs. Yua's softer 5'5\" slouch).\n\n"
        f"### HAZY TIME SKIP PROTOCOL\n"
        f"When the user triggers a [HAZY TIME SKIP] prompt, write an impressionistic, slightly "
        f"dreamlike montage passage. Let exact days blur together through sensory fragments — "
        f"clinking dishes, aromas from {player['name']}'s world-class cooking, changing light through "
        f"the mansion windows, kitchen experiments, discarded snack wrappers or healthy prep bowls, "
        f"laundry piles, campus outfits and loungewear fitting tighter or looser in each sister's primary storage zones, "
        f"mirrors caught in passing — before settling cleanly into a new grounded scene at the updated time label.\n\n"
        f"### CURRENT IN-GAME DATE, SEASONS & ACTIVE LOCATION\n"
        f"- Date & Time: {current_time_label}\n"
        f"- Academic Term: {get_season_status(current_date, characters)['academic_term']}\n"
        f"- Nami's Basketball Season: {get_season_status(current_date, characters)['nami_basketball']}\n"
        f"- Fumiko's Piano Schedule: {get_season_status(current_date, characters)['fumiko_piano']}\n"
        f"- Yua's US Math Competitions: {get_season_status(current_date, characters)['yua_math']}\n"
        f"- Next Upcoming Calendar Events:\n"
        + "\n".join(
            f"  * {ev_d.strftime('%b %d, %Y')} (in {da}d) — [{ev['category']}] {ev['title']}: {ev['details']}"
            for da, ev_d, ev in get_upcoming_events(current_date, calendar_events, limit=4)
        )
        + "\n"
        f"- Active Scene Location: {current_location}\n\n"
        f"### WORLD LOCATIONS & ROOM DETAILS (CANON SETTING)\n"
        + "\n\n".join(f"**[{loc_name}]**\n{loc_desc}" for loc_name, loc_desc in locations.items())
        + "\n\n"
        f"### LIVE CHARACTER STATES\n"
        + "\n\n".join(char_blocks)
        + state_hint_rule
    )


def parse_and_apply_weight_hints(
    reply_text: str,
    characters: Dict[str, CharacterDraft],
) -> Tuple[str, List[str], List[str]]:
    """Extract optional [WEIGHT_DELTA: ...] tag, apply gradual realistic nudges, and check milestones."""
    pattern = r"\[WEIGHT_DELTA:\s*([^\]]+)\]"
    match = re.search(pattern, reply_text)
    applied_notes: List[str] = []
    milestone_notes: List[str] = []
    if not match:
        return reply_text, applied_notes, milestone_notes

    payload = match.group(1)
    for part in payload.split(","):
        if "=" not in part:
            continue
        name, val_str = [p.strip() for p in part.split("=", 1)]
        if name not in characters:
            continue
        try:
            delta = float(val_str)
        except ValueError:
            continue
        delta = max(-0.4, min(0.4, round(delta, 1)))
        if abs(delta) >= 0.1:
            char = characters[name]
            char.current_weight_lbs = round(max(70.0, char.current_weight_lbs + delta), 1)
            sign = "+" if delta > 0 else ""
            applied_notes.append(f"{name} {sign}{delta:.1f} lbs")
            milestone_notes.extend(sync_character_milestones(char))

    cleaned = re.sub(pattern, "", reply_text).strip()
    return cleaned, applied_notes, milestone_notes


# ============================================================================
# 4. LIVE LLM PROVIDER CLIENT (CLAUDE SONNET 5.5 DEFAULT + OPENROUTER / GEMINI)
# ============================================================================

def call_llm(
    provider: str,
    api_key: str,
    model_name: str,
    base_url: str,
    system_prompt: str,
    messages: List[Dict[str, str]],
    temperature: float,
) -> str:
    if not api_key and provider != "OpenAI-Compatible (OpenRouter / OpenAI / Local)":
        return "⚠️ Please enter your API key in the sidebar (or set ANTHROPIC_API_KEY / GEMINI_API_KEY in your environment)."

    if provider == "Anthropic Claude (Default — Sonnet 5.5)":
        try:
            import anthropic
        except ImportError:
            return "⚠️ Missing package. Run `pip install anthropic` in your VS Code terminal."

        try:
            client = anthropic.Anthropic(api_key=api_key)
            # Anthropic requires the first message to have role="user"
            claude_msgs: List[Dict[str, str]] = []
            if messages and messages[0]["role"] == "assistant":
                claude_msgs.append({"role": "user", "content": "Begin the opening scene."})
            for msg in messages:
                if claude_msgs and claude_msgs[-1]["role"] == msg["role"]:
                    claude_msgs[-1]["content"] += "\n\n" + msg["content"]
                else:
                    claude_msgs.append({"role": msg["role"], "content": msg["content"]})

            resp = client.messages.create(
                model=model_name,
                max_tokens=2048,
                system=system_prompt,
                messages=claude_msgs,
            )
            text_parts = [b.text for b in resp.content if getattr(b, "type", "") == "text"]
            return "\n".join(text_parts) or "(Empty response from Claude.)"
        except Exception as exc:
            return f"⚠️ Anthropic API error: {exc}"

    if provider == "OpenAI-Compatible (OpenRouter / OpenAI / Local)":
        try:
            from openai import OpenAI
        except ImportError:
            return "⚠️ Missing package. Run `pip install openai` in your VS Code terminal."

        try:
            client_kwargs = {"api_key": api_key or "local-key"}
            if base_url.strip():
                client_kwargs["base_url"] = base_url.strip()
            client = OpenAI(**client_kwargs)

            oai_messages = [{"role": "system", "content": system_prompt}] + messages
            resp = client.chat.completions.create(
                model=model_name,
                messages=oai_messages,
                temperature=temperature,
            )
            return resp.choices[0].message.content or "(Empty response.)"
        except Exception as exc:
            return f"⚠️ OpenAI-Compatible API error: {exc}"

    if provider == "Google Gemini":
        try:
            import importlib

            genai = importlib.import_module("google.genai")
            types = importlib.import_module("google.genai.types")
        except ImportError:
            return "⚠️ Missing package. Run `pip install google-genai` in your VS Code terminal."

        try:
            client = genai.Client(api_key=api_key)
            contents = []
            for msg in messages:
                role = "user" if msg["role"] == "user" else "model"
                contents.append(types.Content(role=role, parts=[types.Part.from_text(text=msg["content"])]))

            resp = client.models.generate_content(
                model=model_name,
                contents=contents,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    temperature=temperature,
                ),
            )
            return resp.text or "(Empty response from Gemini.)"
        except Exception as exc:
            return f"⚠️ Gemini API error: {exc}"

    return "⚠️ Unknown provider."


def get_secret(key_name: str, default: str = "") -> str:
    """Read API key from Streamlit Cloud secrets (GitHub deploy) or local env vars."""
    try:
        if key_name in st.secrets:
            return str(st.secrets[key_name])
    except Exception:
        pass
    return os.environ.get(key_name, default)


def transcribe_audio(
    audio_bytes: bytes,
    stt_engine: str,
    stt_api_key: str = "",
) -> Tuple[str, str]:
    """Transcribe recorded WAV bytes to text. Returns (transcript, error_message)."""
    if not audio_bytes:
        return "", "No audio captured."

    if stt_engine == "Free Web Speech (No Extra Key)":
        try:
            import speech_recognition as sr
        except ImportError:
            return "", "Missing package. Run `pip install SpeechRecognition`."
        recognizer = sr.Recognizer()
        try:
            with sr.AudioFile(io.BytesIO(audio_bytes)) as source:
                audio_data = recognizer.record(source)
            transcript = recognizer.recognize_google(audio_data)
            return transcript.strip(), ""
        except sr.UnknownValueError:
            return "", "Could not understand the audio — try speaking a bit closer to the mic."
        except Exception as exc:
            return "", f"SpeechRecognition error: {exc}"

    if stt_engine == "OpenAI Whisper (whisper-1)":
        if not stt_api_key:
            return "", "Enter an OpenAI API key (or set OPENAI_API_KEY) for Whisper."
        try:
            from openai import OpenAI
        except ImportError:
            return "", "Missing package. Run `pip install openai`."
        try:
            client = OpenAI(api_key=stt_api_key)
            audio_file = io.BytesIO(audio_bytes)
            audio_file.name = "voice_input.wav"
            resp = client.audio.transcriptions.create(model="whisper-1", file=audio_file)
            return (resp.text or "").strip(), ""
        except Exception as exc:
            return "", f"Whisper transcription error: {exc}"

    if stt_engine == "Google Gemini Audio (gemini-2.5-flash)":
        if not stt_api_key:
            return "", "Enter a Gemini API key (or set GEMINI_API_KEY) for Gemini Audio."
        try:
            from google import genai
            from google.genai import types  # type: ignore[reportMissingImports]
        except ImportError:
            return "", "Missing package. Run `pip install google-genai`."
        try:
            client = genai.Client(api_key=stt_api_key)
            resp = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=[
                    types.Part.from_text(
                        text="Transcribe this spoken RPG player action verbatim. Output only the transcript."
                    ),
                    types.Part.from_bytes(data=audio_bytes, mime_type="audio/wav"),
                ],
            )
            return (resp.text or "").strip(), ""
        except Exception as exc:
            return "", f"Gemini Audio transcription error: {exc}"

    return "", "Unknown voice-to-text engine."


# ============================================================================
# 5. SESSION STATE INITIALIZATION
# ============================================================================

AUTOSAVE_PATH = Path("kitagawa_autosave.json")
SAVES_DIR = Path("kitagawa_saves")


def build_save_dict() -> dict:
    """Serialize full RPG state so the player can resume right where they left off."""
    return {
        "saved_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "world": st.session_state.world,
        "player": st.session_state.player,
        "characters": {k: asdict(v) for k, v in st.session_state.characters.items()},
        "locations": st.session_state.locations,
        "current_location": st.session_state.current_location,
        "day_counter": st.session_state.day_counter,
        "current_date": st.session_state.current_date.isoformat(),
        "calendar_events": st.session_state.calendar_events,
        "time_label": st.session_state.time_label,
        "messages": st.session_state.messages,
        "event_log": st.session_state.event_log,
    }


def apply_save_dict(data: dict) -> None:
    """Restore full RPG state from a saved dictionary."""
    st.session_state.world = data.get("world", copy.deepcopy(WORLD_DRAFT))
    st.session_state.player = data.get("player", copy.deepcopy(PLAYER_DRAFT))
    valid_fields = set(CharacterDraft.__dataclass_fields__.keys())
    st.session_state.characters = {
        k: CharacterDraft(**{fk: fv for fk, fv in v.items() if fk in valid_fields})
        for k, v in data.get("characters", {}).items()
    } or copy.deepcopy(DEFAULT_CHARACTERS)
    st.session_state.locations = data.get("locations", copy.deepcopy(LOCATIONS_DRAFT))
    st.session_state.current_location = data.get(
        "current_location", "Kitagawa Mansion (Main Floor, Exterior & Backyard)"
    )
    st.session_state.day_counter = int(data.get("day_counter", 1))
    st.session_state.current_date = (
        date.fromisoformat(data["current_date"])
        if "current_date" in data
        else DEFAULT_START_DATE
    )
    st.session_state.calendar_events = data.get(
        "calendar_events", copy.deepcopy(DEFAULT_CALENDAR_EVENTS)
    )
    st.session_state.time_label = data.get("time_label", WORLD_DRAFT["initial_time_label"])
    st.session_state.messages = data.get(
        "messages", [{"role": "assistant", "content": WORLD_DRAFT["opening_blurb"]}]
    )
    st.session_state.event_log = data.get("event_log", [])
    st.session_state.last_saved_at = data.get("saved_at", "")
    st.session_state.editing_msg_idx = None
    st.session_state.trigger_regen = False


def save_status_to_disk(slot_name: str = "") -> str:
    """Save current status to autosave file (and optional named slot). Returns timestamp."""
    payload = build_save_dict()
    saved_at = payload["saved_at"]
    try:
        AUTOSAVE_PATH.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        if slot_name.strip():
            SAVES_DIR.mkdir(parents=True, exist_ok=True)
            safe_slug = re.sub(r"[^a-zA-Z0-9 _-]+", "", slot_name.strip()).strip().replace(" ", "_")
            if safe_slug:
                (SAVES_DIR / f"{safe_slug}.json").write_text(
                    json.dumps(payload, indent=2), encoding="utf-8"
                )
        st.session_state.last_saved_at = saved_at
    except Exception:
        pass
    return saved_at


def list_save_slots() -> List[str]:
    if not SAVES_DIR.exists():
        return []
    return sorted([p.stem.replace("_", " ") for p in SAVES_DIR.glob("*.json")])


def load_save_slot(slot_label: str) -> bool:
    slug = slot_label.replace(" ", "_")
    target = SAVES_DIR / f"{slug}.json"
    if not target.exists():
        return False
    data = json.loads(target.read_text(encoding="utf-8"))
    apply_save_dict(data)
    save_status_to_disk()
    return True


def delete_save_slot(slot_label: str) -> None:
    slug = slot_label.replace(" ", "_")
    target = SAVES_DIR / f"{slug}.json"
    if target.exists():
        target.unlink()


def init_state() -> None:
    if "state_initialized" not in st.session_state:
        st.session_state.state_initialized = True
        st.session_state.resumed_from_save = False
        st.session_state.last_saved_at = ""
        st.session_state.last_loaded_save_hash = ""
        if AUTOSAVE_PATH.exists():
            try:
                saved_data = json.loads(AUTOSAVE_PATH.read_text(encoding="utf-8"))
                apply_save_dict(saved_data)
                st.session_state.resumed_from_save = True
            except Exception:
                pass

    if "world" not in st.session_state:
        st.session_state.world = copy.deepcopy(WORLD_DRAFT)
    if "player" not in st.session_state:
        st.session_state.player = copy.deepcopy(PLAYER_DRAFT)
    if "characters" not in st.session_state:
        st.session_state.characters = copy.deepcopy(DEFAULT_CHARACTERS)
    if "locations" not in st.session_state:
        st.session_state.locations = copy.deepcopy(LOCATIONS_DRAFT)
    if "current_location" not in st.session_state:
        st.session_state.current_location = "Kitagawa Mansion (Main Floor, Exterior & Backyard)"
    if "day_counter" not in st.session_state:
        st.session_state.day_counter = 1
    if "current_date" not in st.session_state:
        st.session_state.current_date = DEFAULT_START_DATE
    if "calendar_events" not in st.session_state:
        st.session_state.calendar_events = copy.deepcopy(DEFAULT_CALENDAR_EVENTS)
    if "time_label" not in st.session_state:
        st.session_state.time_label = WORLD_DRAFT["initial_time_label"]
    if "messages" not in st.session_state:
        st.session_state.messages = [
            {"role": "assistant", "content": WORLD_DRAFT["opening_blurb"]}
        ]
    if "last_audio_hash" not in st.session_state:
        st.session_state.last_audio_hash = ""
    if "pending_voice_text" not in st.session_state:
        st.session_state.pending_voice_text = ""
    if "voice_preview_box" not in st.session_state:
        st.session_state.voice_preview_box = ""
    if "clear_voice_box" not in st.session_state:
        st.session_state.clear_voice_box = False
    if "editing_msg_idx" not in st.session_state:
        st.session_state.editing_msg_idx = None
    if "trigger_regen" not in st.session_state:
        st.session_state.trigger_regen = False
    if "last_saved_at" not in st.session_state:
        st.session_state.last_saved_at = ""
    if "last_loaded_save_hash" not in st.session_state:
        st.session_state.last_loaded_save_hash = ""
    if "event_log" not in st.session_state:
        st.session_state.event_log = ["Day 1 (Mar 5, 2027): Lara arrived at Kitagawa Mansion — 2 weeks before Nami's Championship Game."]


# ============================================================================
# 6. STREAMLIT APP UI
# ============================================================================

def main() -> None:
    st.set_page_config(
        page_title="Kitagawa Household RPG",
        page_icon="🏠",
        layout="wide",
    )
    init_state()

    st.markdown(
        """
        <style>
        .stat-pill {
            padding: 0.45rem 0.75rem;
            border-radius: 8px;
            background: rgba(128, 128, 128, 0.12);
            border: 1px solid rgba(128, 128, 128, 0.25);
            font-size: 0.88rem;
            margin-bottom: 0.4rem;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    # ---------------- SIDEBAR: ENGINE, IMMERSION & HAZY TIME SKIPS ----------------
    with st.sidebar:
        st.title("⚙️ RPG Engine")
        st.caption("Base Model: Claude Sonnet 5.5 · Non-Romance · Proportional Physics")

        provider = st.selectbox(
            "AI Provider",
            [
                "Anthropic Claude (Default — Sonnet 5.5)",
                "OpenAI-Compatible (OpenRouter / OpenAI / Local)",
                "Google Gemini",
            ],
        )
        api_key = ""
        base_url = ""
        model_name = "claude-sonnet-5-5"

        if provider == "Anthropic Claude (Default — Sonnet 5.5)":
            api_key = st.text_input(
                "Anthropic API Key",
                value=get_secret("ANTHROPIC_API_KEY"),
                type="password",
            )
            model_name = st.text_input("Claude Model", value="claude-sonnet-5-5")
        elif provider == "OpenAI-Compatible (OpenRouter / OpenAI / Local)":
            api_key = st.text_input(
                "API Key (optional for local Ollama)",
                value=get_secret("OPENROUTER_API_KEY", get_secret("OPENAI_API_KEY")),
                type="password",
            )
            base_url = st.text_input(
                "Base URL (OpenRouter default or blank for OpenAI)",
                value="https://openrouter.ai/api/v1",
            )
            model_name = st.text_input("Model", value="anthropic/claude-sonnet-5.5")
        elif provider == "Google Gemini":
            api_key = st.text_input(
                "Gemini API Key",
                value=get_secret("GEMINI_API_KEY"),
                type="password",
            )
            model_name = st.text_input("Model", value="gemini-3.1-pro")

        temperature = st.slider("Creativity (Temperature)", 0.2, 1.0, 0.85, 0.05)

        st.divider()
        st.subheader("🎤 Voice-to-Text")
        stt_engine = st.selectbox(
            "Transcription Engine",
            [
                "Free Web Speech (No Extra Key)",
                "OpenAI Whisper (whisper-1)",
                "Google Gemini Audio (gemini-2.5-flash)",
            ],
        )
        stt_api_key = ""
        if stt_engine == "OpenAI Whisper (whisper-1)":
            stt_api_key = st.text_input(
                "OpenAI API Key (for Whisper)",
                value=get_secret("OPENAI_API_KEY"),
                type="password",
            )
        elif stt_engine == "Google Gemini Audio (gemini-2.5-flash)":
            stt_api_key = st.text_input(
                "Gemini API Key (for Voice)",
                value=get_secret("GEMINI_API_KEY"),
                type="password",
            )
        auto_send_voice = st.checkbox(
            "Skip review and auto-send voice immediately",
            value=False,
            help="Off by default so you can read and edit any misheard words before submitting.",
        )

        st.divider()
        st.subheader("📍 Scene Location")
        loc_names = list(st.session_state.locations.keys())
        cur_idx = loc_names.index(st.session_state.current_location) if st.session_state.current_location in loc_names else 0
        st.session_state.current_location = st.selectbox(
            "Current Location",
            loc_names,
            index=cur_idx,
        )

        st.divider()
        st.subheader("🔍 Physical Fixation")
        intensity = st.select_slider(
            "Descriptive Intensity",
            options=["Standard", "Intensive", "Hyper-Detailed"],
            value="Intensive",
        )
        allow_auto_hints = st.checkbox(
            "Allow AI gradual weight nudges per turn",
            value=True,
            help="Lets the AI append subtle (+/- 0.1 to 0.4 lb) shifts after notable meals or workouts.",
        )

        st.divider()
        st.subheader("🌫️ Hazy Time Skip")
        skip_preset = st.selectbox("Skip Span", list(HAZY_SKIP_PRESETS.keys()))
        routine_bias = st.selectbox("Routine / Household Drift", list(ROUTINE_BIAS_KCAL.keys()))
        skip_note = st.text_input(
            "Optional Focus (e.g. 'Nami learning to cook', 'Rainy stretch')",
            value="",
        )

        if st.button("Trigger Hazy Time Skip", use_container_width=True, type="primary"):
            low_d, high_d = HAZY_SKIP_PRESETS[skip_preset]
            days_passed = random.randint(low_d, high_d)
            prev_date = st.session_state.current_date
            st.session_state.day_counter += days_passed
            st.session_state.current_date = prev_date + timedelta(days=days_passed)
            st.session_state.time_label = format_time_label(
                st.session_state.current_date,
                st.session_state.day_counter,
                st.session_state.current_location,
                "Hazy Transition",
            )
            passed_events = [
                f"{ev_d.strftime('%b %d')} — {ev['title']} ({ev['category']})"
                for da, ev_d, ev in get_upcoming_events(prev_date, st.session_state.calendar_events, limit=12)
                if 0 < da <= days_passed
            ]

            bias_map = ROUTINE_BIAS_KCAL[routine_bias]
            drift_lines = []
            milestone_lines = []
            for cname, char in st.session_state.characters.items():
                _, note, m_notes = apply_weight_drift(char, days_passed, bias_map.get(cname, 0.0))
                tier = get_weight_tier(char)
                meas = get_current_measurements(char)
                drift_lines.append(
                    f"- {cname}: {note} [{tier['label']} | "
                    f"{meas['bust_in']:.1f}\" / {meas['waist_in']:.1f}\" / {meas['hips_in']:.1f}\"]"
                )
                milestone_lines.extend(m_notes)

            summary_block = "\n".join(drift_lines)
            st.session_state.event_log.append(
                f"Hazy Skip (+{days_passed} days, {routine_bias}): "
                + "; ".join(line.lstrip("- ") for line in drift_lines)
            )
            for m in milestone_lines:
                st.session_state.event_log.append(m)

            milestone_text = (
                "\nTriggered Milestones:\n" + "\n".join(f"- {m}" for m in milestone_lines)
                if milestone_lines
                else ""
            )

            passed_ev_text = (
                "\nCalendar Events Passed During Skip:\n"
                + "\n".join(f"- {pe}" for pe in passed_events)
                if passed_events
                else ""
            )
            skip_prompt = (
                f"[HAZY TIME SKIP TRIGGERED — roughly {days_passed} blurred days pass, "
                f"from {prev_date.strftime('%b %d, %Y')} to {st.session_state.current_date.strftime('%b %d, %Y')}]\n"
                f"Household Drift: {routine_bias}\n"
                f"Focus Note: {skip_note or 'Everyday routines, Lara cooking, kitchen practice, and quiet cohabitation.'}\n"
                f"Physical Shifts During Skip:\n{summary_block}{milestone_text}{passed_ev_text}\n\n"
                "Narrate this hazy, impressionistic time skip with intense attention to how each "
                "sister's body, bust/waist/hip proportions, primary fat-storage zones, posture, "
                "stamina, and clothing fit quietly and proportionally shifted across those blurred "
                "days (reflecting their eating habits, food quality, activity, and any triggered "
                "milestones), then drop Lara into a grounded present-tense scene."
            )
            st.session_state.messages.append({"role": "user", "content": skip_prompt})

            sys_prompt = build_system_prompt(
                st.session_state.world,
                st.session_state.player,
                st.session_state.characters,
                st.session_state.locations,
                st.session_state.current_location,
                st.session_state.current_date,
                st.session_state.calendar_events,
                intensity,
                st.session_state.time_label,
                allow_auto_hints,
            )
            with st.spinner("Weaving hazy time skip..."):
                reply = call_llm(
                    provider, api_key, model_name, base_url,
                    sys_prompt, st.session_state.messages, temperature
                )
                reply, _, _ = parse_and_apply_weight_hints(reply, st.session_state.characters)
            st.session_state.messages.append({"role": "assistant", "content": reply})
            save_status_to_disk()
            st.rerun()

        st.divider()
        st.subheader("💾 Save & Resume Status")
        if st.session_state.last_saved_at:
            status_prefix = "Resumed · " if st.session_state.get("resumed_from_save") else ""
            st.caption(f"✅ {status_prefix}Last saved: {st.session_state.last_saved_at}")
        else:
            st.caption("Auto-saves locally after every turn so you can pick up where you left off.")

        if st.button("💾 Save Current Status", use_container_width=True, type="primary"):
            ts = save_status_to_disk()
            st.success(f"Status saved ({ts})!")

        with st.expander("🗂️ Named Save Slots", expanded=False):
            slot_name = st.text_input(
                "Save Slot Name",
                placeholder="e.g., Before Championship Game",
                key="new_slot_name",
            )
            if st.button("Save to Slot", use_container_width=True) and slot_name.strip():
                ts = save_status_to_disk(slot_name=slot_name.strip())
                st.success(f"Saved slot '{slot_name.strip()}' ({ts})")
                st.rerun()

            slots = list_save_slots()
            if slots:
                chosen_slot = st.selectbox("Saved Slots", slots, key="chosen_save_slot")
                sl1, sl2 = st.columns(2)
                with sl1:
                    if st.button("Load Slot", use_container_width=True):
                        if load_save_slot(chosen_slot):
                            st.success(f"Loaded '{chosen_slot}'!")
                            st.rerun()
                with sl2:
                    if st.button("Delete Slot", use_container_width=True):
                        delete_save_slot(chosen_slot)
                        st.rerun()
            else:
                st.caption("No named slots yet.")

        save_payload = json.dumps(build_save_dict(), indent=2)
        st.download_button(
            "⬇️ Download Backup JSON",
            data=save_payload,
            file_name=f"kitagawa_day{st.session_state.day_counter}_save.json",
            mime="application/json",
            use_container_width=True,
            help="Portable backup file — recommended if playing on Streamlit Cloud.",
        )
        uploaded = st.file_uploader("⬆️ Load Backup JSON", type=["json"])
        if uploaded is not None:
            raw_save = uploaded.getvalue()
            save_hash = hashlib.sha256(raw_save).hexdigest()
            if save_hash != st.session_state.last_loaded_save_hash:
                try:
                    data = json.loads(raw_save.decode("utf-8"))
                    apply_save_dict(data)
                    st.session_state.last_loaded_save_hash = save_hash
                    save_status_to_disk()
                    st.success("Backup save loaded!")
                    st.rerun()
                except Exception as exc:
                    st.error(f"Could not read save file: {exc}")

        if st.button("Reset Playthrough", use_container_width=True):
            try:
                if AUTOSAVE_PATH.exists():
                    AUTOSAVE_PATH.unlink()
            except Exception:
                pass
            for key in [
                "state_initialized", "resumed_from_save", "world", "player", "characters",
                "locations", "current_location", "day_counter", "current_date",
                "calendar_events", "time_label", "messages", "event_log",
                "editing_msg_idx", "trigger_regen", "pending_voice_text",
                "voice_preview_box", "clear_voice_box", "last_audio_hash",
                "last_saved_at", "last_loaded_save_hash",
            ]:
                st.session_state.pop(key, None)
            st.rerun()

    # ---------------- MAIN HEADER & LIVE PHYSICAL STRIP ----------------
    st.title(st.session_state.world["title"])
    st.caption(
        f"🕰️ {st.session_state.time_label} · 📍 **{st.session_state.current_location}** · "
        f"Playing as **{st.session_state.player['name']}** (Age {st.session_state.player['age']})"
    )

    cols = st.columns(len(st.session_state.characters))
    for col, (cname, char) in zip(cols, st.session_state.characters.items()):
        tier = get_weight_tier(char)
        meas = get_current_measurements(char)
        energy = compute_energy_profile(char)
        delta_sign = "+" if tier["delta"] > 0 else ""
        badges = []
        if cname == "Fumiko" and char.has_experienced_weight_gain:
            badges.append("Secretly loves gaining")
        if cname == "Nami":
            if char.story_flags.get("secretly_learning_to_cook"):
                badges.append("Cooking arc")
            if char.story_flags.get("quit_basketball"):
                badges.append("Quit basketball")
        badge_html = f"<br><small>🏷️ {' · '.join(badges)}</small>" if badges else ""
        with col:
            st.markdown(
                f"<div class='stat-pill'><b>{cname}</b> ({char.height_str})<br>"
                f"{char.current_weight_lbs:.1f} lbs ({delta_sign}{tier['delta']:.1f}) · "
                f"<i>{tier['label']}</i><br>"
                f"<small>📏 B/W/H: {meas['bust_in']:.1f}\" / {meas['waist_in']:.1f}\" / {meas['hips_in']:.1f}\"</small><br>"
                f"<small>📈 Pace: {energy['weekly_lbs']:+.2f} lbs/wk ({energy['net_kcal']:+d} kcal/d)</small>"
                f"{badge_html}</div>",
                unsafe_allow_html=True,
            )

    tab_play, tab_weight, tab_calendar, tab_draft, tab_prompt = st.tabs(
        [
            "📖 Story & Play",
            "⚖️ Weight & Physical Tracker",
            "📅 Yearly Calendar & Seasons",
            "⚙️ Character & World Editor",
            "🧠 Live System Prompt",
        ]
    )

    # ---------------- TAB 1: STORY & PLAY ----------------
    with tab_play:
        for idx, msg in enumerate(st.session_state.messages):
            with st.chat_message(msg["role"]):
                if st.session_state.editing_msg_idx == idx:
                    edited_msg = st.text_area(
                        "Edit message text:",
                        value=msg["content"],
                        height=140,
                        key=f"edit_msg_area_{idx}",
                    )
                    if msg["role"] == "user":
                        ec1, ec2, ec3 = st.columns([1, 1.5, 1])
                        with ec1:
                            if st.button("💾 Save Edit", key=f"save_edit_{idx}", use_container_width=True):
                                st.session_state.messages[idx]["content"] = edited_msg.strip()
                                st.session_state.editing_msg_idx = None
                                save_status_to_disk()
                                st.rerun()
                        with ec2:
                            if st.button(
                                "🔄 Save & Regenerate",
                                key=f"regen_edit_{idx}",
                                type="primary",
                                use_container_width=True,
                            ):
                                st.session_state.messages[idx]["content"] = edited_msg.strip()
                                st.session_state.messages = st.session_state.messages[: idx + 1]
                                st.session_state.editing_msg_idx = None
                                st.session_state.trigger_regen = True
                                st.rerun()
                        with ec3:
                            if st.button("Cancel", key=f"cancel_edit_{idx}", use_container_width=True):
                                st.session_state.editing_msg_idx = None
                                st.rerun()
                    else:
                        ec1, ec2 = st.columns([1, 1])
                        with ec1:
                            if st.button("💾 Save Edit", key=f"save_edit_{idx}", type="primary", use_container_width=True):
                                st.session_state.messages[idx]["content"] = edited_msg.strip()
                                st.session_state.editing_msg_idx = None
                                save_status_to_disk()
                                st.rerun()
                        with ec2:
                            if st.button("Cancel", key=f"cancel_edit_{idx}", use_container_width=True):
                                st.session_state.editing_msg_idx = None
                                st.rerun()
                else:
                    st.markdown(msg["content"])
                    if st.button("✏️ Edit", key=f"start_edit_{idx}"):
                        st.session_state.editing_msg_idx = idx
                        st.rerun()

        typed_input = st.chat_input(f"What does {st.session_state.player['name']} do or say?")
        user_input = typed_input

        if st.session_state.clear_voice_box:
            st.session_state.pending_voice_text = ""
            st.session_state.voice_preview_box = ""
            st.session_state.clear_voice_box = False

        with st.expander(
            "🎤 Voice Input (Record → Review & Edit → Submit)",
            expanded=bool(st.session_state.pending_voice_text),
        ):
            audio_clip = st.audio_input(
                f"Speak what {st.session_state.player['name']} does or says",
                key="voice_recorder",
            )
            if audio_clip is not None:
                raw_bytes = audio_clip.getvalue()
                audio_hash = hashlib.sha256(raw_bytes).hexdigest()
                if audio_hash != st.session_state.last_audio_hash:
                    st.session_state.last_audio_hash = audio_hash
                    with st.spinner("Transcribing voice..."):
                        transcript, err = transcribe_audio(raw_bytes, stt_engine, stt_api_key)
                    if err:
                        st.warning(err)
                    elif transcript:
                        if auto_send_voice:
                            user_input = transcript
                        else:
                            st.session_state.pending_voice_text = transcript
                            st.session_state.voice_preview_box = transcript

            if st.session_state.pending_voice_text or st.session_state.voice_preview_box:
                edited_voice = st.text_area(
                    "Review & edit your transcribed text before submitting:",
                    key="voice_preview_box",
                    height=100,
                )
                vc1, vc2 = st.columns([2, 1])
                with vc1:
                    if st.button("✅ Submit Voice Action", type="primary", use_container_width=True):
                        if edited_voice.strip():
                            user_input = edited_voice.strip()
                        st.session_state.clear_voice_box = True
                with vc2:
                    if st.button("🗑️ Clear", use_container_width=True):
                        st.session_state.clear_voice_box = True
                        st.rerun()

        should_generate = False
        if user_input:
            st.session_state.messages.append({"role": "user", "content": user_input})
            should_generate = True
        elif st.session_state.trigger_regen:
            st.session_state.trigger_regen = False
            should_generate = True

        if should_generate:
            sys_prompt = build_system_prompt(
                st.session_state.world,
                st.session_state.player,
                st.session_state.characters,
                st.session_state.locations,
                st.session_state.current_location,
                st.session_state.current_date,
                st.session_state.calendar_events,
                intensity,
                st.session_state.time_label,
                allow_auto_hints,
            )
            with st.spinner("Generating scene..."):
                reply = call_llm(
                    provider, api_key, model_name, base_url,
                    sys_prompt, st.session_state.messages, temperature
                )
                cleaned_reply, nudges, milestones = parse_and_apply_weight_hints(
                    reply, st.session_state.characters
                )
                if nudges:
                    st.session_state.event_log.append("Organic shift: " + ", ".join(nudges))
                    cleaned_reply += f"\n\n*⚖️ Subtle physical shift recorded: {', '.join(nudges)}*"
                if milestones:
                    for m in milestones:
                        st.session_state.event_log.append(m)
                    cleaned_reply += "\n\n*✨ " + " | ".join(milestones) + "*"
            st.session_state.messages.append({"role": "assistant", "content": cleaned_reply})
            save_status_to_disk()
            st.rerun()

    # ---------------- TAB 2: WEIGHT & PHYSICAL TRACKER ----------------
    with tab_weight:
        st.subheader("Proportional Weight Gain, Loss & Measurement Engine")
        st.caption(
            "Weight gain and loss start slow and scale proportionally from each sister's "
            "metabolism, portion size, eating frequency, food quality, and physical activity "
            "(3,500 kcal ≈ 1 lb, updated day-by-day during hazy time skips)."
        )

        for cname, char in st.session_state.characters.items():
            tier = get_weight_tier(char)
            meas = get_current_measurements(char)
            energy = compute_energy_profile(char)
            delta_sign = "+" if tier["delta"] > 0 else ""
            with st.expander(
                f"{cname} — {char.current_weight_lbs:.1f} lbs ({delta_sign}{tier['delta']:.1f} lbs · "
                f"{tier['label']} · {energy['weekly_lbs']:+.2f} lbs/wk)",
                expanded=True,
            ):
                r1c1, r1c2, r1c3 = st.columns(3)
                with r1c1:
                    char.diet_trend = st.selectbox(
                        "Diet / Portion Size",
                        list(DIET_PORTION_MULTIPLIERS.keys()),
                        index=list(DIET_PORTION_MULTIPLIERS.keys()).index(char.diet_trend),
                        key=f"diet_{cname}",
                    )
                with r1c2:
                    char.eating_frequency = st.selectbox(
                        "Eating Frequency",
                        list(EATING_FREQUENCY_KCAL.keys()),
                        index=list(EATING_FREQUENCY_KCAL.keys()).index(char.eating_frequency),
                        key=f"freq_{cname}",
                    )
                with r1c3:
                    char.food_quality = st.selectbox(
                        "Typical Food Quality",
                        list(FOOD_QUALITY_FACTORS.keys()),
                        index=list(FOOD_QUALITY_FACTORS.keys()).index(char.food_quality),
                        key=f"qual_{cname}",
                    )

                r2c1, r2c2, r2c3 = st.columns(3)
                with r2c1:
                    char.activity_level = st.selectbox(
                        "Physical Activity",
                        list(ACTIVITY_MULTIPLIERS.keys()),
                        index=list(ACTIVITY_MULTIPLIERS.keys()).index(char.activity_level),
                        key=f"act_{cname}",
                    )
                with r2c2:
                    char.metabolism_factor = st.slider(
                        "Metabolism Factor",
                        0.70, 1.35, float(char.metabolism_factor), 0.01,
                        key=f"meta_{cname}",
                    )
                with r2c3:
                    manual_w = st.number_input(
                        "Current Weight (lbs)",
                        min_value=75.0,
                        max_value=320.0,
                        value=float(char.current_weight_lbs),
                        step=0.5,
                        key=f"weight_{cname}",
                    )
                    if round(manual_w, 1) != char.current_weight_lbs:
                        char.current_weight_lbs = round(manual_w, 1)
                        new_ms = sync_character_milestones(char)
                        for m in new_ms:
                            st.session_state.event_log.append(m)

                energy = compute_energy_profile(char)
                meas = get_current_measurements(char)

                e1, e2, e3, e4 = st.columns(4)
                e1.metric("Daily Burn (TDEE)", f"{energy['tdee']} kcal")
                e2.metric("Est. Daily Intake", f"{energy['intake']} kcal")
                e3.metric("Net Balance", f"{energy['net_kcal']:+d} kcal/d")
                e4.metric("Projected Pace", f"{energy['weekly_lbs']:+.2f} lbs/wk")

                m1, m2, m3 = st.columns(3)
                m1.metric("Live Bust", f"{meas['bust_in']:.1f}\"", f"{meas['bust_delta']:+.1f}\" vs baseline")
                m2.metric("Live Waist / Belly", f"{meas['waist_in']:.1f}\"", f"{meas['waist_delta']:+.1f}\" vs baseline")
                m3.metric("Live Hips", f"{meas['hips_in']:.1f}\"", f"{meas['hips_delta']:+.1f}\" vs baseline")

                st.caption(f"**Fat-Storage Profile:** {char.fat_distribution_profile}")

                if cname == "Fumiko":
                    char.has_experienced_weight_gain = st.checkbox(
                        "Experienced weight gain for the first time (secretly loves it; only talks with Lara)",
                        value=char.has_experienced_weight_gain,
                        key="fumiko_wg_milestone",
                    )
                elif cname == "Nami":
                    f1, f2 = st.columns(2)
                    with f1:
                        char.story_flags["secretly_learning_to_cook"] = st.checkbox(
                            "Secretly learning to cook",
                            value=char.story_flags.get("secretly_learning_to_cook", True),
                            key="nami_cook_flag",
                        )
                    with f2:
                        prev_quit = char.story_flags.get("quit_basketball", False)
                        new_quit = st.checkbox(
                            "Decided to quit basketball (drops activity level)",
                            value=prev_quit,
                            key="nami_quit_bball_flag",
                        )
                        if new_quit != prev_quit:
                            char.story_flags["quit_basketball"] = new_quit
                            if new_quit:
                                char.activity_level = "Sedentary (Desk / Floor)"
                                st.session_state.event_log.append(
                                    "Story Branch: Nami quit basketball (activity shifted to Sedentary)."
                                )
                            else:
                                char.activity_level = "Intense Training (Daily Sports)"

                st.info(f"**Active AI Physical Cues:** {tier['description']}")

        st.subheader("Recent Physical & Time-Skip Log")
        for entry in reversed(st.session_state.event_log[-10:]):
            st.markdown(f"- {entry}")

    # ---------------- TAB 3: YEARLY CALENDAR & SEASONS ----------------
    with tab_calendar:
        st.subheader("Yearly College Calendar — Basketball, Piano & US Math Competitions")
        seasons = get_season_status(st.session_state.current_date, st.session_state.characters)

        s1, s2, s3, s4 = st.columns(4)
        s1.metric("Current Date", st.session_state.current_date.strftime("%b %d, %Y"))
        s2.metric("Academic Term", seasons["academic_term"].split(" (")[0])
        s3.metric("Nami · Basketball", seasons["nami_basketball"])
        s4.metric("Fumiko / Yua", "Active Schedule")

        st.markdown(
            f"- **🏀 Nami's Basketball Season:** {seasons['nami_basketball']}\n"
            f"- **🎹 Fumiko's Piano Schedule:** {seasons['fumiko_piano']}\n"
            f"- **📐 Yua's US Math Competitions:** {seasons['yua_math']}"
        )

        st.markdown("#### Advance Calendar Date (Applies Proportional Daily Drift)")
        adv1, adv2, adv3, adv4 = st.columns(4)
        advance_days = 0
        with adv1:
            if st.button("+1 Day", use_container_width=True):
                advance_days = 1
        with adv2:
            if st.button("+3 Days", use_container_width=True):
                advance_days = 3
        with adv3:
            if st.button("+7 Days (1 Week)", use_container_width=True):
                advance_days = 7
        with adv4:
            next_ev_list = get_upcoming_events(st.session_state.current_date, st.session_state.calendar_events, limit=1)
            next_da = next_ev_list[0][0] if next_ev_list and next_ev_list[0][0] > 0 else 7
            if st.button(f"Jump to Next Event (+{next_da}d)", use_container_width=True):
                advance_days = next_da

        if advance_days > 0:
            st.session_state.day_counter += advance_days
            st.session_state.current_date += timedelta(days=advance_days)
            st.session_state.time_label = format_time_label(
                st.session_state.current_date,
                st.session_state.day_counter,
                st.session_state.current_location,
            )
            for cname, char in st.session_state.characters.items():
                _, note, m_notes = apply_weight_drift(char, advance_days, 0.0)
                for m in m_notes:
                    st.session_state.event_log.append(m)
            st.session_state.event_log.append(
                f"Calendar advanced +{advance_days}d to {st.session_state.current_date.strftime('%b %d, %Y')}."
            )
            save_status_to_disk()
            st.rerun()

        st.markdown("#### Upcoming Events (Chronological from Current Date)")
        cat_filter = st.multiselect(
            "Filter Categories",
            ["Nami · Basketball", "Fumiko · Piano", "Yua · US Math", "Household · Seasonal"],
            default=["Nami · Basketball", "Fumiko · Piano", "Yua · US Math", "Household · Seasonal"],
        )
        filtered_events = [e for e in st.session_state.calendar_events if e["category"] in cat_filter]
        ordered = get_upcoming_events(st.session_state.current_date, filtered_events, limit=len(filtered_events))
        for da, ev_d, ev in ordered:
            badge = "TODAY" if da == 0 else f"in {da} days"
            st.markdown(
                f"- **{ev_d.strftime('%b %d, %Y')}** (*{badge}*) — **[{ev['category']}] {ev['title']}**: {ev['details']}"
            )

        with st.expander("➕ Add Custom Calendar Event", expanded=False):
            ce1, ce2, ce3 = st.columns([1, 1, 2])
            with ce1:
                new_m = st.number_input("Month", 1, 12, st.session_state.current_date.month)
            with ce2:
                new_d = st.number_input("Day", 1, 31, st.session_state.current_date.day)
            with ce3:
                new_cat = st.selectbox(
                    "Category",
                    ["Nami · Basketball", "Fumiko · Piano", "Yua · US Math", "Household · Seasonal"],
                )
            new_title = st.text_input("Event Title", placeholder="e.g., Away Game at Pacific State")
            new_details = st.text_input("Short Details", placeholder="e.g., Weekend tournament travel.")
            if st.button("Add Event to Yearly Calendar") and new_title.strip():
                st.session_state.calendar_events.append(
                    {
                        "month": int(new_m),
                        "day": int(new_d),
                        "category": new_cat,
                        "title": new_title.strip(),
                        "details": new_details.strip() or "Custom scheduled event.",
                    }
                )
                st.success(f"Added '{new_title.strip()}' to calendar!")
                st.rerun()

    # ---------------- TAB 4: CHARACTER & WORLD EDITOR ----------------
    with tab_draft:
        st.subheader("Character, Player & World Settings")
        st.caption("Edit anything here on the fly — changes apply to the very next AI turn.")

        with st.expander("Player Character: Lara", expanded=True):
            p1, p2 = st.columns([3, 1])
            with p1:
                st.session_state.player["name"] = st.text_input(
                    "Player Name", value=st.session_state.player["name"]
                )
            with p2:
                st.session_state.player["age"] = st.number_input(
                    "Age", 18, 99, int(st.session_state.player["age"])
                )
            st.session_state.player["appearance_and_metabolism"] = st.text_area(
                "Lara's Appearance & Permanent High Metabolism",
                value=st.session_state.player.get(
                    "appearance_and_metabolism", PLAYER_DRAFT["appearance_and_metabolism"]
                ),
                height=75,
            )
            st.session_state.player["cooking_style"] = st.text_area(
                "Lara's Always-Cooking Habit & Unnoticeable High-Calorie Ingredients",
                value=st.session_state.player.get(
                    "cooking_style", PLAYER_DRAFT["cooking_style"]
                ),
                height=95,
            )
            st.session_state.player["personality"] = st.text_area(
                "Lara's Personality",
                value=st.session_state.player["personality"],
                height=75,
            )
            st.session_state.player["backstory"] = st.text_area(
                "Lara's Backstory",
                value=st.session_state.player["backstory"],
                height=95,
            )
            st.session_state.player["secret_rule"] = st.text_area(
                "Unspoken Cousin Secret Rule",
                value=st.session_state.player["secret_rule"],
                height=85,
            )

        st.session_state.world["tone_rules"] = st.text_area(
            "World & Non-Romance Tone Rules",
            value=st.session_state.world["tone_rules"],
            height=90,
        )
        st.session_state.time_label = st.text_input(
            "Current In-Game Time Label",
            value=st.session_state.time_label,
        )

        for cname, char in st.session_state.characters.items():
            with st.expander(f"Character Settings: {cname}", expanded=False):
                b1, b2, b3 = st.columns(3)
                with b1:
                    char.baseline_bust_in = st.number_input(
                        "Baseline Bust (in)", 26.0, 60.0, float(char.baseline_bust_in), 0.5,
                        key=f"bbust_{cname}",
                    )
                    char.dist_bust_per_lb = st.slider(
                        "Bust gain/loss (in per lb)", 0.02, 0.25, float(char.dist_bust_per_lb), 0.01,
                        key=f"dbust_{cname}",
                    )
                with b2:
                    char.baseline_waist_in = st.number_input(
                        "Baseline Waist / Belly (in)", 19.0, 60.0, float(char.baseline_waist_in), 0.5,
                        key=f"bwaist_{cname}",
                    )
                    char.dist_waist_per_lb = st.slider(
                        "Waist/Belly gain/loss (in per lb)", 0.02, 0.25, float(char.dist_waist_per_lb), 0.01,
                        key=f"dwaist_{cname}",
                    )
                with b3:
                    char.baseline_hips_in = st.number_input(
                        "Baseline Hips (in)", 28.0, 70.0, float(char.baseline_hips_in), 0.5,
                        key=f"bhips_{cname}",
                    )
                    char.dist_hips_per_lb = st.slider(
                        "Hips gain/loss (in per lb)", 0.02, 0.25, float(char.dist_hips_per_lb), 0.01,
                        key=f"dhips_{cname}",
                    )
                char.fat_distribution_profile = st.text_area(
                    "Fat-Storage Distribution Profile (Where she builds weight most)",
                    value=char.fat_distribution_profile,
                    key=f"fatdist_{cname}",
                )
                char.physical_anchors = st.text_area(
                    "Physical Anchors (AI Fixation Targets)",
                    value=char.physical_anchors,
                    key=f"phys_{cname}",
                )
                char.wardrobe_notes = st.text_area(
                    "Wardrobe & Fit Notes",
                    value=char.wardrobe_notes,
                    key=f"ward_{cname}",
                )
                char.weight_gain_behavior = st.text_area(
                    "Weight-Gain Behavior & Reactions",
                    value=char.weight_gain_behavior,
                    key=f"wgb_{cname}",
                )
                char.draft_personality = st.text_area(
                    "Personality",
                    value=char.draft_personality,
                    key=f"pers_{cname}",
                )
                char.draft_dynamic = st.text_area(
                    "Household Dynamic",
                    value=char.draft_dynamic,
                    key=f"dyn_{cname}",
                )
                char.craft_and_habits = st.text_area(
                    "Craft & Daily Habits",
                    value=char.craft_and_habits,
                    key=f"hab_{cname}",
                )

        st.subheader("Locations & Room Descriptions")
        for loc_name in list(st.session_state.locations.keys()):
            with st.expander(f"Edit Location: {loc_name}", expanded=False):
                st.session_state.locations[loc_name] = st.text_area(
                    f"{loc_name} Description",
                    value=st.session_state.locations[loc_name],
                    height=140,
                    key=f"loc_{loc_name}",
                )

    # ---------------- TAB 5: LIVE SYSTEM PROMPT INSPECTOR ----------------
    with tab_prompt:
        st.subheader("Live Prompt Sent to the AI")
        st.caption("Useful while developing in VS Code to verify physical fixation and non-romance guardrails.")
        live_prompt = build_system_prompt(
            st.session_state.world,
            st.session_state.player,
            st.session_state.characters,
            st.session_state.locations,
            st.session_state.current_location,
            st.session_state.current_date,
            st.session_state.calendar_events,
            intensity,
            st.session_state.time_label,
            allow_auto_hints,
        )
        st.code(live_prompt, language="markdown")


if __name__ == "__main__":
    main()
