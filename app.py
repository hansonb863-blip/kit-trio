"""
Kitagawa Household RPG — Enhanced Descriptive & Biometric Weight-Tracking Edition
=================================================================================
Run in VS Code terminal:
    pip install -r requirements.txt
    streamlit run app.py

Features:
- Default base AI model: Claude Sonnet 5.5 (Anthropic SDK, plus OpenRouter/OpenAI,
  and Google Gemini live API modes)
- Player Character Backstory: Lara (19), world-class culinary graduate & secret cousin
- Deep Anatomical, Kinesthetic & Garment-Physics Narrative Engine:
    * Dynamic per-character physical synthesis (face/jawline, collarbones, bust, resting
      waist vs. post-meal belly swell, hips, thighs, upper arms, posture, gait, seated spread)
    * Garment-by-garment wardrobe strain & drape simulation computed from live inch deltas
    * Side-by-side sister contrast matrix on every multi-character turn
- High-Precision Biometric Weight & Weight-Gain Tracking Engine:
    * 0.01-lb internal precision (prevents rounding loss on +1 day advances & subtle meals)
    * Calorie bank & metabolic TDEE simulator (Mifflin-St Jeor BMR x metabolism x activity)
    * Immediate stomach fullness / post-meal belly distension vs. permanent adipose gain
    * 6-zone live measurements (Bust, Resting Waist, Post-Meal Belly, Hips, Thighs, Upper Arms)
      + dynamic BMI & estimated Body Fat %
    * 11 granular weight tiers (-14+ lbs up to +55+ lbs) & 5-stage progressive character milestones
    * Longitudinal day-by-day weight & measurement history charts + rolling 7d/30d velocity
    * Structured AI scene tracker ([PHYSICAL_TRACKER: ...]) + manual Quick-Feed / Workout logger
- Hazy time-skip generator (impressionistic montage transitions + day-by-day metabolic drift)
- Intra-day Time-of-Day progression (Morning -> Midday -> Afternoon -> Evening -> Late Night -> Next Day)
- Strictly non-romance, platonic cohabitation / slice-of-life framing
- Built-in Voice-to-Text microphone input (SpeechRecognition, OpenAI Whisper, or Gemini Audio)
- GitHub & Streamlit Community Cloud ready (auto-reads st.secrets & environment variables)
- Live in-app Character & World Editor, Yearly College Calendar, and backward-compatible JSON Save/Load
"""

from __future__ import annotations

import copy
import hashlib
import io
import json
import math
import os
import random
import re
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import streamlit as st


# ============================================================================
# 1. CORE WORLD, PLAYER, LOCATION & CHARACTER CONFIGURATION
# ============================================================================

TIME_OF_DAY_SLOTS: List[str] = [
    "Morning (8:00 AM)",
    "Midday (12:30 PM)",
    "Afternoon (4:10 PM)",
    "Evening (7:30 PM)",
    "Late Night (11:15 PM)",
]

WORLD_DRAFT = {
    "title": "Kitagawa Household — Slice-of-Life RPG",
    "setting_name": "Kitagawa Mansion",
    "school_name": "Saika College (Private College)",
    "tone_rules": (
        "Strictly NON-ROMANCE. Grounded, atmospheric, slice-of-life cohabitation drama. "
        "No crushes, no romantic tension, no flirtation, no love-triangle jealousy. "
        "Focus on daily routines, territorial friction, household upkeep, world-class cooking, "
        "sensory food & physical realism, craft obsession, and three estranged sisters gradually "
        "relearning how to share a roof while their bodies and habits respond to Lara's kitchen."
    ),
    "initial_time_label": "Day 1 · Fri, Mar 05, 2027 · Afternoon (4:10 PM) · Kitagawa Mansion (Main Floor, Exterior & Backyard)",
    "opening_blurb": (
        "[Day 1 | Friday, Mar 5, 2027 ❀ 4:10 PM ❀ Kitagawa Mansion]\n\n"
        "The wrought-iron gates stand ajar when your cab pulls away — as if someone knew you were "
        "coming today and still couldn't be bothered to walk down the stone path to greet you. "
        "You stand on the portico of the Kitagawa estate with your luggage resting beside your heels "
        "and knock against the tall oak door. Silence answers. You knock a second time, sharper, "
        "letting the brass knocker echo indoors. Still nothing.\n\n"
        "Reaching into your coat pocket, you pull out the heavy silver key their father mailed you "
        "alongside a brisk, businesslike letter outlining your duties. The key slides cleanly into "
        "the cylinder and turns with a solid metallic click.\n\n"
        "Inside, the entryway opens under a soaring vaulted ceiling, afternoon sun slanting across "
        "wide-plank hardwood and a sweeping second-floor staircase. Architecturally, the mansion is "
        "stunning; domestically, it looks abandoned to chaos. Mismatched sneakers, loafers, and fuzzy "
        "pink trainers lie kicked off in every direction by the threshold. A crumpled lavender hoodie "
        "hangs half-slipped from the banister rail, and the cool air carries the flat, salty ghost of "
        "microwaved convenience-store bento trays.\n\n"
        "Leaving your bags neatly tucked beside the foyer bench, you step deeper into the open-plan "
        "living room. Floor-to-ceiling glass frames a manicured garden and koi pond outside, pouring "
        "amber light over two deep designer sofas — one buried beneath a knotted fleece throw, crumpled "
        "foil candy wrappers, and a dented energy-drink can. Beyond the six-seat dining table — its "
        "lacquered surface dusty from disuse — the marble-countered chef's kitchen sits buried under "
        "rinsed-and-forgotten mugs, crinkling plastic bags, and a double-door refrigerator humming over "
        "whatever prepackaged meals keep the three sisters alive.\n\n"
        "You pause near the edge of the kitchen island, already cataloging burners, stockpots, and "
        "pantry space, when a bathroom door down the side corridor bangs open. A cloud of warm, "
        "soap-scented steam rolls into the hallway.\n\n"
        "Out steps a compact, fiercely toned girl — barely 5'4\", all taut athletic muscle, springy "
        "runner's calves, and sharply cut shoulders — with damp electric-orange hair sticking to the "
        "nape of her neck and a white bath towel knotted tightly above her trim chest, exposing a "
        "flat, tightly defined midsection still flushed from hot water. She is mid-yawn, one hand "
        "scrubbing the back of her scalp, when her sharp golden eyes snap onto you.\n\n"
        "Every muscle in her compact frame locks taut.\n\n"
        "\"WHAT THE — WHO ARE YOU?! INTRUDER! THERE'S AN INTRUDER IN THE HOUSE!\""
    ),
}

PLAYER_DRAFT = {
    "name": "Lara",
    "age": 19,
    "appearance_and_metabolism": (
        "Beautiful 19-year-old brunette (~5'6\", ~116 lbs) with warm expressive eyes, glossy chestnut "
        "hair often clipped or tied back while cooking, a lithe, graceful waist, and a permanently "
        "sky-high metabolism that never slows down. No matter how frequently she taste-tests cream "
        "reductions, snacks on warm pastries, or eats full plates of her own ultra-rich cooking, she "
        "remains effortlessly slim — creating a striking visual contrast whenever the triplets begin "
        "softening and filling out around her."
    ),
    "cooking_style": (
        "Loves to cook and is practically always in motion at the stove or marble island — simmering "
        "velvety stocks, laminating pastry dough, mounting sauces, or baking late-night treats. Her "
        "signature culinary habit is seamlessly folding immense, hidden caloric density (cultured "
        "butter emulsions, double heavy cream, confit oils, mascarpone, nut pralines, rich yolks, "
        "glazed reductions) into every dish in a way that is completely imperceptible on the palate. "
        "Because her prestigious culinary training balances acidity, aromatics, and texture to "
        "perfection, even an 1,100-calorie bowl or pastry tastes bright, light, and dangerously easy "
        "to finish — leaving the eater pleasantly heavy and full before they realize how much they ate."
    ),
    "personality": (
        "Bubbly, warm, attentive, non-confrontational, and disarmingly innocent. She absorbs "
        "territorial hostility with a cheerful smile, never lectures anyone about nutrition or second "
        "helpings, and genuinely delights in watching people clean their plates."
    ),
    "backstory": (
        "Lara (19) is secretly Fumiko, Nami, and Yua's cousin — though none of them have ever met "
        "her before. Having trained under world-renowned chefs and graduated from an elite culinary "
        "conservatory, she was hired by their father to live at the Kitagawa Mansion, restore order "
        "to the house, and cook full-time for the 18-year-old triplets — arriving Friday, March 5, "
        "2027, exactly two weeks before Nami's collegiate basketball championship game."
    ),
    "secret_rule": (
        "STRICT KNOWLEDGE BOUNDARY: Because Lara is so bubbly, unassuming, and innocent, it never "
        "crosses her mind to mention being their cousin — she never brings it up, and none of the "
        "sisters ever find out. The triplets treat her strictly as a mysteriously gifted live-in "
        "cook/housekeeper hired by their father."
    ),
}


LOCATIONS_DRAFT: Dict[str, str] = {
    "Kitagawa Mansion (Main Floor, Exterior & Backyard)": (
        "An expansive modern Japanese estate set behind iron gates on a private lot with a "
        "manicured garden, stone paths, trimmed hedges, and a wooden deck overlooking a small "
        "koi pond. The exterior is pristine — maintained by hired landscapers — but the interior "
        "starts out neglected by three sisters who have no idea how to run a home: dishes stacked "
        "in the sink, convenience-store wrappers on marble counters, laundry draped over furniture, "
        "and a refrigerator filled with prepackaged trays. As Lara takes over, the main floor "
        "transforms into an aromatic, lived-in haven perpetually scented with browned butter, "
        "simmering broth, and fresh baking. Open-plan layout: vaulted-ceiling living room with "
        "floor-to-ceiling garden windows and deep sofas; six-seat formal dining table; marble-island "
        "chef's kitchen with breakfast bar; spacious main-floor soaking-tub bathroom; and a quiet "
        "backyard patio and koi deck."
    ),
    "Lara's Room": (
        "The smallest ground-floor guest bedroom near the hallway bath: tidy wooden desk, neatly "
        "made single bed, small closet, and stacks of handwritten recipe notebooks stained lightly "
        "with vanilla and butter. Always immaculate."
    ),
    "Fumiko's Room": (
        "The largest upstairs suite, dim behind heavy drapes. A polished grand upright piano "
        "dominates one wall amid tall stacks of classical scores, cushioned by an adjustable leather "
        "piano bench that quietly registers every shift in her posture and seated hip width. Neatly "
        "made bed, full-length standing mirror beside a precision garment rack holding tailored "
        "dark-red blazers, crisp white button-downs, and formal floor-length recital gowns. A childhood "
        "photo of all three sisters rests face-down on the nightstand."
    ),
    "Nami's Room": (
        "An upstairs explosion of varsity clutter: high-top sneakers, knee braces, athletic tape, "
        "basketballs, and tangled bedsheets. Hidden behind team jackets in the back of her closet "
        "sits a secret stash of cute pastel hair clips and a dog-eared beginner's culinary technique "
        "notebook. A full-length closet mirror faces her bed, catching her reflection whenever she "
        "changes out of practice gear."
    ),
    "Yua's Room": (
        "Looks lived-in sideways: a deep floor-and-mattress nest of blankets, hoodie sleeves, and a "
        "plush cat pillow. Desk and carpet are scattered with competition proof sheets, chalky candy "
        "boxes, pastry crumbs, and trophies used as paperweights. Closet holds rows of pastel "
        "oversized hoodies that serve as her personal gauge of how soft she is getting."
    ),
    "Saika College": (
        "Prestigious private university campus where all three 18-year-old Kitagawa triplets sit at "
        "the top of the social and competitive hierarchy: Conservatory Concert Hall & soundproof "
        "piano rooms (Fumiko), NCAA-style Varsity Arena & training courts (Nami), and sunlit "
        "Mathematics Olympiad seminar halls (Yua). Sharp-eyed peers and coaches notice physical "
        "changes even when the sisters pretend nothing has shifted."
    ),
    "Cherry Blossom Festival": (
        "Annual lantern-lit night festival in the central city park: drifting pink sakura petals, "
        "sizzling street-food stalls (yakitori, buttered potatoes, takoyaki, candied apples, taiyaki, "
        "cotton candy), ring-toss booths, and quiet streamside benches steeped in childhood nostalgia."
    ),
}


