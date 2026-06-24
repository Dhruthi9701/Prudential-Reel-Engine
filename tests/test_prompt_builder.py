# tests/test_prompt_builder.py
# Unit tests for the prompt builder and brand config.
# These prove the brand injection layer works correctly —
# the most unique part of this project.
#
# Run:  pytest tests/ -v

import sys
import os

# Add project root to path so imports resolve
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from src.brand.brand_config import (
    PRUDENTIAL_BRAND,
    get_color,
    get_tone_string,
    get_visual_style_string,
    get_avoid_string,
)
from src.prompt.prompt_builder import build_video_prompt, validate_idea, get_prompt_preview


# ═══════════════════════════════════════════════════════════
# Brand config tests
# ═══════════════════════════════════════════════════════════

class TestBrandConfig:

    def test_brand_has_required_keys(self):
        required = ["name", "tagline", "mission", "colors", "tone", "visual_style", "avoid", "video_format"]
        for key in required:
            assert key in PRUDENTIAL_BRAND, f"Missing brand key: {key}"

    def test_primary_red_is_correct(self):
        """Prudential's signature color — sourced from prudentialplc.com."""
        assert PRUDENTIAL_BRAND["colors"]["primary_red"] == "#ED1C24"

    def test_video_format_is_portrait(self):
        """Reels must be 9:16 portrait — not 16:9 landscape."""
        assert PRUDENTIAL_BRAND["video_format"]["aspect_ratio"] == "9:16"

    def test_video_duration_is_reasonable(self):
        duration = PRUDENTIAL_BRAND["video_format"]["duration_seconds"]
        assert 5 <= duration <= 30, f"Duration {duration}s is out of range"

    def test_tone_is_non_empty_list(self):
        assert isinstance(PRUDENTIAL_BRAND["tone"], list)
        assert len(PRUDENTIAL_BRAND["tone"]) > 0

    def test_visual_style_is_non_empty_list(self):
        assert isinstance(PRUDENTIAL_BRAND["visual_style"], list)
        assert len(PRUDENTIAL_BRAND["visual_style"]) > 0

    def test_avoid_list_has_items(self):
        assert isinstance(PRUDENTIAL_BRAND["avoid"], list)
        assert len(PRUDENTIAL_BRAND["avoid"]) > 0

    def test_get_color_returns_hex(self):
        red = get_color("primary_red")
        assert red.startswith("#")
        assert len(red) == 7

    def test_get_tone_string_is_comma_joined(self):
        tone = get_tone_string()
        assert isinstance(tone, str)
        assert "," in tone

    def test_get_visual_style_string_is_comma_joined(self):
        style = get_visual_style_string()
        assert isinstance(style, str)
        assert "," in style


# ═══════════════════════════════════════════════════════════
# Input validation tests
# ═══════════════════════════════════════════════════════════

class TestValidateIdea:

    def test_valid_idea_passes(self):
        ok, err = validate_idea("a family planning their future together")
        assert ok is True
        assert err == ""

    def test_empty_string_fails(self):
        ok, err = validate_idea("")
        assert ok is False
        assert "enter" in err.lower()

    def test_whitespace_only_fails(self):
        ok, err = validate_idea("   ")
        assert ok is False

    def test_too_short_fails(self):
        ok, err = validate_idea("hi")
        assert ok is False
        assert "short" in err.lower()

    def test_too_long_fails(self):
        ok, err = validate_idea("x" * 401)
        assert ok is False
        assert "long" in err.lower()

    def test_exactly_400_chars_passes(self):
        ok, err = validate_idea("a" * 400)
        assert ok is True

    def test_blocked_word_fails(self):
        ok, err = validate_idea("violent action scene for insurance ad")
        assert ok is False

    def test_none_like_input_fails(self):
        ok, err = validate_idea(None)
        assert ok is False


# ═══════════════════════════════════════════════════════════
# Prompt builder tests
# ═══════════════════════════════════════════════════════════

class TestBuildVideoPrompt:

    def test_returns_required_keys(self):
        result = build_video_prompt("a family planning their future")
        assert "prompt" in result
        assert "negative_prompt" in result
        assert "aspect_ratio" in result
        assert "duration" in result
        assert "resolution" in result

    def test_prompt_contains_user_idea(self):
        idea = "a family celebrating a new home"
        result = build_video_prompt(idea)
        assert idea in result["prompt"]

    def test_prompt_contains_prudential_red(self):
        result = build_video_prompt("financial security scene")
        assert "#ED1C24" in result["prompt"]

    def test_prompt_mentions_prudential(self):
        result = build_video_prompt("health and wellness day")
        assert "Prudential" in result["prompt"]

    def test_aspect_ratio_is_portrait(self):
        result = build_video_prompt("retirement planning scene")
        assert result["aspect_ratio"] == "9:16"

    def test_negative_prompt_is_non_empty(self):
        result = build_video_prompt("a community event")
        assert len(result["negative_prompt"]) > 10

    def test_negative_prompt_contains_avoid_terms(self):
        result = build_video_prompt("young professional saving money")
        assert "low quality" in result["negative_prompt"]

    def test_get_prompt_preview_returns_string(self):
        preview = get_prompt_preview("a couple planning retirement")
        assert isinstance(preview, str)
        assert len(preview) > 50

    def test_get_prompt_preview_invalid_idea(self):
        preview = get_prompt_preview("")
        assert "Invalid" in preview
