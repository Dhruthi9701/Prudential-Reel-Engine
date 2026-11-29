# src/prompt/prompt_builder.py
# The "secret sauce" — wraps any user idea with Prudential brand context
# before sending it to Veo. This is what makes the output branded, not generic.
#
# Architecture:
#   User idea → validate_idea() → build_video_prompt() → dict → video_generator.py

import re

from src.brand.brand_config import (
    PRUDENTIAL_BRAND,
    get_tone_string,
    get_visual_style_string,
    get_avoid_string,
)

_BLOCKED_TERMS = (
    "violence",
    "violent",
    "weapon",
    "weapons",
    "blood",
    "bloodshed",
    "gore",
    "nsfw",
    "explicit",
    "hate",
    "hateful",
)
_BLOCKED_PATTERN = re.compile(
    r"\b(" + "|".join(re.escape(term) for term in _BLOCKED_TERMS) + r")\b",
    re.IGNORECASE,
)


# ── Public API ────────────────────────────────────────────────────────────────

def build_video_prompt(user_idea: str) -> dict:
    """
    Wraps a raw marketing idea with Prudential brand context.

    This function is the core brand-enforcement layer. The user types a simple
    idea; this function turns it into a fully-branded Veo prompt that
    automatically enforces Prudential's visual identity, tone, and style.

    Args:
        user_idea: Plain text idea, e.g. "a family planning their future"

    Returns:
        dict with keys: prompt, negative_prompt, aspect_ratio, duration, resolution
    """
    brand  = PRUDENTIAL_BRAND
    visual = get_visual_style_string()
    tone   = get_tone_string()
    avoid  = get_avoid_string()
    red    = brand["colors"]["primary_red"]

    prompt = (
        f"{user_idea.strip()}. "
        f"Visual style: {visual}. "
        f"Color palette: dominated by Prudential signature red {red}, "
        f"clean white backgrounds, and warm neutral tones. "
        f"Tone: {tone}. "
        f"This is branded content for Prudential PLC — Asia and Africa markets. "
        f"Short-form vertical portrait video, 9:16 aspect ratio, cinematic quality. "
        f"Professional insurance brand aesthetic. "
        f"Subtle Prudential red accent visible in the frame — "
        f"clothing, a graphic element, or environmental color. "
        f"End frame implies trust, protection, and optimism."
    )

    negative_prompt = (
        avoid
        + ", low quality, blurry, overexposed, dark gloomy mood, "
          "horror aesthetic, violence, off-brand colors, cluttered frame, "
          "amateur footage, shaky camera, fast cuts, jarring transitions"
    )

    return {
        "prompt":          prompt,
        "negative_prompt": negative_prompt,
        "aspect_ratio":    brand["video_format"]["aspect_ratio"],
        "duration":        brand["video_format"]["duration_seconds"],
        "resolution":      brand["video_format"]["resolution"],
    }


def validate_idea(user_idea: str) -> tuple[bool, str]:
    """
    Validates user input before sending to the API.

    Returns:
        (True, "") if valid
        (False, error_message) if invalid
    """
    if not isinstance(user_idea, str) or not user_idea.strip():
        return False, "Please enter a marketing idea."

    stripped = user_idea.strip()

    if len(stripped) < 5:
        return False, "Idea too short — be a bit more descriptive."

    if len(stripped) > 400:
        return False, f"Idea too long ({len(stripped)} chars) — keep it under 400 characters."

    # Block obviously off-brand content using word-boundary matching
    if _BLOCKED_PATTERN.search(stripped):
        return False, "That idea doesn't align with Prudential's brand guidelines."

    return True, ""


def get_prompt_preview(user_idea: str) -> str:
    """
    Returns just the positive prompt string — useful for showing users
    what will be sent to the AI before they commit.

    Args:
        user_idea: Raw user input

    Returns:
        The full branded prompt string
    """
    is_valid, error = validate_idea(user_idea)
    if not is_valid:
        return f"[Invalid input: {error}]"
    return build_video_prompt(user_idea)["prompt"]