@dataclass
class CharacterDraft:
    """Comprehensive biometric & narrative character record (backward-compatible with older saves)."""
    name: str
    age: int
    height_str: str
    height_cm: int
    baseline_weight_lbs: float
    current_weight_lbs: float
    # Baseline body measurements in inches + baseline body fat %
    baseline_bust_in: float
    baseline_waist_in: float
    baseline_hips_in: float
    # Inches gained/lost per 1 lb of net weight delta (character-specific adipose distribution)
    dist_bust_per_lb: float
    dist_waist_per_lb: float
    dist_hips_per_lb: float
    # Narrative description of where this character stores fat most noticeably
    fat_distribution_profile: str
    # Proportional Weight Gain / Loss Lifestyle Factors
    diet_trend: str               # Portion / appetite level
    eating_frequency: str         # How often they eat per day
    food_quality: str             # Typical diet composition (healthy -> Lara's stealth-rich cooking)
    activity_level: str           # Current daily physical output
    baseline_activity_level: str  # Starting activity anchor (quitting sports creates a true calorie surplus)
    metabolism_factor: float      # >1.0 faster burn, <1.0 slower burn / easier fat storage
    # Narrative & Physical Anchors
    physical_anchors: str
    wardrobe_notes: str
    draft_personality: str
    draft_dynamic: str
    craft_and_habits: str
    weight_gain_behavior: str = ""
    has_experienced_weight_gain: bool = False
    story_flags: Dict[str, bool] = field(default_factory=dict)
    # --- Enhanced Biometric & Longitudinal Tracking Fields (defaults keep old saves working) ---
    baseline_thigh_in: float = 20.5
    baseline_arm_in: float = 9.8
    dist_thigh_per_lb: float = 0.11
    dist_arm_per_lb: float = 0.05
    baseline_body_fat_pct: float = 20.0
    # Immediate stomach fullness (0 = empty, 35 = satisfied, 75 = full, 100+ = stuffed/distended)
    current_fullness_pct: float = 25.0
    # Unburned calorie bank accumulated between full-day drifts (3,500 kcal = 1.00 lb)
    pending_surplus_kcal: float = 0.0
    cumulative_net_kcal: float = 0.0
    peak_weight_lbs: float = 0.0
    lowest_weight_lbs: float = 0.0
    unlocked_milestones: List[str] = field(default_factory=list)
    weight_history: List[Dict[str, Any]] = field(default_factory=list)
    meal_log: List[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        if self.peak_weight_lbs <= 0:
            self.peak_weight_lbs = max(self.baseline_weight_lbs, self.current_weight_lbs)
        else:
            self.peak_weight_lbs = max(self.peak_weight_lbs, self.current_weight_lbs)
        if self.lowest_weight_lbs <= 0:
            self.lowest_weight_lbs = min(self.baseline_weight_lbs, self.current_weight_lbs)
        else:
            self.lowest_weight_lbs = min(self.lowest_weight_lbs, self.current_weight_lbs)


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
        dist_hips_per_lb=0.16,
        baseline_thigh_in=20.5,
        baseline_arm_in=9.8,
        dist_thigh_per_lb=0.12,
        dist_arm_per_lb=0.045,
        baseline_body_fat_pct=19.2,
        current_fullness_pct=15.0,
        fat_distribution_profile=(
            "Primary storage: Pear / bottom-heavy classical-pianist distribution — hips, outer & "
            "inner thighs, glutes, and lower belly below the navel. Because of her statuesque 5'11\" "
            "frame, the first few pounds disguise themselves gracefully until her flat lower abdomen "
            "develops a warm rounded curve, her hips and thighs spread noticeably wider across her "
            "leather piano bench, and a subtle softness dulls the aristocratic sharpness of her jawline "
            "and collarbones while her upper shoulders remain comparatively poised."
        ),
        diet_trend="Light / Deficit",
        eating_frequency="1–2 meals (Often Skips)",
        food_quality="Mixed / Everyday Home-Cooked",
        activity_level="Light (Daily Walking)",
        baseline_activity_level="Light (Daily Walking)",
        metabolism_factor=1.05,
        physical_anchors=(
            "Statuesque, long-limbed, initially slender androgynous build at 5'11\" (180 cm) — towering "
            "seven inches over Nami and six over Yua. Waist-length, liquid silver-white hair cascading "
            "down her spine (often swept over one shoulder or pinned loosely at the piano), piercing "
            "ice-blue eyes, sculpted cheekbones, aristocratic posture, and long, expressive pianist "
            "fingers. Habitually stands upright with one hand resting against her hip."
        ),
        wardrobe_notes=(
            "Campus (Saika College): tailored dark-red conservatory blazer over a crisp darted white "
            "button-down dress shirt, high-waisted slim charcoal slacks or structured pleated skirt, "
            "polished leather loafers, and fitted recital gowns. Home: long knit cardigans, oversized "
            "cashmere sweaters, and tapered lounge joggers."
        ),
        draft_personality=(
            "Regal, commanding, exacting at the keyboard, and glacially composed at home. Starts as an "
            "aloof, picky eater irritated by interruptions to her practice — yet once she experiences "
            "gaining weight for the first time, a quiet switch flips: she discovers she genuinely LOVES "
            "the heavy, warm fullness and softening of her body. She fiercely conceals this from Nami, "
            "Yua, and peers behind untouchable poise, letting only subtle, guarded hints slip in "
            "private moments with Lara. Strictly platonic."
        ),
        draft_dynamic=(
            "Initially treats Lara like a temporary hired nuisance (unaware they are cousins) and "
            "keeps icy distance from her sisters. Once Lara's stealth-rich cooking puts the first real "
            "softness onto her tall frame, Fumiko begins lingering near the dining table for seconds "
            "and late-night dessert plates while pretending it is merely 'fuel for concerto practice.'"
        ),
        craft_and_habits=(
            "Classical piano virtuoso spending 4–6 hours daily seated at the upright piano in her suite "
            "or conservatory practice rooms — a largely sedentary upper-body craft that lets surplus "
            "calories settle effortlessly into her hips, thighs, and lower belly."
        ),
        weight_gain_behavior=(
            "Before +2.5 lbs: dismissive of food, eats small portions out of obligation. "
            "After +2.5 lbs: secretly enamored with gaining weight — savors the taut post-meal "
            "pressure of a snug waistband against her softening lower stomach, checks her fuller hip "
            "curve in her bedroom mirror when the door is locked, quietly accepts generous portions "
            "from Lara, and offers dry, understated confessions of enjoying the extra softness only "
            "when completely alone with Lara."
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
        dist_waist_per_lb=0.175,
        dist_hips_per_lb=0.15,
        baseline_thigh_in=20.2,
        baseline_arm_in=10.0,
        dist_thigh_per_lb=0.13,
        dist_arm_per_lb=0.055,
        baseline_body_fat_pct=16.5,
        current_fullness_pct=30.0,
        fat_distribution_profile=(
            "Primary storage: Compact athletic-to-soft midsection & thick-thigh distribution. On her "
            "short 5'4\" frame, every single pound has high visual impact: surplus calories immediately "
            "lay a warm, pinchable cushion directly over her once-cut abdominal muscles, push a soft "
            "muffin-top swell above tight athletic waistbands, thicken her muscular quads and glutes "
            "until her inner thighs brush constantly, and round out her cheeks and upper arms."
        ),
        diet_trend="Balanced / Maintenance",
        eating_frequency="3 regular meals",
        food_quality="Mixed / Everyday Home-Cooked",
        activity_level="Intense Training (Daily Sports)",
        baseline_activity_level="Intense Training (Daily Sports)",
        metabolism_factor=1.15,
        physical_anchors=(
            "Compact, explosive 5'4\" (163 cm) point-guard build — initially lean and tightly muscled "
            "with cut shoulders, springy runner's calves, and visible ab definition. Electric-orange "
            "shoulder-length hair tied in a spiky high ponytail, fierce golden eyes, expressive brows, "
            "and a restless, forward-leaning stance."
        ),
        wardrobe_notes=(
            "Campus (Saika College): fitted Saika varsity warm-up zip jacket, snug ribbed athletic "
            "tees or crop tanks, high-waisted denim shorts or tapered team joggers, high-top sneakers. "
            "Home: elastic-waist basketball shorts, sleeveless compression tanks, and oversized team hoodies."
        ),
        draft_personality=(
            "Fiery, loud, defensive, hyper-competitive varsity captain terrified of losing her edge — "
            "yet secretly enchanted by Lara's culinary artistry. Soon after Lara arrives, Nami develops "
            "a hidden passion for cooking, sneaking into the kitchen to practice sauces and pastries "
            "(and constantly taste-testing rich spoonfuls). Depending on story events, she may even "
            "step away from varsity basketball altogether. Strictly platonic."
        ),
        draft_dynamic=(
            "Barks loudest at Lara on Day 1 (clueless they are cousins) yet hovers by the stove asking "
            "'purely technical' questions about emulsions and pan-searing while wolfing down second "
            "plates. Butts heads constantly with Fumiko."
        ),
        craft_and_habits=(
            "Varsity point guard running intense morning conditioning and afternoon court drills — "
            "burning huge energy until Lara's calorie-dense cooking and Nami's own kitchen taste-testing "
            "outpace her burn, or until quitting/easing off basketball causes rapid, dramatic softening."
        ),
        weight_gain_behavior=(
            "When Nami gains weight, the contrast between her lifelong hard muscle and her new plush, "
            "yielding flesh fascinates her. Whenever she thinks nobody is watching (or when relaxed "
            "around Lara), she absentmindedly pokes, pinches, kneads, or jiggles the soft roll forming "
            "over her abs and the plush give of her thighs — half-flustered, half-mesmerized by how "
            "bouncy and soft her compact body feels (strictly tactile curiosity, zero romance)."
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
        dist_bust_per_lb=0.135,
        dist_waist_per_lb=0.15,
        dist_hips_per_lb=0.17,
        baseline_thigh_in=22.4,
        baseline_arm_in=10.8,
        dist_thigh_per_lb=0.135,
        dist_arm_per_lb=0.06,
        baseline_body_fat_pct=25.8,
        current_fullness_pct=40.0,
        fat_distribution_profile=(
            "Primary storage: Lush, all-over pillowy hourglass — distributes generously into a heavy, "
            "full bust, wide plush hips and rubbing thighs, a soft, doughy lower belly that folds gently "
            "into her lap whenever she slouches, rounder cheeks, and soft upper arms. With zero muscle "
            "tension and a sedentary floor-lounging lifestyle, every pound immediately deepens her "
            "plush, yielding curves and eats up the slack inside her oversized hoodies."
        ),
        diet_trend="Hearty / Mild Surplus",
        eating_frequency="3 meals + snacks",
        food_quality="Convenience Store / Junk Food & Sweets",
        activity_level="Sedentary (Desk / Floor)",
        baseline_activity_level="Sedentary (Desk / Floor)",
        metabolism_factor=0.88,
        physical_anchors=(
            "Naturally curvy, soft, zero-athleticism build at 5'5\" (165 cm). Fluffy, untamed pastel-"
            "lavender hair framing plump cheeks, large half-lidded reddish-violet eyes, a tiny cute "
            "fang peeking out when she smirks, soft uncalloused hands, and a permanent cozy slouch. "
            "Moves at an unhurried shuffle and gravitates toward cushions, rugs, and blankets."
        ),
        wardrobe_notes=(
            "Campus (Saika College): pastel oversized hoodies layered under loose casual jackets, "
            "elastic-waist pleated skirts or soft fleece sweatpants, scuffed pink sneakers. "
            "Home: extra-baggy hoodies, short lounge shorts often hidden under her hoodie hem, "
            "and thick fuzzy crew socks."
        ),
        draft_personality=(
            "Deadpan, observant, mischievous math genius (IQ 180+) who solves Putnam-level proofs "
            "lying upside-down on the carpet with sugar on her thumb. Utterly allergic to physical "
            "exertion, ruled by a bottomless sweet tooth, and delighted to swap convenience-store "
            "candy for Lara's patisserie-grade desserts. Strictly platonic."
        ),
        draft_dynamic=(
            "Zero hostility toward Lara from Day 1 (unaware they are cousins) — treats Lara like a "
            "miraculous dessert dispenser, drifts silently into the kitchen whenever an oven timer "
            "chimes, and makes dry observations when Fumiko's or Nami's clothes start looking tight."
        ),
        craft_and_habits=(
            "Collegiate mathematics prodigy. Burns almost nothing physically, grazes continuously "
            "while working through equations, and naps right after heavy carb-and-cream meals — "
            "making her the fastest, most effortless gainer in the house."
        ),
        weight_gain_behavior=(
            "Completely unbothered and lazily amused as she grows softer and heavier. She treats "
            "shrinking hoodies, snugger skirt waistbands, and getting winded halfway up the mansion "
            "staircase as mildly entertaining physics problems, resting bowls or notebooks right atop "
            "her rounded belly when lounging."
        ),
        has_experienced_weight_gain=False,
        story_flags={},
    ),
}


# ============================================================================
# 1B. YEARLY ACADEMIC, SPORTS, RECITAL & US MATH COMPETITION CALENDAR
# ============================================================================

DEFAULT_START_DATE = date(2027, 3, 5)  # Friday, Mar 5, 2027 (2 weeks before Nami's Championship Game)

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
        "details": "Long weekend off from college classes; quiet feast days around the mansion.",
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


def get_season_status(current_date: date, characters: Dict[str, CharacterDraft]) -> Dict[str, str]:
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
        bball = "Quit Basketball (Off-Court / Kitchen Focus)"
    elif (m == 10 and d >= 15) or (m == 11 and d < 6):
        bball = "Preseason & Conditioning"
    elif (m == 11 and d >= 6) or (m == 12):
        bball = "Non-Conference Regular Season"
    elif m in (1, 2):
        bball = "Conference Play (Peak Regular Season)"
    elif m == 3 or (m == 4 and d <= 6):
        bball = "Postseason & Championship Playoffs"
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
        math_phase = "Fall US Collegiate Season (VTRMC -> Putnam Prep)"
    elif m in (1, 2, 3, 4):
        math_phase = "Spring US Collegiate Season (MCM, Integration Bee, Spring Olympiad)"
    elif m in (7, 8):
        math_phase = "Summer International University Championship (IMC)"
    else:
        math_phase = "Off-Season / Independent Problem Solving"

    return {
        "academic_term": term,
        "nami_basketball": bball,
        "fumiko_piano": piano,
        "yua_math": math_phase,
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


def format_time_label(
    current_date: date,
    day_counter: int,
    location: str,
    time_of_day: str = "Afternoon (4:10 PM)",
) -> str:
    return f"Day {day_counter} · {current_date.strftime('%a, %b %d, %Y')} · {time_of_day} · {location}"


# ============================================================================
# 2. BIOMETRIC WEIGHT GAIN, FULLNESS, WARDROBE-FIT & MILESTONE ENGINE
# ============================================================================

# 11 fine-grained tiers covering both weight loss and extensive progressive weight gain
WEIGHT_TIERS: List[Tuple[float, float, str, str]] = [
    (
        -999.0, -14.0,
        "Markedly Lean / Underfed",
        "Hollowed cheeks and sharp wrists; prominent collarbones and ribs; tailored jackets, shirts, "
        "and hoodies hang slack around the torso; waistbands slip down the hips; lower physical endurance.",
    ),
    (
        -14.0, -6.0,
        "Visibly Slimmer / Drawn",
        "Narrower waist and leaner thighs; sharper jawline and tendons; collars, cuffs, and waistbands "
        "sit noticeably loose with extra fabric gathering when belted.",
    ),
    (
        -6.0, -2.0,
        "Slightly Trimmer",
        "Subtle tightening through the waist and face; fitted garments drape with a fraction of extra ease.",
    ),
    (
        -2.0, 2.5,
        "Baseline Build",
        "Matches baseline silhouette, posture, and muscle-to-softness ratio; campus uniforms, athletic "
        "gear, and loungewear fit exactly as intended.",
    ),
    (
        2.5, 6.5,
        "Subtly Softer",
        "Early, tactile layer of warmth and softness smoothing out her primary fat-storage zones; "
        "fitted waistbands and shirt buttons feel noticeably snugger after Lara's meals, though loose "
        "outerwear still conceals the change at a casual glance.",
    ),
    (
        6.5, 12.0,
        "Noticeably Fuller",
        "Unmistakable rounding in her primary storage zones; softer cheeks and jawline; fitted waistbands "
        "indent the flesh slightly when seated; inner thighs brush together more readily; tailored tops "
        "or athletic tees pull gently across chest and midsection.",
    ),
    (
        12.0, 19.0,
        "Plush & Curvier",
        "Clear silhouette shift visible even across a room; plush pinchable fullness at the waist/belly "
        "and thicker thighs/hips; button plackets gap slightly under tension, elastic shorts ride up, "
        "and formerly baggy hoodies lose most of their drape.",
    ),
    (
        19.0, 28.0,
        "Visibly Chubby / Heavy-Set",
        "Pronounced weight gain reshaping posture, gait, and center of gravity; soft belly overhang "
        "above snug waistbands, plush thighs rubbing steadily with each step, fuller upper arms and "
        "rounded face; baseline campus outfits strain across seams and buttons; quicker breath on stairs.",
    ),
    (
        28.0, 40.0,
        "Significantly Heavier & Thickened",
        "Substantial, heavy softness dominating her silhouette; deep seated belly fold, broad plush hips "
        "and thighs filling chair widths, soft submental fullness under the chin; older tailored or "
        "fitted garments barely fasten or require sizing up; unhurried, heavier footfalls.",
    ),
    (
        40.0, 55.0,
        "Deeply Plush & Outgrowing Wardrobe",
        "Major physical transformation (+40 to +55 lbs); generous, pillowy rolls at the waist and back "
        "when seated, wide heavy hips, thick soft upper arms, and constant fabric tension even in "
        "sized-up loungewear; stairs and brisk walks bring immediate warmth and deeper breathing.",
    ),
    (
        55.0, 9999.0,
        "Heavily Rounded / Dramatic Transformation",
        "Dramatic, unmistakable fullness (+55+ lbs above baseline); broad, deeply cushioned figure "
        "with prominent belly apron, wide rubbing thighs, plump cheeks, and heavy, deliberate movement; "
        "baseline wardrobe completely outgrown in favor of stretchy or custom-sized clothing.",
    ),
]

ACTIVITY_MULTIPLIERS: Dict[str, float] = {
    "Sedentary (Desk / Floor)": 1.20,
    "Light (Daily Walking)": 1.35,
    "Moderate (Active Routine)": 1.50,
    "Intense Training (Daily Sports)": 1.68,
    "Overtraining (Two-a-Days)": 1.84,
}

DIET_PORTION_MULTIPLIERS: Dict[str, float] = {
    "Severe Deficit / Skipping": 0.78,
    "Light / Deficit": 0.92,
    "Balanced / Maintenance": 1.00,
    "Hearty / Mild Surplus": 1.09,
    "Heavy Surplus": 1.19,
    "Indulgent Feasting / Second Helpings": 1.30,
}

EATING_FREQUENCY_KCAL: Dict[str, int] = {
    "1–2 meals (Often Skips)": -160,
    "3 regular meals": 0,
    "3 meals + snacks": 130,
    "3 meals + afternoon pastry & late-night plate": 240,
    "Constant grazing / late-night eating": 340,
}

FOOD_QUALITY_FACTORS: Dict[str, Dict[str, float]] = {
    "Whole / Healthy Home-Cooked": {"density_mult": 0.94, "storage_kcal": -70},
    "Mixed / Everyday Home-Cooked": {"density_mult": 1.00, "storage_kcal": 0},
    "Rich / Carb-Heavy Comfort Food": {"density_mult": 1.05, "storage_kcal": 95},
    "Lara's Cooking (Unnoticeably High-Calorie)": {"density_mult": 1.08, "storage_kcal": 175},
    "Lara's Ultra-Rich Feasts & Patisserie": {"density_mult": 1.13, "storage_kcal": 290},
    "Convenience Store / Junk Food & Sweets": {"density_mult": 1.08, "storage_kcal": 145},
}

HAZY_SKIP_PRESETS: Dict[str, Tuple[int, int]] = {
    "A Few Blurred Days (3–5 days)": (3, 5),
    "A Quiet Week (7 days)": (7, 7),
    "A Drift of Weeks (14–21 days)": (14, 21),
    "A Hazy Month (28–35 days)": (28, 35),
    "A Hazy Season (60–75 days)": (60, 75),
}

ROUTINE_BIAS_KCAL: Dict[str, Dict[str, int]] = {
    "Character-Driven (Use each sister's exact lifestyle settings)": {},
    "Lara's Non-Stop Stealth High-Calorie Cooking (+220 to +350 kcal/day)": {
        "Fumiko": 220, "Nami": 270, "Yua": 350,
    },
    "Heavy Home-Cooked Feasts & Late Desserts (+300 to +460 kcal/day)": {
        "Fumiko": 320, "Nami": 360, "Yua": 460,
    },
    "Nami's Cooking Practice & Taste-Testing (+200 to +380 kcal/day)": {
        "Fumiko": 200, "Nami": 380, "Yua": 260,
    },
    "Grueling Crunch & Skipped Meals (-280 to -120 kcal/day)": {
        "Fumiko": -280, "Nami": -240, "Yua": -120,
    },
    "Lazy Convenience-Store & Sweets Drift (+120 to +340 kcal/day)": {
        "Fumiko": 120, "Nami": 190, "Yua": 340,
    },
}

QUICK_MEAL_PRESETS: Dict[str, Dict[str, Any]] = {
    "Lara's Stealth-Rich Meal (+550 kcal, +45% fullness)": {
        "kcal": 550.0, "fullness_delta": 45.0, "label": "ate a plate of Lara's stealth-rich cooking",
    },
    "Second Helpings & Cream Dessert (+950 kcal, +70% fullness)": {
        "kcal": 950.0, "fullness_delta": 70.0, "label": "finished second helpings plus Lara's rich dessert",
    },
    "Late-Night Kitchen Grazing / Sauce Tasting (+400 kcal, +30% fullness)": {
        "kcal": 400.0, "fullness_delta": 30.0, "label": "snuck late-night kitchen tastings and snacks",
    },
    "Full Multi-Course Mansion Feast (+1,450 kcal, +90% fullness)": {
        "kcal": 1450.0, "fullness_delta": 90.0, "label": "indulged in a multi-course high-calorie feast",
    },
    "Hard Practice / Workout Burn (-450 kcal, -25% fullness)": {
        "kcal": -450.0, "fullness_delta": -25.0, "label": "burned calories in an intense session",
    },
}

# 5-Stage Progressive Milestones per Sister
CHARACTER_MILESTONE_DEFS: Dict[str, List[Tuple[str, float, str]]] = {
    "Fumiko": [
        (
            "fumiko_gain_2_5",
            2.5,
            "Milestone (+2.5 lbs — Secret Awakening): Fumiko noticed the first warm softness along her "
            "lower abdomen and hips — and discovered she secretly LOVES gaining weight. She shifts from "
            "skipping meals to eating 3 hearty meals a day while hiding her enjoyment from everyone "
            "except guarded, understated moments alone with Lara.",
        ),
        (
            "fumiko_gain_7_5",
            7.5,
            "Milestone (+7.5 lbs — Conservatory Skirt Pinch): Fumiko's structured campus skirt waistband "
            "now indents her softened waist when seated at the grand piano, and her thighs spread noticeably "
            "wider across the leather bench. Publicly icy, she quietly lingers for Lara's richest sauces.",
        ),
        (
            "fumiko_gain_15",
            15.0,
            "Milestone (+15.0 lbs — Button-Placket Tension): Fumiko's once-androgynous 5'11\" frame now "
            "carries unmistakable pear-shaped curves, a rounded lower belly, and a softer jawline beneath "
            "her silver-white hair; her crisp white shirt pulls taut at the lower buttons.",
        ),
        (
            "fumiko_gain_25",
            25.0,
            "Milestone (+25.0 lbs — Recital Wardrobe Crisis): Fumiko's tailored dark-red blazer and formal "
            "slacks strain tightly across her hips and midsection; behind her locked bedroom door, she "
            "traces the plushness in her full-length mirror with quiet satisfaction.",
        ),
        (
            "fumiko_gain_40",
            40.0,
            "Milestone (+40.0 lbs — Statuesque Plushness): Fumiko's commanding 5'11\" silhouette has "
            "transformed into a lush, heavy-hipped figure with a deep seated belly fold and regal, "
            "unhurried poise — secretly devoted to Lara's most indulgent cooking.",
        ),
    ],
    "Nami": [
        (
            "nami_gain_2_5",
            2.5,
            "Milestone (+2.5 lbs — Softening Abs): A warm, pinchable layer has blurred the lower edge of "
            "Nami's toned abs. Caught off guard, she starts absentmindedly poking and pinching the new "
            "give in private.",
        ),
        (
            "nami_gain_7_5",
            7.5,
            "Milestone (+7.5 lbs — Taste-Tester's Waistband): Between Lara's meals and Nami's secret "
            "cooking practice, her compact 5'4\" frame shows clear fullness — athletic shorts hug thicker "
            "thighs and press a soft swell above her waistband.",
        ),
        (
            "nami_gain_15",
            15.0,
            "Milestone (+15.0 lbs — Buried Six-Pack & Tactile Habit): Nami's defined abs have vanished "
            "beneath a soft, bouncy belly that jiggles on sudden court stops; when lounging near Lara, "
            "she absentmindedly squeezes her plush waist and thighs.",
        ),
        (
            "nami_gain_25",
            25.0,
            "Milestone (+25.0 lbs — Varsity Zip Strain): On Nami's short 5'4\" build, +25 lbs looks "
            "dramatically thick and plush — her varsity jacket pulls tight across her rounded belly, her "
            "thighs rub firmly on every stride, and stairs wind her noticeably faster.",
        ),
        (
            "nami_gain_40",
            40.0,
            "Milestone (+40.0 lbs — Deeply Cushioned Point Guard): Nami's compact frame is now heavily "
            "rounded with a prominent soft belly overhang, thick plush thighs, and fuller cheeks — "
            "constantly fidgeting with her own softness whenever she sits down.",
        ),
    ],
    "Yua": [
        (
            "yua_gain_2_5",
            2.5,
            "Milestone (+2.5 lbs — Pastry Cushion): Lara's patisserie treats immediately deepen the "
            "pillowy softness of Yua's bust, hips, and belly as she lounges on the carpet.",
        ),
        (
            "yua_gain_7_5",
            7.5,
            "Milestone (+7.5 lbs — Shrinking Oversized Hoodies): Yua notices her favorite cavernous "
            "pastel hoodies no longer hang loose — the fleece now rests flush against her fuller chest, "
            "rounded belly, and wide hips, earning a lazy fang-toothed smirk.",
        ),
        (
            "yua_gain_15",
            15.0,
            "Milestone (+15.0 lbs — Plush Lap Fold): Yua's lush hourglass build has grown visibly chubby; "
            "her soft belly folds warmly into her lap whenever she hunches over math proofs, convenient "
            "for balancing snack plates.",
        ),
        (
            "yua_gain_25",
            25.0,
            "Milestone (+25.0 lbs — Outgrown Hoodie Hem): Yua's once-oversized hoodies now cling snugly "
            "and ride up over her broad, pillowy hips and overhanging belly; she shuffles unhurriedly "
            "and treats stairs as avoidable cardio.",
        ),
        (
            "yua_gain_40",
            40.0,
            "Milestone (+40.0 lbs — Ultra-Plush Math Prodigy): Yua's 5'5\" frame is luxuriously rounded "
            "from plump cheeks to heavy bust, deep soft belly, and thick rubbing thighs, straining every "
            "sweatshirt seam in blissful comfort.",
        ),
    ],
}


def compute_fullness_state(fullness_pct: float) -> Dict[str, Any]:
    """Translate stomach fullness (0–130%) into temporary belly swell (inches) and sensory state."""
    clamped = max(0.0, min(130.0, float(fullness_pct)))
    if clamped <= 25.0:
        swell_in = 0.0
    else:
        swell_in = round(((clamped - 25.0) / 100.0) * 1.95, 2)

    if clamped < 15.0:
        label = "Empty / Hungry"
        desc = "Stomach empty and flat; slight hunger pangs."
    elif clamped < 40.0:
        label = "Comfortable / Settled"
        desc = "Normal resting stomach profile with no post-meal distension."
    elif clamped < 68.0:
        label = "Pleasantly Full"
        desc = f"Warmly satisfied after eating; lower abdomen subtly rounder (+{swell_in:.1f}\" post-meal swell)."
    elif clamped < 92.0:
        label = "Very Full / Heavy"
        desc = (
            f"Heavy, calorie-dense meal sitting warmly in her belly; midsection pushes noticeably firmer "
            f"against her waistband (+{swell_in:.1f}\" post-meal belly expansion)."
        )
    else:
        label = "Stuffed / Tautly Distended"
        desc = (
            f"Thoroughly stuffed from rich portions; stomach taut, warm, and visibly rounded outward "
            f"(+{swell_in:.1f}\" post-meal distension), encouraging unbuttoned waistbands and slow breathing."
        )
    return {
        "pct": round(clamped, 1),
        "swell_in": swell_in,
        "label": label,
        "description": desc,
    }


def compute_bmi_and_body_fat(char: CharacterDraft) -> Dict[str, float | str]:
    """Compute live BMI, BMI classification, and estimated body fat % from weight delta."""
    height_m = max(1.2, char.height_cm / 100.0)
    weight_kg = char.current_weight_lbs * 0.45359237
    base_kg = char.baseline_weight_lbs * 0.45359237
    bmi = weight_kg / (height_m * height_m)
    base_bmi = base_kg / (height_m * height_m)

    base_fat_lbs = char.baseline_weight_lbs * (char.baseline_body_fat_pct / 100.0)
    delta_lbs = char.current_weight_lbs - char.baseline_weight_lbs
    if delta_lbs >= 0:
        adipose_share = 0.76 if "Intense" in char.activity_level or "Overtraining" in char.activity_level else 0.84
        est_fat_lbs = base_fat_lbs + delta_lbs * adipose_share
    else:
        est_fat_lbs = max(char.current_weight_lbs * 0.09, base_fat_lbs + delta_lbs * 0.72)
    body_fat_pct = max(9.0, min(60.0, (est_fat_lbs / max(char.current_weight_lbs, 70.0)) * 100.0))

    if bmi < 18.5:
        bmi_cat = "Underweight"
    elif bmi < 25.0:
        bmi_cat = "Normal Range"
    elif bmi < 30.0:
        bmi_cat = "Overweight / Softened"
    elif bmi < 35.0:
        bmi_cat = "Class I Heavy / Obese"
    else:
        bmi_cat = "Class II+ Heavy"

    return {
        "bmi": round(bmi, 1),
        "base_bmi": round(base_bmi, 1),
        "bmi_delta": round(bmi - base_bmi, 1),
        "bmi_category": bmi_cat,
        "body_fat_pct": round(body_fat_pct, 1),
        "body_fat_delta": round(body_fat_pct - char.baseline_body_fat_pct, 1),
    }


def compute_energy_profile(char: CharacterDraft, extra_daily_kcal: float = 0.0) -> Dict[str, float]:
    """Proportional daily energy model (3,500 kcal ≈ 1 lb) using Mifflin-St Jeor BMR."""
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

    craft_bonus_kcal = 0.0
    if char.name == "Nami" and char.story_flags.get("secretly_learning_to_cook", False):
        craft_bonus_kcal += 135.0

    daily_intake = (
        (base_intake_anchor * portion_mult * fq["density_mult"])
        + freq_kcal
        + fq["storage_kcal"]
        + craft_bonus_kcal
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
    monthly_lbs = daily_lbs * 30.0

    return {
        "bmr": round(bmr),
        "tdee": round(tdee),
        "intake": round(daily_intake),
        "net_kcal": round(net_kcal),
        "effective_kcal": round(effective_kcal),
        "daily_lbs": round(daily_lbs, 4),
        "weekly_lbs": round(weekly_lbs, 2),
        "monthly_lbs": round(monthly_lbs, 1),
    }


def _tapered_delta(delta_lbs: float, rate_per_lb: float) -> float:
    """Smooth anatomical scaling: full linear rate up to +35 lbs, gently tapering for ultra-high gains."""
    if delta_lbs <= 35.0:
        return delta_lbs * rate_per_lb
    excess = delta_lbs - 35.0
    return (35.0 * rate_per_lb) + (excess * rate_per_lb * 0.78)


def get_current_measurements(char: CharacterDraft) -> Dict[str, float]:
    """Compute live 6-zone measurements in inches (including resting waist vs. post-meal belly)."""
    delta = char.current_weight_lbs - char.baseline_weight_lbs
    fullness = compute_fullness_state(char.current_fullness_pct)

    bust = round(max(26.0, char.baseline_bust_in + _tapered_delta(delta, char.dist_bust_per_lb)), 1)
    waist = round(max(19.0, char.baseline_waist_in + _tapered_delta(delta, char.dist_waist_per_lb)), 1)
    belly_live = round(waist + fullness["swell_in"], 1)
    hips = round(max(28.0, char.baseline_hips_in + _tapered_delta(delta, char.dist_hips_per_lb)), 1)
    thigh = round(max(15.0, char.baseline_thigh_in + _tapered_delta(delta, char.dist_thigh_per_lb)), 1)
    arm = round(max(7.5, char.baseline_arm_in + _tapered_delta(delta, char.dist_arm_per_lb)), 1)

    return {
        "bust_in": bust,
        "waist_in": waist,
        "belly_live_in": belly_live,
        "hips_in": hips,
        "thigh_in": thigh,
        "arm_in": arm,
        "bust_delta": round(bust - char.baseline_bust_in, 1),
        "waist_delta": round(waist - char.baseline_waist_in, 1),
        "belly_live_delta": round(belly_live - char.baseline_waist_in, 1),
        "hips_delta": round(hips - char.baseline_hips_in, 1),
        "thigh_delta": round(thigh - char.baseline_thigh_in, 1),
        "arm_delta": round(arm - char.baseline_arm_in, 1),
        "post_meal_swell_in": fullness["swell_in"],
    }


def get_weight_tier(char: CharacterDraft) -> Dict[str, Any]:
    raw_delta = char.current_weight_lbs - char.baseline_weight_lbs
    delta = round(raw_delta, 2)
    next_tier_label = "Max Tier"
    lbs_to_next_tier = 0.0

    for idx, (low, high, label, desc) in enumerate(WEIGHT_TIERS):
        if low <= raw_delta < high:
            if idx + 1 < len(WEIGHT_TIERS):
                next_tier_label = WEIGHT_TIERS[idx + 1][2]
                lbs_to_next_tier = round(max(0.0, high - raw_delta), 2)
            return {
                "delta": round(raw_delta, 1),
                "precise_delta": delta,
                "label": label,
                "description": desc,
                "next_tier_label": next_tier_label,
                "lbs_to_next_tier": lbs_to_next_tier,
            }
    return {
        "delta": round(raw_delta, 1),
        "precise_delta": delta,
        "label": "Baseline Build",
        "description": "Baseline fit.",
        "next_tier_label": "Subtly Softer",
        "lbs_to_next_tier": 2.5,
    }


def compute_wardrobe_fit(char: CharacterDraft) -> Dict[str, str]:
    """Generate exact garment-by-garment fit physics from live inch deltas + post-meal belly swell."""
    meas = get_current_measurements(char)
    w_swell = meas["belly_live_delta"]
    h_gain = meas["hips_delta"]
    b_gain = meas["bust_delta"]
    t_gain = meas["thigh_delta"]
    max_lower = max(w_swell, h_gain)

    if char.name == "Fumiko":
        if max_lower < -0.6:
            campus = "Tailored dark-red blazer and high-waisted slacks hang looser than tailored, waistband slipping slightly below her hipbones."
            home = "Cashmere lounge sweaters drape spaciously off her sharp collarbones."
        elif max_lower < 0.8:
            campus = "Tailored dark-red blazer, crisp white button-down, and structured skirt/slacks fit cleanly with sharp conservatory lines."
            home = "Oversized knit sweaters and joggers drape comfortably over her tall frame."
        elif max_lower < 2.0:
            campus = (
                f"Structured skirt/slacks waistband sits snugly against her softened lower abdomen (+{w_swell:.1f}\" live waist/belly), "
                f"leaving a faint red seam mark after hours on the piano bench; white dress shirt skims closer across her ribs."
            )
            home = f"Lounge joggers hug her fuller hips and thighs (+{h_gain:.1f}\" hips) instead of hanging straight."
        elif max_lower < 3.8:
            campus = (
                f"High-waisted slacks and pleated skirt pinch firmly into a warm lower-belly curve (+{w_swell:.1f}\"), "
                f"fabric pulling taut with horizontal creases across her widened hips (+{h_gain:.1f}\") and thighs (+{t_gain:.1f}\"); "
                f"lower buttons of her crisp white dress shirt pull slightly apart when seated at the keyboard."
            )
            home = "Formerly oversized sweaters now rest flush against her hips and lower stomach; jogger drawstring left untied."
        elif max_lower < 6.0:
            campus = (
                f"Tailored blazer strains visibly if buttoned over her midsection and hips (+{h_gain:.1f}\"); "
                f"white button-down shows a diamond tension gap over her soft belly (+{w_swell:.1f}\"), and her skirt rides up "
                f"her thick, rubbing thighs (+{t_gain:.1f}\") whenever she stands from the piano bench."
            )
            home = "Lounge joggers cling like leggings through the seat and thighs; knit cardigans part around her rounded lower stomach."
        else:
            campus = (
                f"Baseline conservatory uniform is genuinely outgrown (+{w_swell:.1f}\" belly / +{h_gain:.1f}\" hips): blazer worn open, "
                f"sized-up slacks still stretched snug over plush hips and heavy thighs, soft belly roll pressing visibly against her shirt placket."
            )
            home = "Even relaxed knitwear and stretchy joggers contour every curve of her wide hips, thick thighs, and cushioned midsection."

    elif char.name == "Nami":
        if max_lower < -0.6:
            campus = "Varsity warm-up jacket and fitted athletic tees hang loose around her narrow waist."
            home = "Basketball shorts sit slack on her hipbones."
        elif max_lower < 0.8:
            campus = "Saika varsity zip-up, athletic tees, and denim shorts fit trimly with full range of court motion."
            home = "Elastic basketball shorts and compression tanks skim cleanly over her taut midsection."
        elif max_lower < 2.0:
            campus = (
                f"Fitted athletic tee clings closer around a newly soft midsection (+{w_swell:.1f}\" live belly); "
                f"denim shorts feel noticeably tighter around her waist button and quads (+{t_gain:.1f}\" thigh)."
            )
            home = "Elastic waistband of her basketball shorts indents a pinchable cushion right over her softened lower abs."
        elif max_lower < 3.8:
            campus = (
                f"Varsity zip-up pulls snug across a rounded belly (+{w_swell:.1f}\") on her compact 5'4\" frame; "
                f"fitted tees tend to ride up an inch at the hem, and shorts hug thick thighs (+{t_gain:.1f}\") that brush on every step."
            )
            home = "Compression tank contours a soft, squeezable tummy roll; practice shorts bunch slightly between fuller inner thighs."
        elif max_lower < 6.0:
            campus = (
                f"Denim shorts barely button beneath a soft muffin-top overhang (+{w_swell:.1f}\"); varsity jacket zipper bows "
                f"over her plush midsection and hips (+{h_gain:.1f}\"), and fitted athletic tees stretch tight across chest (+{b_gain:.1f}\") and upper arms."
            )
            home = "Oversized team hoodie now fits like a standard sweatshirt, resting snug against her bouncy belly and thick thighs."
        else:
            campus = (
                f"Baseline varsity gear is heavily strained (+{w_swell:.1f}\" belly / +{t_gain:.1f}\" thighs): stretchy joggers cling "
                f"skin-tight to thick rubbing thighs and glutes, while tees ride up constantly over her rounded belly overhang."
            )
            home = "Elastic lounge shorts roll down beneath a plush belly curve; team hoodies stretch tight around her compact, cushioned torso."

    else:  # Yua
        if max_lower < -0.6:
            campus = "Oversized pastel hoodies swallow her frame with extra sleeve and hem slack."
            home = "Lounge shorts and hoodies hang extra baggy."
        elif max_lower < 0.8:
            campus = "Oversized pastel hoodies drape loosely with plenty of airy fleece room; pleated elastic skirt sits comfortably."
            home = "Baggy hoodie hem easily hides her lounge shorts when curled up on the carpet."
        elif max_lower < 2.0:
            campus = (
                f"Oversized hoodies drape with noticeably less slack, brushing her fuller bust (+{b_gain:.1f}\") and "
                f"softened belly (+{w_swell:.1f}\"); skirt waistband hugs her plush hips (+{h_gain:.1f}\") more firmly."
            )
            home = f"Lounge shorts hug her fuller thighs (+{t_gain:.1f}\") snugly when she folds her legs on the sofa."
        elif max_lower < 3.8:
            campus = (
                f"Her 'oversized' hoodies have lost their tent-like hang — fleece rests flush across her heavy bust (+{b_gain:.1f}\"), "
                f"pillowy belly (+{w_swell:.1f}\"), and wide hips (+{h_gain:.1f}\"); sweatpants cling smoothly to plush thighs (+{t_gain:.1f}\")."
            )
            home = "When slouched over math proofs, her hoodie pouch rounds outward over a soft lap-fold belly."
        elif max_lower < 6.0:
            campus = (
                f"Formerly baggy hoodies now fit decidedly snug, the ribbed hem catching and riding up above her broad hips (+{h_gain:.1f}\") "
                f"and doughy lower belly (+{w_swell:.1f}\"); elastic skirt waistband sinks deep into plush waist flesh."
            )
            home = "Lounge shorts disappear under a soft belly overhang; fleece sleeves hug thick, pillowy upper arms."
        else:
            campus = (
                f"Baseline hoodies are thoroughly filled to capacity (+{b_gain:.1f}\" bust / +{w_swell:.1f}\" belly / +{h_gain:.1f}\" hips), "
                f"seams stretching taut across her chest, rounded stomach, and wide plush hips while sweatpants hug heavy rubbing thighs."
            )
            home = "Even XL lounge hoodies pull snug across her cushioned hourglass torso, exposing a soft lower-belly curve whenever she reaches for snacks."

    return {"campus_fit": campus, "home_fit": home}


def build_anatomical_synthesis(char: CharacterDraft) -> str:
    """Create a rich, concrete anatomical & kinesthetic portrait for the AI prompt and UI tracker."""
    tier = get_weight_tier(char)
    meas = get_current_measurements(char)
    bio = compute_bmi_and_body_fat(char)
    fullness = compute_fullness_state(char.current_fullness_pct)
    wardrobe = compute_wardrobe_fit(char)
    delta = tier["precise_delta"]

    if delta < -3.0:
        face_cue = "Cheeks slightly hollow, jawline razor-sharp, collarbones casting deep shadows."
        kinesthetic_cue = "Light, brisk stride but tires early if underfueled."
    elif delta < 2.5:
        face_cue = "Baseline facial definition, clean jawline, and natural posture."
        kinesthetic_cue = "Moves at her natural baseline cadence and balance."
    elif delta < 8.5:
        face_cue = "Subtle softening along the lower cheeks and jawline; collarbones slightly less stark."
        kinesthetic_cue = "Faintly warmer, softer give through her primary storage zones when sitting or turning."
    elif delta < 17.0:
        face_cue = "Visibly rounder cheeks and a softer, fuller curve under the chin when looking down at sheet music, drills, or notebooks."
        kinesthetic_cue = "Noticeable plush momentum in her hips, thighs, and belly when walking briskly or taking the mansion stairs; inner thighs brush lightly."
    elif delta < 30.0:
        face_cue = "Plump cheeks, softened jawline with a gentle double-chin crease whenever she tilts her head down, and plush shoulders/upper arms."
        kinesthetic_cue = "Heavier, more deliberate center of gravity; thighs rub steadily together on every stride, belly forms a soft roll when seated, and stairs leave her noticeably rosy and deeper-breathed."
    else:
        face_cue = "Deeply rounded cheeks, soft submental fullness framing her face, collarbones cushioned beneath smooth plushness, and thick, soft upper arms."
        kinesthetic_cue = "Unmistakably heavy, cushioned movement with pronounced soft sway/jiggle through belly, hips, and thighs; wide seated spread and quick shortness of breath on climbs or exertion."

    return (
        f"Face & Upper Frame: {face_cue} | "
        f"Stomach & Fullness ({fullness['label']}, {fullness['pct']:.0f}%): Resting waist {meas['waist_in']:.1f}\" "
        f"expands to {meas['belly_live_in']:.1f}\" live belly — {fullness['description']} | "
        f"Lower Body & Motion: Hips {meas['hips_in']:.1f}\" ({meas['hips_delta']:+.1f}\"), "
        f"Thighs {meas['thigh_in']:.1f}\" ({meas['thigh_delta']:+.1f}\"), Upper Arms {meas['arm_in']:.1f}\" ({meas['arm_delta']:+.1f}\"), "
        f"BMI {bio['bmi']:.1f} (~{bio['body_fat_pct']:.1f}% body fat). {kinesthetic_cue} | "
        f"Campus Fit: {wardrobe['campus_fit']} | Home Fit: {wardrobe['home_fit']}"
    )


def record_weight_snapshot(
    char: CharacterDraft,
    day_counter: int,
    current_date: date,
    event_note: str = "Snapshot",
) -> None:
    """Append or update today's biometric snapshot in `char.weight_history` (capped cleanly at 365 entries)."""
    meas = get_current_measurements(char)
    bio = compute_bmi_and_body_fat(char)
    tier = get_weight_tier(char)
    snap = {
        "day": int(day_counter),
        "date": current_date.isoformat(),
        "weight_lbs": round(char.current_weight_lbs, 2),
        "delta_lbs": round(char.current_weight_lbs - char.baseline_weight_lbs, 2),
        "bust_in": meas["bust_in"],
        "waist_in": meas["waist_in"],
        "belly_live_in": meas["belly_live_in"],
        "hips_in": meas["hips_in"],
        "thigh_in": meas["thigh_in"],
        "bmi": bio["bmi"],
        "body_fat_pct": bio["body_fat_pct"],
        "tier": tier["label"],
        "note": event_note[:120],
    }
    char.peak_weight_lbs = round(max(char.peak_weight_lbs, char.current_weight_lbs), 2)
    char.lowest_weight_lbs = round(min(char.lowest_weight_lbs, char.current_weight_lbs), 2)

    if char.weight_history and char.weight_history[-1].get("day") == int(day_counter):
        char.weight_history[-1] = snap
    else:
        char.weight_history.append(snap)
        if len(char.weight_history) > 365:
            char.weight_history = char.weight_history[-365:]


def compute_weight_velocity(char: CharacterDraft, current_day: int) -> Dict[str, Any]:
    """Calculate realized 7-day and 30-day weight change from history, plus days to next tier/milestone."""
    hist = char.weight_history
    gain_7d: Optional[float] = None
    gain_30d: Optional[float] = None

    if len(hist) >= 2:
        ref_7 = next((h for h in reversed(hist) if int(h["day"]) <= current_day - 7), hist[0])
        if int(ref_7["day"]) < current_day:
            gain_7d = round(char.current_weight_lbs - float(ref_7["weight_lbs"]), 2)

        ref_30 = next((h for h in reversed(hist) if int(h["day"]) <= current_day - 30), hist[0])
        if int(ref_30["day"]) < current_day:
            gain_30d = round(char.current_weight_lbs - float(ref_30["weight_lbs"]), 2)

    energy = compute_energy_profile(char)
    tier = get_weight_tier(char)
    daily_rate = energy["daily_lbs"]

    days_to_next_tier: Optional[int] = None
    if daily_rate > 0.005 and tier["lbs_to_next_tier"] > 0:
        days_to_next_tier = max(1, int(math.ceil(tier["lbs_to_next_tier"] / daily_rate)))

    next_milestone_lbs: Optional[float] = None
    days_to_next_milestone: Optional[int] = None
    delta = char.current_weight_lbs - char.baseline_weight_lbs
    for m_id, thresh, _ in CHARACTER_MILESTONE_DEFS.get(char.name, []):
        if m_id not in char.unlocked_milestones and delta < thresh:
            next_milestone_lbs = thresh
            if daily_rate > 0.005:
                days_to_next_milestone = max(1, int(math.ceil((thresh - delta) / daily_rate)))
            break

    return {
        "realized_7d": gain_7d,
        "realized_30d": gain_30d,
        "days_to_next_tier": days_to_next_tier,
        "next_milestone_delta": next_milestone_lbs,
        "days_to_next_milestone": days_to_next_milestone,
    }


def sync_character_milestones(char: CharacterDraft) -> List[str]:
    """Check and unlock all progressive character weight-gain milestones (+2.5 up to +40.0 lbs)."""
    notes: List[str] = []
    delta = round(char.current_weight_lbs - char.baseline_weight_lbs, 2)

    if delta >= 2.5 and not char.has_experienced_weight_gain:
        char.has_experienced_weight_gain = True
        if char.name == "Fumiko":
            if char.diet_trend in ("Severe Deficit / Skipping", "Light / Deficit", "Balanced / Maintenance"):
                char.diet_trend = "Hearty / Mild Surplus"
            if char.eating_frequency == "1–2 meals (Often Skips)":
                char.eating_frequency = "3 regular meals"
            if char.food_quality == "Mixed / Everyday Home-Cooked":
                char.food_quality = "Lara's Cooking (Unnoticeably High-Calorie)"

    for m_id, threshold, description in CHARACTER_MILESTONE_DEFS.get(char.name, []):
        if delta >= threshold and m_id not in char.unlocked_milestones:
            char.unlocked_milestones.append(m_id)
            if char.name == "Fumiko" and threshold == 15.0:
                if char.eating_frequency == "3 regular meals":
                    char.eating_frequency = "3 meals + snacks"
            notes.append(description)

    char.peak_weight_lbs = round(max(char.peak_weight_lbs, char.current_weight_lbs), 2)
    char.lowest_weight_lbs = round(min(char.lowest_weight_lbs, char.current_weight_lbs), 2)
    return notes


def apply_meal_or_calorie_event(
    char: CharacterDraft,
    kcal_delta: float = 0.0,
    fullness_target_or_delta: Optional[float] = None,
    is_fullness_absolute: bool = False,
    explicit_weight_delta: Optional[float] = None,
    note: str = "",
    day_counter: int = 1,
    current_date: Optional[date] = None,
) -> Tuple[float, List[str]]:
    """
    Apply a single-scene meal, tasting, or workout:
    - Updates stomach fullness (`current_fullness_pct`) for immediate post-meal belly swell
    - Converts caloric surplus/deficit proportionally into high-precision weight (3,500 kcal = 1.00 lb)
    - Records meal log & weight snapshot, and checks progressive milestones.
    """
    old_w = char.current_weight_lbs
    min_w = round(char.baseline_weight_lbs * 0.72, 2)
    max_w = round(char.baseline_weight_lbs * 2.35, 2)

    if fullness_target_or_delta is not None:
        if is_fullness_absolute:
            char.current_fullness_pct = max(0.0, min(130.0, float(fullness_target_or_delta)))
        else:
            char.current_fullness_pct = max(0.0, min(130.0, char.current_fullness_pct + float(fullness_target_or_delta)))

    weight_shift = 0.0
    if abs(kcal_delta) > 1.0:
        char.pending_surplus_kcal = round(char.pending_surplus_kcal + kcal_delta, 1)
        char.cumulative_net_kcal = round(char.cumulative_net_kcal + kcal_delta, 1)
        if kcal_delta > 0:
            eff_kcal = kcal_delta / max(char.metabolism_factor, 0.70)
        else:
            eff_kcal = kcal_delta * char.metabolism_factor
        weight_shift += eff_kcal / 3500.0

    if explicit_weight_delta is not None:
        if abs(kcal_delta) <= 1.0:
            clamped_w = max(-0.55, min(0.65, float(explicit_weight_delta)))
            weight_shift += clamped_w
            char.cumulative_net_kcal = round(char.cumulative_net_kcal + clamped_w * 3500.0, 1)

    if abs(weight_shift) > 0.0001:
        char.current_weight_lbs = round(max(min_w, min(max_w, old_w + weight_shift)), 2)

    actual_delta = round(char.current_weight_lbs - old_w, 2)
    if note:
        stamp = f"Day {day_counter}: {note} ({actual_delta:+.2f} lbs, Fullness {char.current_fullness_pct:.0f}%)"
        char.meal_log.append(stamp)
        if len(char.meal_log) > 60:
            char.meal_log = char.meal_log[-60:]

    if current_date is not None:
        record_weight_snapshot(char, day_counter, current_date, note or "Scene update")

    milestones = sync_character_milestones(char)
    return actual_delta, milestones


def advance_digestion_step(char: CharacterDraft, hours: float = 4.0) -> None:
    """Digest stomach fullness gradually as hours pass within a day."""
    decay = hours * 9.5
    char.current_fullness_pct = round(max(12.0, char.current_fullness_pct - decay), 1)
    char.pending_surplus_kcal = round(char.pending_surplus_kcal * 0.5, 1)


def apply_weight_drift(
    char: CharacterDraft,
    days: int,
    extra_daily_kcal: float = 0.0,
    start_day_counter: int = 1,
    start_date: Optional[date] = None,
    event_label: str = "Daily routine drift",
) -> Tuple[float, str, List[str]]:
    """
    Simulate day-by-day proportional weight drift over `days` at 0.01-lb precision so
    even +1 Day advances accumulate small surpluses accurately without rounding loss.
    """
    old_w = char.current_weight_lbs
    min_w = round(char.baseline_weight_lbs * 0.72, 2)
    max_w = round(char.baseline_weight_lbs * 2.35, 2)
    milestones: List[str] = []

    running_w = float(old_w)
    for step in range(1, days + 1):
        char.current_weight_lbs = round(running_w, 2)
        energy = compute_energy_profile(char, extra_daily_kcal=extra_daily_kcal)
        daily_jitter = random.uniform(0.92, 1.08)
        day_gain = energy["daily_lbs"] * daily_jitter
        running_w = max(min_w, min(max_w, running_w + day_gain))
        char.current_weight_lbs = round(running_w, 2)
        char.cumulative_net_kcal = round(char.cumulative_net_kcal + energy["net_kcal"], 1)
        char.pending_surplus_kcal = 0.0

        if "Constant grazing" in char.eating_frequency or "late-night" in char.eating_frequency:
            char.current_fullness_pct = 62.0
        elif "snacks" in char.eating_frequency:
            char.current_fullness_pct = 45.0
        elif "Skips" in char.eating_frequency:
            char.current_fullness_pct = 18.0
        else:
            char.current_fullness_pct = 32.0

        if start_date is not None:
            snap_date = start_date + timedelta(days=step)
            record_weight_snapshot(char, start_day_counter + step, snap_date, event_label)
        milestones.extend(sync_character_milestones(char))

    char.current_weight_lbs = round(running_w, 2)
    actual_change = round(char.current_weight_lbs - old_w, 2)
    net_vs_base = round(char.current_weight_lbs - char.baseline_weight_lbs, 1)

    if actual_change >= 0.05:
        note = f"gained +{actual_change:.2f} lbs (now {char.current_weight_lbs:.1f} lbs | {net_vs_base:+.1f} vs base)"
    elif actual_change <= -0.05:
        note = f"lost {actual_change:.2f} lbs (now {char.current_weight_lbs:.1f} lbs | {net_vs_base:+.1f} vs base)"
    else:
        note = f"held steady ({char.current_weight_lbs:.1f} lbs | {net_vs_base:+.1f} vs base)"
    return actual_change, note, milestones


# ============================================================================
# 3. SYSTEM PROMPT BUILDER (DEEP DESCRIPTIVENESS + STRUCTURED BIOMETRIC TRACKER)
# ============================================================================

def build_sister_contrast_summary(characters: Dict[str, CharacterDraft], player: dict) -> str:
    """Build an explicit side-by-side physical comparison block so multi-character scenes stay vivid."""
    lines = [
        f"- {player['name']} (Player, 19, ~5'6\"): Effortlessly slim with a permanent sky-high metabolism — "
        f"stays lithe and trim even while cooking and tasting ultra-rich butter/cream dishes, sharpening "
        f"the visual contrast whenever the triplets soften around her."
    ]
    for cname, char in characters.items():
        tier = get_weight_tier(char)
        meas = get_current_measurements(char)
        fullness = compute_fullness_state(char.current_fullness_pct)
        lines.append(
            f"- {cname} ({char.height_str} / {char.height_cm} cm): {char.current_weight_lbs:.1f} lbs "
            f"({tier['delta']:+.1f} lbs · {tier['label']}) — "
            f"Bust {meas['bust_in']:.1f}\", Resting Waist {meas['waist_in']:.1f}\" "
            f"(Live Belly {meas['belly_live_in']:.1f}\" · {fullness['label']}), "
            f"Hips {meas['hips_in']:.1f}\", Thighs {meas['thigh_in']:.1f}\"."
        )
    return "\n".join(lines)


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
            "Weave vivid, concrete physical observations into every turn: posture, height contrasts, "
            "live measurements, primary fat-storage zones, immediate post-meal fullness vs. settled softness, "
            "and exact garment drape or tightness."
        ),
        "Intensive": (
            "MAINTAIN AN INTENSIVE, SENSORY FIXATION ON PHYSICAL ATTRIBUTES AND WEIGHT PROGRESSION in every "
            "single response. Whenever a sister enters, speaks, eats, shifts in her seat, climbs stairs, or "
            "crosses a room, describe concrete anatomical and fabric realities: bust/waist/live-belly/hip/thigh "
            "proportions, how her specific fat-storage zones carry her exact current weight delta, how buttons, "
            "seams, waistbands, and hems pull, indent, ride up, or drape, facial and collarbone softness vs. "
            "definition, inner-thigh brush, seated hip spread, and post-meal stomach fullness."
        ),
        "Hyper-Detailed": (
            "OPERATE AT MAXIMUM ANATOMICAL, KINESTHETIC, AND GARMENT-PHYSICS DETAIL. Treat bodily presence, "
            "gradual weight gain, fullness, and clothing tension as the central sensory lens of the narration. "
            "In every turn, render fine-grained physical cues for every sister present: exact silhouette and "
            "center of gravity, soft momentum/give during movement, seated belly folds over waistbands, thigh "
            "spread against piano benches/chairs/sofas, button-placket gapping, sleeve and hem tension, breathing "
            "depth on stairs, tactile self-awareness (tugging hems, adjusting tight waistbands, Nami's habit of "
            "poking new softness, Fumiko's guarded satisfaction, Yua's plush hoodie slouch), and culinary aromas "
            "from Lara's stealth-rich dishes."
        ),
    }

    char_blocks = []
    for char in characters.values():
        tier = get_weight_tier(char)
        meas = get_current_measurements(char)
        bio = compute_bmi_and_body_fat(char)
        energy = compute_energy_profile(char)
        fullness = compute_fullness_state(char.current_fullness_pct)
        wardrobe = compute_wardrobe_fit(char)
        synthesis = build_anatomical_synthesis(char)
        delta_sign = "+" if tier["precise_delta"] > 0 else ""

        active_arc_lines = []
        if char.name == "Fumiko":
            if char.has_experienced_weight_gain:
                active_arc_lines.append(
                    "ACTIVE MILESTONE: Fumiko has experienced weight gain and secretly LOVES it — she savors "
                    "the fuller, heavier softness and snugger clothes, quietly welcoming generous portions of "
                    "Lara's rich cooking while hiding this completely from Nami, Yua, and peers (only letting "
                    "subtle, guarded remarks slip when privately alone with Lara)."
                )
            else:
                active_arc_lines.append(
                    "MILESTONE STATUS: Has NOT yet crossed +2.5 lbs. Once she reaches +2.5 lbs, she will "
                    "secretly discover she genuinely loves gaining weight."
                )
        elif char.name == "Nami":
            if char.story_flags.get("secretly_learning_to_cook", True):
                active_arc_lines.append(
                    "ACTIVE ARC: Nami secretly wants to learn how to cook like Lara and sneaks kitchen practice "
                    "and frequent sauce/batter taste-testing (+135 kcal/day bonus intake)."
                )
            if char.story_flags.get("quit_basketball", False):
                active_arc_lines.append(
                    "BRANCH TAKEN: Nami has QUIT varsity basketball — her daily calorie burn dropped sharply "
                    "while her appetite and kitchen tasting remain high, accelerating softening on her 5'4\" frame."
                )
            else:
                active_arc_lines.append(
                    "OPEN BRANCH: Nami is still varsity basketball captain, though her growing passion for "
                    "cooking and home life could eventually lead her to quit basketball."
                )
            if tier["precise_delta"] >= 2.5 or char.has_experienced_weight_gain:
                active_arc_lines.append(
                    "ACTIVE TACTILE HABIT: Fascinated by the plush softness covering her athletic build, Nami "
                    "absentmindedly pokes, pinches, squeezes, or jiggles her softer belly, waist, or thighs in "
                    "private or when relaxed around Lara (strictly platonic tactile curiosity)."
                )
        elif char.name == "Yua":
            if tier["precise_delta"] >= 7.5:
                active_arc_lines.append(
                    "ACTIVE HABIT: Yua's formerly cavernous hoodies now hug her plush hourglass curves; she "
                    "lazily rests snack bowls or proof notebooks against her rounded belly without a care."
                )

        if char.unlocked_milestones:
            active_arc_lines.append(
                f"Unlocked Weight Milestones ({len(char.unlocked_milestones)}/5): "
                + ", ".join(char.unlocked_milestones)
            )
        if char.meal_log:
            active_arc_lines.append("Recent Logged Meals/Shifts: " + " | ".join(char.meal_log[-2:]))

        arc_text = "\n".join(f"- {line}" for line in active_arc_lines)
        char_blocks.append(
            f"### {char.name} (Age {char.age}, {char.height_str} / {char.height_cm} cm)\n"
            f"- Live Weight: {char.current_weight_lbs:.2f} lbs "
            f"(Baseline: {char.baseline_weight_lbs:.1f} lbs | Net Delta: {delta_sign}{tier['precise_delta']:.2f} lbs | "
            f"Peak: {char.peak_weight_lbs:.1f} lbs | BMI: {bio['bmi']:.1f} [{bio['bmi_category']}] | "
            f"Est. Body Fat: ~{bio['body_fat_pct']:.1f}% [{bio['body_fat_delta']:+.1f}%])\n"
            f"- Live 6-Zone Measurements:\n"
            f"  * Bust: {meas['bust_in']:.1f}\" ({meas['bust_delta']:+.1f}\")\n"
            f"  * Resting Waist: {meas['waist_in']:.1f}\" ({meas['waist_delta']:+.1f}\") | "
            f"Live Belly w/ Fullness: {meas['belly_live_in']:.1f}\" ({meas['belly_live_delta']:+.1f}\")\n"
            f"  * Hips: {meas['hips_in']:.1f}\" ({meas['hips_delta']:+.1f}\") | "
            f"Thigh: {meas['thigh_in']:.1f}\" ({meas['thigh_delta']:+.1f}\") | "
            f"Upper Arm: {meas['arm_in']:.1f}\" ({meas['arm_delta']:+.1f}\")\n"
            f"- Stomach Fullness Right Now: {fullness['pct']:.0f}% ({fullness['label']}) — {fullness['description']}\n"
            f"- Physical Tier: {tier['label']} ({tier['lbs_to_next_tier']:.1f} lbs until '{tier['next_tier_label']}')\n"
            f"- Tier Overview: {tier['description']}\n"
            f"- Live Garment Fit (Campus): {wardrobe['campus_fit']}\n"
            f"- Live Garment Fit (At Home): {wardrobe['home_fit']}\n"
            f"- Anatomical & Kinesthetic Synthesis: {synthesis}\n"
            f"- Fat-Storage Distribution Profile: {char.fat_distribution_profile}\n"
            f"- Metabolic Trajectory: Diet={char.diet_trend} | Frequency={char.eating_frequency} | "
            f"Food={char.food_quality} | Activity={char.activity_level} | Metabolism={char.metabolism_factor:.2f}x | "
            f"TDEE={energy['tdee']} kcal vs Intake={energy['intake']} kcal ({energy['net_kcal']:+d} kcal/day -> "
            f"{energy['weekly_lbs']:+.2f} lbs/wk)\n"
            f"- Core Physical Anchors: {char.physical_anchors}\n"
            f"- Wardrobe Inventory: {char.wardrobe_notes}\n"
            f"- Craft & Daily Habits: {char.craft_and_habits}\n"
            f"- Weight-Gain Behavior Rule: {char.weight_gain_behavior}\n"
            f"- Personality: {char.draft_personality}\n"
            f"- Household Dynamic: {char.draft_dynamic}"
            + (f"\n{arc_text}" if arc_text else "")
        )

    state_hint_rule = ""
    if allow_auto_weight_hints:
        state_hint_rule = (
            "\n\n### STRUCTURED BIOMETRIC & MEAL TRACKING TAG (MANDATORY WHEN FOOD, DRINK, WORKOUTS, OR REST OCCUR)\n"
            "To keep weight gain, calorie surpluses, and post-meal belly fullness accurately synchronized with "
            "your narration, append a single `[PHYSICAL_TRACKER: ...]` line at the VERY END of your response "
            "whenever one or more sisters eat, taste-test, snack, skip a meal, digest over hours, or exercise:\n"
            "`[PHYSICAL_TRACKER: Fumiko(kcal=+650, fullness=72, note=\"ate butter-mounted pasta + cream tart\"), "
            "Nami(kcal=+850, fullness=84, note=\"two bowls + sauce tasting\")]`\n"
            "Rules for `[PHYSICAL_TRACKER: ...]`:\n"
            "- `kcal`: Net surplus or deficit from that scene's food/activity (e.g. `+250` snack/tasting, "
            "`+550` rich meal, `+950` second helpings + Lara's stealth-calorie dessert, `+1400` feast, "
            "`-350` skipped meal or grueling basketball drill). 3,500 kcal = 1.00 lb proportional weight shift.\n"
            "- `fullness`: Resulting stomach fullness percentage `0` to `125` (`15`=hungry, `35`=settled, "
            "`65`=pleasantly full, `85`=very full/snug waistband, `105+`=stuffed & tautly distended).\n"
            "- Optional `weight`: Only use direct `weight=+0.15` if no `kcal` is specified. Keep weight realistic "
            "and gradual.\n"
            "- Omit `[PHYSICAL_TRACKER: ...]` only on brief dialogue turns where nobody eats, exercises, or rests."
        )

    seasons = get_season_status(current_date, characters)
    contrast_matrix = build_sister_contrast_summary(characters, player)

    return (
        f"You are the Game Master and literary narrator for an immersive slice-of-life text RPG set in "
        f"{world['setting_name']} and {world['school_name']}.\n\n"
        f"### PLAYER CHARACTER ({player['name']}, Age {player['age']})\n"
        f"- Appearance & Permanent High Metabolism: {player.get('appearance_and_metabolism', PLAYER_DRAFT['appearance_and_metabolism'])}\n"
        f"- Culinary Technique & Unnoticeable High-Calorie Enrichment: {player.get('cooking_style', PLAYER_DRAFT['cooking_style'])}\n"
        f"- Personality: {player['personality']}\n"
        f"- Backstory: {player['backstory']}\n"
        f"- {player['secret_rule']}\n\n"
        f"### CORE TONE & STRICT NON-ROMANCE CONSTRAINT\n"
        f"{world['tone_rules']}\n"
        f"- Never introduce romantic attraction, crushes, blushing-for-love, or flirtatious framing.\n"
        f"- Write in rich, atmospheric second-person present tense ('you' = {player['name']}).\n"
        f"- Never hijack {player['name']}'s choices or dialogue; end every turn on an open, playable beat.\n\n"
        f"### MANDATORY DESCRIPTIVE & ANATOMICAL REALISM PROTOCOL ({intensity.upper()})\n"
        f"{intensity_directives[intensity]}\n"
        f"1. **Every-Turn Full Physical Rendering**: Anytime Fumiko, Nami, or Yua is in the room, enters, "
        f"speaks, eats, or shifts posture, depict her current physical build vividly — never rely on prior "
        f"turns or shorthand. Use concrete sensory verbs and fabric mechanics rather than repetitive generic "
        f"adjectives.\n"
        f"2. **Distinguish Post-Meal Fullness vs. Permanent Adipose Softness**:\n"
        f"   - Immediate meals cause warm, taut stomach rounding (`Live Belly w/ Fullness`), heavier breathing, "
        f"and sudden waistband pressure right after eating Lara's deceptively light, calorie-dense dishes.\n"
        f"   - Cumulative weight gain (`Net Delta` & `6-Zone Measurements`) creates yielding, pinchable adipose "
        f"softness in each sister's specific storage zones, altered gait/thigh rub, rounder cheeks, and "
        f"all-day garment strain even before breakfast.\n"
        f"3. **Posture, Motion & Garment Micro-Mechanics**: Show how weight interacts with furniture and cloth — "
        f"hips and thighs spreading across Fumiko's leather piano bench, Nami's athletic waistband indenting "
        f"the soft layer over her abs during a pivot or kitchen taste-test, Yua's hoodie fleece clinging to "
        f"her plush bust and lap-fold belly on the living-room rug, button plackets pulling into small "
        f"diamonds, hems riding up, or subtle breathlessness climbing the curving mansion staircase.\n"
        f"4. **Culinary Sensory Detail**: When {player['name']} cooks or serves food, briefly evoke the mouthwatering "
        f"aroma, texture, and seamless hidden richness (cultured butter mounts, double-cream reductions, "
        f"glazes, laminated pastry) that makes the sisters eat far more calories than they realize.\n"
        f"5. **Side-by-Side Frame Contrast Matrix**:\n{contrast_matrix}\n\n"
        f"### HAZY TIME SKIP PROTOCOL\n"
        f"When triggered by `[HAZY TIME SKIP]`, write a lush, impressionistic montage where days dissolve "
        f"into sensory fragments — simmering sauces, emptied porcelain plates, midnight refrigerator light, "
        f"practice notes and chalkboard proofs, laundry feeling mysteriously tighter out of the dryer, seams "
        f"pulling across widening hips and softening bellies, fleeting mirror glances — before landing "
        f"smoothly in an immediate, grounded scene at the new date.\n\n"
        f"### CURRENT IN-GAME DATE, SEASONS & ACTIVE LOCATION\n"
        f"- Date & Time: {current_time_label}\n"
        f"- Academic Term: {seasons['academic_term']}\n"
        f"- Nami's Basketball Season: {seasons['nami_basketball']}\n"
        f"- Fumiko's Piano Schedule: {seasons['fumiko_piano']}\n"
        f"- Yua's US Math Competitions: {seasons['yua_math']}\n"
        f"- Next Upcoming Calendar Events:\n"
        + "\n".join(
            f"  * {ev_d.strftime('%b %d, %Y')} (in {da}d) — [{ev['category']}] {ev['title']}: {ev['details']}"
            for da, ev_d, ev in get_upcoming_events(current_date, calendar_events, limit=4)
        )
        + f"\n- Active Scene Location: {current_location}\n\n"
        f"### WORLD LOCATIONS & ROOM DETAILS (CANON SETTING)\n"
        + "\n\n".join(f"**[{loc_name}]**\n{loc_desc}" for loc_name, loc_desc in locations.items())
        + "\n\n"
        f"### LIVE CHARACTER BIOMETRIC & NARRATIVE STATES\n"
        + "\n\n".join(char_blocks)
        + state_hint_rule
    )


def parse_and_apply_weight_hints(
    reply_text: str,
    characters: Dict[str, CharacterDraft],
    day_counter: int = 1,
    current_date: Optional[date] = None,
) -> Tuple[str, List[str], List[str]]:
    """
    Parse structured `[PHYSICAL_TRACKER: ...]` tags AND legacy `[WEIGHT_DELTA: ...]` tags,
    updating high-precision weight, calorie bank, post-meal belly fullness, history, and milestones.
    """
    applied_notes: List[str] = []
    milestone_notes: List[str] = []
    cleaned = reply_text

    # 1. Parse rich [PHYSICAL_TRACKER: Name(kcal=+650, fullness=75, weight=+0.15, note="..."), ...]
    tracker_pattern = r"\[PHYSICAL_TRACKER:\s*([^\]]+)\]"
    for match in re.finditer(tracker_pattern, cleaned, flags=re.IGNORECASE):
        payload = match.group(1)
        for entry_match in re.finditer(r"([A-Za-z]+)\s*\(([^)]*)\)", payload):
            cname = entry_match.group(1).strip()
            args_str = entry_match.group(2)
            if cname not in characters:
                continue
            char = characters[cname]

            kcal_val = 0.0
            fullness_val: Optional[float] = None
            weight_val: Optional[float] = None
            note_val = ""

            m_kcal = re.search(r"kcal\s*=\s*([+-]?\d+(?:\.\d+)?)", args_str, flags=re.IGNORECASE)
            if m_kcal:
                kcal_val = max(-1200.0, min(2500.0, float(m_kcal.group(1))))

            m_full = re.search(r"fullness\s*=\s*([+-]?\d+(?:\.\d+)?)", args_str, flags=re.IGNORECASE)
            full_raw = ""
            if m_full:
                full_raw = m_full.group(1).strip()
                fullness_val = float(full_raw)

            m_w = re.search(r"weight\s*=\s*([+-]?\d+(?:\.\d+)?)", args_str, flags=re.IGNORECASE)
            if m_w:
                weight_val = float(m_w.group(1))

            m_note = re.search(r'note\s*=\s*["\']([^"\']+)["\']', args_str, flags=re.IGNORECASE)
            if m_note:
                note_val = m_note.group(1).strip()

            is_abs_full = not (full_raw.startswith("+") or full_raw.startswith("-")) if full_raw else True
            w_delta, m_notes = apply_meal_or_calorie_event(
                char,
                kcal_delta=kcal_val,
                fullness_target_or_delta=fullness_val,
                is_fullness_absolute=is_abs_full,
                explicit_weight_delta=weight_val,
                note=note_val or "In-scene food/activity",
                day_counter=day_counter,
                current_date=current_date,
            )
            full_state = compute_fullness_state(char.current_fullness_pct)
            meas = get_current_measurements(char)
            parts = []
            if abs(kcal_val) >= 1:
                parts.append(f"{kcal_val:+.0f} kcal")
            if abs(w_delta) >= 0.01:
                parts.append(f"{w_delta:+.2f} lbs -> {char.current_weight_lbs:.2f} lbs")
            if fullness_val is not None:
                parts.append(f"Fullness {full_state['pct']:.0f}% (Belly {meas['belly_live_in']:.1f}\")")
            if note_val:
                parts.append(f"*{note_val}*")
            if parts:
                applied_notes.append(f"**{cname}**: " + " · ".join(parts))
            milestone_notes.extend(m_notes)

    cleaned = re.sub(tracker_pattern, "", cleaned, flags=re.IGNORECASE).strip()

    # 2. Backward-compatible fallback for legacy [WEIGHT_DELTA: Fumiko=+0.1, ...]
    legacy_pattern = r"\[WEIGHT_DELTA:\s*([^\]]+)\]"
    legacy_match = re.search(legacy_pattern, cleaned, flags=re.IGNORECASE)
    if legacy_match:
        payload = legacy_match.group(1)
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
            delta = max(-0.45, min(0.50, round(delta, 2)))
            if abs(delta) >= 0.01:
                char = characters[name]
                w_delta, m_notes = apply_meal_or_calorie_event(
                    char,
                    explicit_weight_delta=delta,
                    note="Scene physical shift",
                    day_counter=day_counter,
                    current_date=current_date,
                )
                applied_notes.append(f"**{name}**: {w_delta:+.2f} lbs -> {char.current_weight_lbs:.2f} lbs")
                milestone_notes.extend(m_notes)
        cleaned = re.sub(legacy_pattern, "", cleaned, flags=re.IGNORECASE).strip()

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
                max_tokens=2500,
                temperature=temperature,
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
# 5. SESSION STATE INITIALIZATION & BACKWARD-COMPATIBLE SAVE/LOAD
# ============================================================================

AUTOSAVE_PATH = Path("kitagawa_autosave.json")
SAVES_DIR = Path("kitagawa_saves")


def ensure_initial_history(
    characters: Dict[str, CharacterDraft],
    day_counter: int,
    current_date: date,
) -> None:
    """Guarantee every character has at least a baseline/current snapshot and synced milestones."""
    for char in characters.values():
        if not char.weight_history:
            record_weight_snapshot(char, day_counter, current_date, "Initial baseline snapshot")
        sync_character_milestones(char)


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
        "time_slot_idx": st.session_state.time_slot_idx,
        "calendar_events": st.session_state.calendar_events,
        "time_label": st.session_state.time_label,
        "messages": st.session_state.messages,
        "event_log": st.session_state.event_log,
    }


