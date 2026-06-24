# src/brand/brand_config.py
# Prudential PLC Brand Guidelines — single source of truth for the entire project.
# Source: https://www.prudentialplc.com/en/about-us/our-purpose-and-mission/
#
# Every prompt, every video style, every UI color inherits from here.
# Change this file → the whole system updates automatically.

PRUDENTIAL_BRAND = {
    "name": "Prudential PLC",
    "tagline": "For every life, we are partners. For every future, we are protectors.",
    "mission": (
        "To be the most trusted partner and protector for this generation "
        "and generations to come, by providing simple and accessible "
        "financial and health solutions."
    ),

    # ── Colors ────────────────────────────────────────────────────────────────
    # Sourced from prudentialplc.com — Prudential red is the hero color.
    "colors": {
        "primary_red": "#ED1C24",       # Prudential signature red
        "white":       "#FFFFFF",
        "dark":        "#1A1A1A",
        "light_gray":  "#F5F5F5",
        "mid_gray":    "#666666",
    },

    # ── Voice & tone ──────────────────────────────────────────────────────────
    "tone": [
        "warm and human",
        "trustworthy and reliable",
        "empowering and optimistic",
        "clear and accessible — never jargon-heavy",
    ],

    # ── Visual style ──────────────────────────────────────────────────────────
    "visual_style": [
        "clean backgrounds — white or soft light gray",
        "diverse Asian and African faces — real people, real moments",
        "aspirational lifestyle scenes — families, health, financial security",
        "natural warm lighting — never harsh studio flash",
        "Prudential red (#ED1C24) as the key accent color",
        "minimal on-screen text — let the visual speak",
        "professional yet approachable — never cold or overly corporate",
        "smooth camera movement — gentle push-ins or slow pans",
    ],

    # ── What to avoid ─────────────────────────────────────────────────────────
    "avoid": [
        "generic stock footage feel",
        "cold or overly corporate visuals",
        "off-brand colors or clashing hues",
        "cluttered or text-heavy frames",
        "anything alarming, untrustworthy, or fear-inducing",
        "fast cuts or aggressive editing",
    ],

    # ── Output format defaults ────────────────────────────────────────────────
    "video_format": {
        "aspect_ratio":     "9:16",   # Portrait — Reels / Shorts native format
        "duration_seconds": 8,         # Veo max per generation
        "resolution":       "720p",
    },

    # ── Brand-safe topics (for input validation suggestions) ──────────────────
    "brand_safe_themes": [
        "financial planning and security",
        "family and community",
        "health and wellness",
        "retirement and future goals",
        "life insurance and protection",
        "hope and empowerment",
    ],
}


def get_color(name: str) -> str:
    """Convenience helper — returns a Prudential hex color by name."""
    return PRUDENTIAL_BRAND["colors"].get(name, "#ED1C24")


def get_tone_string() -> str:
    """Returns tone list as a comma-joined string for prompt injection."""
    return ", ".join(PRUDENTIAL_BRAND["tone"])


def get_visual_style_string() -> str:
    """Returns visual style list as a comma-joined string for prompt injection."""
    return ", ".join(PRUDENTIAL_BRAND["visual_style"])


def get_avoid_string() -> str:
    """Returns avoid list as a comma-joined string for negative prompt."""
    return ", ".join(PRUDENTIAL_BRAND["avoid"])