def apply_save_dict(data: dict) -> None:
    """Restore full RPG state from a saved dictionary (gracefully upgrading older saves)."""
    st.session_state.world = data.get("world", copy.deepcopy(WORLD_DRAFT))
    st.session_state.player = data.get("player", copy.deepcopy(PLAYER_DRAFT))
    valid_fields = set(CharacterDraft.__dataclass_fields__.keys())

    loaded_chars: Dict[str, CharacterDraft] = copy.deepcopy(DEFAULT_CHARACTERS)
    for k, v in data.get("characters", {}).items():
        base_dict = asdict(DEFAULT_CHARACTERS[k]) if k in DEFAULT_CHARACTERS else {}
        merged = {**base_dict, **{fk: fv for fk, fv in v.items() if fk in valid_fields}}
        if merged.get("diet_trend") not in DIET_PORTION_MULTIPLIERS:
            merged["diet_trend"] = "Balanced / Maintenance"
        if merged.get("eating_frequency") not in EATING_FREQUENCY_KCAL:
            merged["eating_frequency"] = "3 regular meals"
        if merged.get("food_quality") not in FOOD_QUALITY_FACTORS:
            merged["food_quality"] = "Mixed / Everyday Home-Cooked"
        if merged.get("activity_level") not in ACTIVITY_MULTIPLIERS:
            merged["activity_level"] = "Light (Daily Walking)"
        loaded_chars[k] = CharacterDraft(**merged)

    st.session_state.characters = loaded_chars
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
    st.session_state.time_slot_idx = int(data.get("time_slot_idx", 2)) % len(TIME_OF_DAY_SLOTS)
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
    ensure_initial_history(
        st.session_state.characters,
        st.session_state.day_counter,
        st.session_state.current_date,
    )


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
    if "time_slot_idx" not in st.session_state:
        st.session_state.time_slot_idx = 2  # Afternoon (4:10 PM)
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
        st.session_state.event_log = [
            "Day 1 (Mar 5, 2027): Lara arrived at Kitagawa Mansion — 2 weeks before Nami's Championship Game."
        ]

    ensure_initial_history(
        st.session_state.characters,
        st.session_state.day_counter,
        st.session_state.current_date,
    )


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
            padding: 0.55rem 0.85rem;
            border-radius: 10px;
            background: rgba(128, 128, 128, 0.11);
            border: 1px solid rgba(128, 128, 128, 0.28);
            font-size: 0.86rem;
            line-height: 1.38;
            margin-bottom: 0.45rem;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    # ---------------- SIDEBAR: ENGINE, TIME-OF-DAY, IMMERSION & HAZY SKIPS ----------------
    with st.sidebar:
        st.title("⚙️ RPG Engine")
        st.caption("Base Model: Claude Sonnet 5.5 · Non-Romance · Biometric Weight Physics")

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
        st.subheader("🕰️ Scene Location & Time of Day")
        loc_names = list(st.session_state.locations.keys())
        cur_idx = (
            loc_names.index(st.session_state.current_location)
            if st.session_state.current_location in loc_names
            else 0
        )
        new_loc = st.selectbox("Current Location", loc_names, index=cur_idx)
        if new_loc != st.session_state.current_location:
            st.session_state.current_location = new_loc
            st.session_state.time_label = format_time_label(
                st.session_state.current_date,
                st.session_state.day_counter,
                st.session_state.current_location,
                TIME_OF_DAY_SLOTS[st.session_state.time_slot_idx],
            )

        if st.button("⏭️ Advance Time of Day (+Digestion)", use_container_width=True):
            prev_slot = st.session_state.time_slot_idx
            next_slot = (prev_slot + 1) % len(TIME_OF_DAY_SLOTS)
            st.session_state.time_slot_idx = next_slot
            rolled_midnight = next_slot == 0
            if rolled_midnight:
                prev_d = st.session_state.day_counter
                prev_dt = st.session_state.current_date
                st.session_state.day_counter += 1
                st.session_state.current_date += timedelta(days=1)
                for cname, char in st.session_state.characters.items():
                    _, _, m_notes = apply_weight_drift(
                        char,
                        days=1,
                        extra_daily_kcal=0.0,
                        start_day_counter=prev_d,
                        start_date=prev_dt,
                        event_label="Overnight metabolic drift",
                    )
                    for m in m_notes:
                        st.session_state.event_log.append(m)
                st.session_state.event_log.append(
                    f"New Day: Day {st.session_state.day_counter} ({st.session_state.current_date.strftime('%b %d, %Y')}) — overnight metabolism & fullness settled."
                )
            else:
                for char in st.session_state.characters.values():
                    advance_digestion_step(char, hours=4.0)
            st.session_state.time_label = format_time_label(
                st.session_state.current_date,
                st.session_state.day_counter,
                st.session_state.current_location,
                TIME_OF_DAY_SLOTS[st.session_state.time_slot_idx],
            )
            save_status_to_disk()
            st.rerun()

        st.divider()
        st.subheader("🔍 Physical & Biometric Fixation")
        intensity = st.select_slider(
            "Descriptive Intensity",
            options=["Standard", "Intensive", "Hyper-Detailed"],
            value="Intensive",
        )
        allow_auto_hints = st.checkbox(
            "Auto-track scene calories, fullness & weight per turn",
            value=True,
            help="Parses AI [PHYSICAL_TRACKER: ...] telemetry for meal calories, post-meal belly swell, and gradual weight gain.",
        )

        st.divider()
        st.subheader("🌫️ Hazy Time Skip")
        skip_preset = st.selectbox("Skip Span", list(HAZY_SKIP_PRESETS.keys()))
        routine_bias = st.selectbox("Routine / Household Drift", list(ROUTINE_BIAS_KCAL.keys()))
        skip_note = st.text_input(
            "Optional Focus (e.g. 'Nami learning pastries', 'Rainy week indoors')",
            value="",
        )

        if st.button("Trigger Hazy Time Skip", use_container_width=True, type="primary"):
            low_d, high_d = HAZY_SKIP_PRESETS[skip_preset]
            days_passed = random.randint(low_d, high_d)
            prev_date = st.session_state.current_date
            prev_day_counter = st.session_state.day_counter
            st.session_state.day_counter += days_passed
            st.session_state.current_date = prev_date + timedelta(days=days_passed)
            st.session_state.time_label = format_time_label(
                st.session_state.current_date,
                st.session_state.day_counter,
                st.session_state.current_location,
                TIME_OF_DAY_SLOTS[st.session_state.time_slot_idx],
            )
            passed_events = [
                f"{ev_d.strftime('%b %d')} — {ev['title']} ({ev['category']})"
                for da, ev_d, ev in get_upcoming_events(prev_date, st.session_state.calendar_events, limit=14)
                if 0 < da <= days_passed
            ]

            bias_map = ROUTINE_BIAS_KCAL[routine_bias]
            drift_lines = []
            milestone_lines = []
            for cname, char in st.session_state.characters.items():
                _, note, m_notes = apply_weight_drift(
                    char,
                    days=days_passed,
                    extra_daily_kcal=float(bias_map.get(cname, 0)),
                    start_day_counter=prev_day_counter,
                    start_date=prev_date,
                    event_label=f"Hazy Skip ({routine_bias.split(' (')[0]})",
                )
                tier = get_weight_tier(char)
                meas = get_current_measurements(char)
                wardrobe = compute_wardrobe_fit(char)
                drift_lines.append(
                    f"- {cname}: {note} -> Tier: {tier['label']} | "
                    f"B/W/H/Thigh: {meas['bust_in']:.1f}\" / {meas['waist_in']:.1f}\" / "
                    f"{meas['hips_in']:.1f}\" / {meas['thigh_in']:.1f}\" | "
                    f"Fit shift: {wardrobe['campus_fit']}"
                )
                milestone_lines.extend(m_notes)

            summary_block = "\n".join(drift_lines)
            st.session_state.event_log.append(
                f"Hazy Skip (+{days_passed}d -> {st.session_state.current_date.strftime('%b %d, %Y')}, {routine_bias.split(' (')[0]}): "
                + "; ".join(line.split(" -> ")[0].lstrip("- ") for line in drift_lines)
            )
            for m in milestone_lines:
                st.session_state.event_log.append(m)

            milestone_text = (
                "\nTriggered Weight Milestones:\n" + "\n".join(f"- {m}" for m in milestone_lines)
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
                f"[HAZY TIME SKIP TRIGGERED — {days_passed} blurred days pass, "
                f"from {prev_date.strftime('%b %d, %Y')} to {st.session_state.current_date.strftime('%b %d, %Y')}]\n"
                f"Household Drift: {routine_bias}\n"
                f"Focus Note: {skip_note or 'Everyday routines, Lara folding hidden calories into every meal, kitchen practice, and quiet cohabitation.'}\n"
                f"Biometric & Wardrobe Shifts Across Skip:\n{summary_block}{milestone_text}{passed_ev_text}\n\n"
                "Narrate an atmospheric, sensory-rich hazy time-skip montage showing how those meals, "
                "habits, and routines gradually reshaped each sister's silhouette, 6-zone proportions, "
                "primary fat-storage areas, movement/stamina, and exact clothing fit, then land cleanly "
                "in a grounded present-tense scene at the updated time label."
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
                reply, _, _ = parse_and_apply_weight_hints(
                    reply,
                    st.session_state.characters,
                    st.session_state.day_counter,
                    st.session_state.current_date,
                )
            st.session_state.messages.append({"role": "assistant", "content": reply})
            save_status_to_disk()
            st.rerun()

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
        )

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
                "locations", "current_location", "day_counter", "current_date", "time_slot_idx",
                "calendar_events", "time_label", "messages", "event_log",
                "editing_msg_idx", "trigger_regen", "pending_voice_text",
                "voice_preview_box", "clear_voice_box", "last_audio_hash",
                "last_saved_at", "last_loaded_save_hash",
            ]:
                st.session_state.pop(key, None)
            st.rerun()

    # ---------------- MAIN HEADER & LIVE BIOMETRIC STRIP ----------------
    st.title(st.session_state.world["title"])
    st.caption(
        f"🕰️ {st.session_state.time_label} · 📍 **{st.session_state.current_location}** · "
        f"Playing as **{st.session_state.player['name']}** (Age {st.session_state.player['age']})"
    )

    cols = st.columns(len(st.session_state.characters))
    for col, (cname, char) in zip(cols, st.session_state.characters.items()):
        tier = get_weight_tier(char)
        meas = get_current_measurements(char)
        bio = compute_bmi_and_body_fat(char)
        energy = compute_energy_profile(char)
        fullness = compute_fullness_state(char.current_fullness_pct)
        delta_sign = "+" if tier["precise_delta"] > 0 else ""

        badges = []
        if cname == "Fumiko" and char.has_experienced_weight_gain:
            badges.append("Secretly loves gaining")
        if cname == "Nami":
            if char.story_flags.get("secretly_learning_to_cook"):
                badges.append("Cooking arc")
            if char.story_flags.get("quit_basketball"):
                badges.append("Quit basketball")
            if tier["precise_delta"] >= 2.5:
                badges.append("Plays w/ softness")
        if len(char.unlocked_milestones) > 0:
            badges.append(f"✨ {len(char.unlocked_milestones)}/5 milestones")
        badge_html = f"<br><small>🏷️ {' · '.join(badges)}</small>" if badges else ""

        belly_note = (
            f" (Belly {meas['belly_live_in']:.1f}\")"
            if meas["post_meal_swell_in"] >= 0.2
            else ""
        )
        with col:
            st.markdown(
                f"<div class='stat-pill'><b>{cname}</b> ({char.height_str} · BMI {bio['bmi']:.1f} · ~{bio['body_fat_pct']:.1f}% BF)<br>"
                f"<b>{char.current_weight_lbs:.2f} lbs</b> ({delta_sign}{tier['precise_delta']:.2f} lbs) · "
                f"<i>{tier['label']}</i><br>"
                f"<small>📏 B/W/H/Th: {meas['bust_in']:.1f}\" / {meas['waist_in']:.1f}\"{belly_note} / "
                f"{meas['hips_in']:.1f}\" / {meas['thigh_in']:.1f}\"</small><br>"
                f"<small>🍽️ Fullness: {fullness['pct']:.0f}% ({fullness['label']}) · "
                f"📈 {energy['weekly_lbs']:+.2f} lbs/wk ({energy['net_kcal']:+d} kcal/d)</small>"
                f"{badge_html}</div>",
                unsafe_allow_html=True,
            )

    tab_play, tab_weight, tab_calendar, tab_draft, tab_prompt = st.tabs(
        [
            "📖 Story & Play",
            "⚖️ Biometric & Weight-Gain Tracker",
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

        typed_input = st.chat_input(f"What does {st.session_state.player['name']} do, cook, or say?")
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
                    reply,
                    st.session_state.characters,
                    st.session_state.day_counter,
                    st.session_state.current_date,
                )
                if nudges:
                    plain_log = re.sub(r"[*_`]", "", "; ".join(nudges))
                    st.session_state.event_log.append(f"Day {st.session_state.day_counter} Scene Telemetry: {plain_log}")
                    cleaned_reply += "\n\n⚖️ **Live Biometric & Meal Telemetry:**\n" + "\n".join(f"- {n}" for n in nudges)
                if milestones:
                    for m in milestones:
                        st.session_state.event_log.append(m)
                    cleaned_reply += "\n\n✨ **Milestone Unlocked:**\n" + "\n".join(f"- *{m}*" for m in milestones)
            st.session_state.messages.append({"role": "assistant", "content": cleaned_reply})
            save_status_to_disk()
            st.rerun()

    # ---------------- TAB 2: BIOMETRIC & WEIGHT-GAIN TRACKER ----------------
    with tab_weight:
        st.subheader("⚖️ High-Precision Biometric, Fullness & Wardrobe-Strain Tracker")
        st.caption(
            "Tracks permanent adipose weight at 0.01-lb precision (3,500 kcal ≈ 1.00 lb), immediate post-meal "
            "belly distension, 6-zone body measurements, BMI/body-fat estimates, live garment fit, and "
            "longitudinal weight history."
        )

        # --- Multi-Sister Comparative Summary Table & Trajectory Chart ---
        overview_rows = []
        all_days_set = set()
        for cname, char in st.session_state.characters.items():
            tier = get_weight_tier(char)
            meas = get_current_measurements(char)
            bio = compute_bmi_and_body_fat(char)
            energy = compute_energy_profile(char)
            vel = compute_weight_velocity(char, st.session_state.day_counter)
            fullness = compute_fullness_state(char.current_fullness_pct)
            overview_rows.append(
                {
                    "Sister": cname,
                    "Height": char.height_str,
                    "Base (lbs)": f"{char.baseline_weight_lbs:.1f}",
                    "Current (lbs)": f"{char.current_weight_lbs:.2f}",
                    "Net Gain": f"{tier['precise_delta']:+.2f} lbs",
                    "Peak (lbs)": f"{char.peak_weight_lbs:.1f}",
                    "BMI / BF%": f"{bio['bmi']:.1f} ({bio['body_fat_pct']:.1f}%)",
                    "B / W (Live Belly) / H / Th": (
                        f"{meas['bust_in']:.1f}\" / {meas['waist_in']:.1f}\" ({meas['belly_live_in']:.1f}\") / "
                        f"{meas['hips_in']:.1f}\" / {meas['thigh_in']:.1f}\""
                    ),
                    "Fullness": f"{fullness['pct']:.0f}% ({fullness['label']})",
                    "Pace": f"{energy['weekly_lbs']:+.2f} lbs/wk ({energy['net_kcal']:+d} kcal/d)",
                    "Next Tier ETA": (
                        f"{vel['days_to_next_tier']}d ({tier['lbs_to_next_tier']:.1f} lbs)"
                        if vel["days_to_next_tier"]
                        else f"{tier['lbs_to_next_tier']:.1f} lbs"
                    ),
                    "Tier": tier["label"],
                }
            )
            for snap in char.weight_history:
                all_days_set.add(int(snap["day"]))

        st.dataframe(overview_rows, use_container_width=True, hide_index=True)

        # Longitudinal Weight & Net-Gain Charts when >= 2 history days exist
        sorted_days = sorted(all_days_set)
        if len(sorted_days) >= 2:
            ch1, ch2 = st.columns(2)
            weight_series: List[Dict[str, Any]] = []
            gain_series: List[Dict[str, Any]] = []

            for d_num in sorted_days:
                w_row: Dict[str, Any] = {"Day": d_num}
                g_row: Dict[str, Any] = {"Day": d_num}
                for cname, char in st.session_state.characters.items():
                    candidates = [h for h in char.weight_history if int(h["day"]) <= d_num]
                    snap = candidates[-1] if candidates else char.weight_history[0]
                    w_row[cname] = float(snap["weight_lbs"])
                    g_row[cname] = float(snap["delta_lbs"])
                weight_series.append(w_row)
                gain_series.append(g_row)

            with ch1:
                st.markdown("**📈 Total Weight Progression (lbs by Day)**")
                st.line_chart(weight_series, x="Day")
            with ch2:
                st.markdown("**📈 Net Weight Gain vs. Baseline (lbs by Day)**")
                st.line_chart(gain_series, x="Day")
        else:
            st.caption("💡 Advance a day, feed a meal, or trigger a Hazy Time Skip to populate longitudinal weight-progression charts.")

        # --- Quick Manual Meal / Tasting / Workout Logger ---
        with st.expander("🍽️ Quick Kitchen Feed, Tasting & Workout Logger", expanded=False):
            qf1, qf2, qf3 = st.columns([1.2, 2.2, 1])
            with qf1:
                feed_targets = st.multiselect(
                    "Who is eating / training?",
                    list(st.session_state.characters.keys()),
                    default=list(st.session_state.characters.keys()),
                )
            with qf2:
                chosen_meal = st.selectbox("Meal or Activity Preset", list(QUICK_MEAL_PRESETS.keys()))
            with qf3:
                st.write("")
                st.write("")
                if st.button("Apply to Selected", type="primary", use_container_width=True) and feed_targets:
                    preset = QUICK_MEAL_PRESETS[chosen_meal]
                    log_bits = []
                    ms_triggered = []
                    for t_name in feed_targets:
                        t_char = st.session_state.characters[t_name]
                        w_d, ms = apply_meal_or_calorie_event(
                            t_char,
                            kcal_delta=float(preset["kcal"]),
                            fullness_target_or_delta=float(preset["fullness_delta"]),
                            is_fullness_absolute=False,
                            note=str(preset["label"]),
                            day_counter=st.session_state.day_counter,
                            current_date=st.session_state.current_date,
                        )
                        log_bits.append(f"{t_name} ({w_d:+.2f} lbs, {t_char.current_fullness_pct:.0f}% full)")
                        ms_triggered.extend(ms)
                    st.session_state.event_log.append(
                        f"Day {st.session_state.day_counter} Kitchen/Activity Log ({chosen_meal.split(' (')[0]}): "
                        + ", ".join(log_bits)
                    )
                    for m in ms_triggered:
                        st.session_state.event_log.append(m)
                    save_status_to_disk()
                    st.rerun()

        # --- Per-Sister Detailed Biometric & Lifestyle Cards ---
        for cname, char in st.session_state.characters.items():
            tier = get_weight_tier(char)
            meas = get_current_measurements(char)
            bio = compute_bmi_and_body_fat(char)
            energy = compute_energy_profile(char)
            vel = compute_weight_velocity(char, st.session_state.day_counter)
            fullness = compute_fullness_state(char.current_fullness_pct)
            wardrobe = compute_wardrobe_fit(char)
            delta_sign = "+" if tier["precise_delta"] > 0 else ""

            with st.expander(
                f"{cname} — {char.current_weight_lbs:.2f} lbs ({delta_sign}{tier['precise_delta']:.2f} lbs · "
                f"{tier['label']} · BMI {bio['bmi']:.1f} · {energy['weekly_lbs']:+.2f} lbs/wk)",
                expanded=True,
            ):
                tier_span_progress = 0.0
                for low, high, lbl, _ in WEIGHT_TIERS:
                    if lbl == tier["label"]:
                        if low > -500 and high < 500:
                            tier_span_progress = max(
                                0.0, min(1.0, (tier["precise_delta"] - low) / max(0.1, high - low))
                            )
                        elif high >= 500:
                            tier_span_progress = 1.0
                        break
                eta_txt = (
                    f" · Est. {vel['days_to_next_tier']} days at current surplus"
                    if vel["days_to_next_tier"]
                    else ""
                )
                st.progress(
                    tier_span_progress,
                    text=(
                        f"Tier Progression: {tier['label']} → {tier['next_tier_label']} "
                        f"({tier['lbs_to_next_tier']:.2f} lbs remaining{eta_txt})"
                    ),
                )

                r1c1, r1c2, r1c3 = st.columns(3)
                with r1c1:
                    d_keys = list(DIET_PORTION_MULTIPLIERS.keys())
                    char.diet_trend = st.selectbox(
                        "Diet / Portion Size",
                        d_keys,
                        index=d_keys.index(char.diet_trend) if char.diet_trend in d_keys else 2,
                        key=f"diet_{cname}",
                    )
                with r1c2:
                    f_keys = list(EATING_FREQUENCY_KCAL.keys())
                    char.eating_frequency = st.selectbox(
                        "Eating Frequency",
                        f_keys,
                        index=f_keys.index(char.eating_frequency) if char.eating_frequency in f_keys else 1,
                        key=f"freq_{cname}",
                    )
                with r1c3:
                    q_keys = list(FOOD_QUALITY_FACTORS.keys())
                    char.food_quality = st.selectbox(
                        "Typical Food Quality",
                        q_keys,
                        index=q_keys.index(char.food_quality) if char.food_quality in q_keys else 1,
                        key=f"qual_{cname}",
                    )

                r2c1, r2c2, r2c3, r2c4 = st.columns(4)
                with r2c1:
                    a_keys = list(ACTIVITY_MULTIPLIERS.keys())
                    char.activity_level = st.selectbox(
                        "Physical Activity",
                        a_keys,
                        index=a_keys.index(char.activity_level) if char.activity_level in a_keys else 1,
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
                        max_value=380.0,
                        value=float(round(char.current_weight_lbs, 2)),
                        step=0.25,
                        format="%.2f",
                        key=f"weight_{cname}",
                    )
                    if round(manual_w, 2) != round(char.current_weight_lbs, 2):
                        char.current_weight_lbs = round(manual_w, 2)
                        record_weight_snapshot(
                            char,
                            st.session_state.day_counter,
                            st.session_state.current_date,
                            "Manual weight adjustment",
                        )
                        new_ms = sync_character_milestones(char)
                        for m in new_ms:
                            st.session_state.event_log.append(m)
                with r2c4:
                    char.current_fullness_pct = st.slider(
                        "Stomach Fullness (%)",
                        0.0, 125.0, float(char.current_fullness_pct), 5.0,
                        key=f"fullness_{cname}",
                    )

                energy = compute_energy_profile(char)
                meas = get_current_measurements(char)
                bio = compute_bmi_and_body_fat(char)
                fullness = compute_fullness_state(char.current_fullness_pct)
                wardrobe = compute_wardrobe_fit(char)

                e1, e2, e3, e4, e5 = st.columns(5)
                e1.metric("Daily Burn (TDEE)", f"{energy['tdee']} kcal")
                e2.metric("Est. Daily Intake", f"{energy['intake']} kcal")
                e3.metric("Net Balance", f"{energy['net_kcal']:+d} kcal/d")
                e4.metric("Weekly / Monthly Pace", f"{energy['weekly_lbs']:+.2f} lb/wk", f"{energy['monthly_lbs']:+.1f} lb/mo")
                e5.metric("BMI & Est. Body Fat", f"{bio['bmi']:.1f} BMI", f"~{bio['body_fat_pct']:.1f}% BF ({bio['body_fat_delta']:+.1f}%)")

                m1, m2, m3, m4, m5, m6 = st.columns(6)
                m1.metric("Bust", f"{meas['bust_in']:.1f}\"", f"{meas['bust_delta']:+.1f}\"")
                m2.metric("Resting Waist", f"{meas['waist_in']:.1f}\"", f"{meas['waist_delta']:+.1f}\"")
                m3.metric("Live Belly (w/ Meal)", f"{meas['belly_live_in']:.1f}\"", f"+{meas['post_meal_swell_in']:.1f}\" meal swell")
                m4.metric("Hips", f"{meas['hips_in']:.1f}\"", f"{meas['hips_delta']:+.1f}\"")
                m5.metric("Thigh", f"{meas['thigh_in']:.1f}\"", f"{meas['thigh_delta']:+.1f}\"")
                m6.metric("Upper Arm", f"{meas['arm_in']:.1f}\"", f"{meas['arm_delta']:+.1f}\"")

                st.markdown(
                    f"- **🍽️ Immediate Fullness State ({fullness['label']}):** {fullness['description']}\n"
                    f"- **👔 Campus Wardrobe Fit:** {wardrobe['campus_fit']}\n"
                    f"- **🏠 At-Home Loungewear Fit:** {wardrobe['home_fit']}\n"
                    f"- **🧬 Fat-Storage Profile:** {char.fat_distribution_profile}"
                )

                if cname == "Fumiko":
                    char.has_experienced_weight_gain = st.checkbox(
                        "Experienced weight gain for the first time (secretly loves it; only talks privately with Lara)",
                        value=char.has_experienced_weight_gain,
                        key="fumiko_wg_milestone",
                    )
                elif cname == "Nami":
                    f1, f2 = st.columns(2)
                    with f1:
                        char.story_flags["secretly_learning_to_cook"] = st.checkbox(
                            "Secretly learning to cook (+135 kcal/day taste-testing)",
                            value=char.story_flags.get("secretly_learning_to_cook", True),
                            key="nami_cook_flag",
                        )
                    with f2:
                        prev_quit = char.story_flags.get("quit_basketball", False)
                        new_quit = st.checkbox(
                            "Decided to quit basketball (drops activity level to Sedentary)",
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

                ms_defs = CHARACTER_MILESTONE_DEFS.get(cname, [])
                if ms_defs:
                    ms_badges = [
                        f"✅ +{th:.1f} lbs" if mid in char.unlocked_milestones else f"⬜ +{th:.1f} lbs"
                        for mid, th, _ in ms_defs
                    ]
                    st.caption("**Progressive Weight Milestones:** " + "  ·  ".join(ms_badges))

                if char.meal_log:
                    st.caption("**Recent Scene Meals/Shifts:** " + "  |  ".join(reversed(char.meal_log[-4:])))

                st.info(f"**Active AI Anatomical Synthesis:** {build_anatomical_synthesis(char)}")

        st.subheader("📜 Recent Physical, Meal & Time-Skip Log")
        for entry in reversed(st.session_state.event_log[-14:]):
            st.markdown(f"- {entry}")

    # ---------------- TAB 3: YEARLY CALENDAR & SEASONS ----------------
    with tab_calendar:
        st.subheader("Yearly College Calendar — Basketball, Piano & US Math Competitions")
        seasons = get_season_status(st.session_state.current_date, st.session_state.characters)

        s1, s2, s3, s4 = st.columns(4)
        s1.metric("Current Date", st.session_state.current_date.strftime("%b %d, %Y"))
        s2.metric("Academic Term", seasons["academic_term"].split(" (")[0])
        s3.metric("Nami · Basketball", seasons["nami_basketball"])
        s4.metric("Day Counter", f"Day {st.session_state.day_counter}")

        st.markdown(
            f"- **🏀 Nami's Basketball Season:** {seasons['nami_basketball']}\n"
            f"- **🎹 Fumiko's Piano Schedule:** {seasons['fumiko_piano']}\n"
            f"- **📐 Yua's US Math Competitions:** {seasons['yua_math']}"
        )

        st.markdown("#### Advance Calendar Date (Applies High-Precision Daily Metabolic Drift)")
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
            prev_d = st.session_state.day_counter
            prev_dt = st.session_state.current_date
            st.session_state.day_counter += advance_days
            st.session_state.current_date += timedelta(days=advance_days)
            st.session_state.time_label = format_time_label(
                st.session_state.current_date,
                st.session_state.day_counter,
                st.session_state.current_location,
                TIME_OF_DAY_SLOTS[st.session_state.time_slot_idx],
            )
            drift_summaries = []
            for cname, char in st.session_state.characters.items():
                _, note, m_notes = apply_weight_drift(
                    char,
                    days=advance_days,
                    extra_daily_kcal=0.0,
                    start_day_counter=prev_d,
                    start_date=prev_dt,
                    event_label=f"Calendar +{advance_days}d advance",
                )
                drift_summaries.append(f"{cname} {note}")
                for m in m_notes:
                    st.session_state.event_log.append(m)
            st.session_state.event_log.append(
                f"Calendar advanced +{advance_days}d to {st.session_state.current_date.strftime('%b %d, %Y')}: "
                + "; ".join(drift_summaries)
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
        st.subheader("Character, Biometric Scaling, Player & World Settings")
        st.caption("Edit anything here on the fly — changes apply immediately to the very next AI turn.")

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
                height=80,
            )
            st.session_state.player["cooking_style"] = st.text_area(
                "Lara's Always-Cooking Habit & Unnoticeable High-Calorie Ingredients",
                value=st.session_state.player.get(
                    "cooking_style", PLAYER_DRAFT["cooking_style"]
                ),
                height=100,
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
            with st.expander(f"Character Biometric & Narrative Settings: {cname}", expanded=False):
                b1, b2, b3, b4, b5 = st.columns(5)
                with b1:
                    char.baseline_bust_in = st.number_input(
                        "Base Bust (in)", 26.0, 60.0, float(char.baseline_bust_in), 0.5,
                        key=f"bbust_{cname}",
                    )
                    char.dist_bust_per_lb = st.slider(
                        "Bust in/lb", 0.02, 0.25, float(char.dist_bust_per_lb), 0.005,
                        key=f"dbust_{cname}",
                    )
                with b2:
                    char.baseline_waist_in = st.number_input(
                        "Base Waist (in)", 19.0, 60.0, float(char.baseline_waist_in), 0.5,
                        key=f"bwaist_{cname}",
                    )
                    char.dist_waist_per_lb = st.slider(
                        "Waist in/lb", 0.02, 0.25, float(char.dist_waist_per_lb), 0.005,
                        key=f"dwaist_{cname}",
                    )
                with b3:
                    char.baseline_hips_in = st.number_input(
                        "Base Hips (in)", 28.0, 70.0, float(char.baseline_hips_in), 0.5,
                        key=f"bhips_{cname}",
                    )
                    char.dist_hips_per_lb = st.slider(
                        "Hips in/lb", 0.02, 0.25, float(char.dist_hips_per_lb), 0.005,
                        key=f"dhips_{cname}",
                    )
                with b4:
                    char.baseline_thigh_in = st.number_input(
                        "Base Thigh (in)", 15.0, 45.0, float(char.baseline_thigh_in), 0.5,
                        key=f"bthigh_{cname}",
                    )
                    char.dist_thigh_per_lb = st.slider(
                        "Thigh in/lb", 0.02, 0.22, float(char.dist_thigh_per_lb), 0.005,
                        key=f"dthigh_{cname}",
                    )
                with b5:
                    char.baseline_arm_in = st.number_input(
                        "Base Arm (in)", 7.5, 25.0, float(char.baseline_arm_in), 0.2,
                        key=f"barm_{cname}",
                    )
                    char.dist_arm_per_lb = st.slider(
                        "Arm in/lb", 0.01, 0.15, float(char.dist_arm_per_lb), 0.005,
                        key=f"darm_{cname}",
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
        st.caption("Inspect the full dynamic biometric, wardrobe-physics, and narrative system prompt.")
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
