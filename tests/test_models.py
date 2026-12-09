"""Tests for strict Pydantic v2 models and YAML/frontmatter parsing."""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from learning_os.models import (
    ConceptFrontmatter,
    CurriculumModule,
    CurriculumPhase,
    CurriculumPlan,
    LearnerProfile,
    LearningState,
)
from learning_os.parser import (
    ParseError,
    count_file_lines,
    dump_markdown_frontmatter,
    load_yaml_file,
    parse_markdown_frontmatter,
)


def _valid_profile_data() -> dict[str, Any]:
    return {
        "north_star": "LLM Core & Research Engineer",
        "background": "Backend engineer transitioning to LLM internals",
        "hardware": "NVIDIA GeForce RTX 5060 Laptop GPU, 8GB VRAM",
        "weekly_hours": 10,
        "tutor_style": "balanced",
        "public_repo": True,
    }


def _valid_state_data() -> dict[str, Any]:
    return {
        "updated_at": date(2026, 12, 9),
        "active_phase": "phase-1-foundations",
        "active_module": "p1-m1-autograd",
        "active_lab": "labs/01-foundations",
        "next_action": "Implement scalar Value class with backward pass",
        "blocked_on": [],
        "recent_focus": ["autograd", "backpropagation"],
        "pending_reviews": ["autograd"],
    }


def _valid_plan_data() -> dict[str, Any]:
    return {
        "track_name": "LLM Core & Research",
        "phases": [
            {
                "id": "phase-1-foundations",
                "title": "Neural Nets & PyTorch Core",
                "modules": [
                    {
                        "id": "p1-m1-autograd",
                        "title": "Scalar Autograd (micrograd)",
                        "status": "active",
                        "primary_source": "Karpathy micrograd",
                        "lab_dir": "labs/01-foundations",
                        "target_concepts": ["autograd", "backpropagation"],
                        "definition_of_done": "Pass gradient checks against PyTorch",
                    }
                ],
            }
        ],
    }


def _valid_concept_data() -> dict[str, Any]:
    return {
        "id": "cross-entropy-loss",
        "title": "Cross-Entropy Loss",
        "category": "concepts",
        "summary": "Measures divergence between predicted class probabilities and ground truth.",
        "prerequisites": ["autograd", "backpropagation"],
        "mastery": "exposed",
        "confidence": 3,
        "last_reviewed": date(2026, 12, 8),
        "next_review": date(2026, 12, 11),
        "misconceptions": ["Confusing logits with probabilities"],
        "lab_refs": ["labs/01-foundations/README.md"],
        "sources": ["Karpathy makemore"],
    }


class TestLearnerProfile:
    def test_valid_profile(self) -> None:
        profile = LearnerProfile.model_validate(_valid_profile_data())
        assert profile.north_star == "LLM Core & Research Engineer"
        assert profile.tutor_style == "balanced"
        assert profile.public_repo is True

    def test_extra_field_rejected(self) -> None:
        data = _valid_profile_data()
        data["unexpected"] = "nope"
        with pytest.raises(ValidationError):
            LearnerProfile.model_validate(data)

    def test_invalid_tutor_style_rejected(self) -> None:
        data = _valid_profile_data()
        data["tutor_style"] = "passive"
        with pytest.raises(ValidationError):
            LearnerProfile.model_validate(data)

    def test_frozen_model_rejects_mutation(self) -> None:
        profile = LearnerProfile.model_validate(_valid_profile_data())
        with pytest.raises(ValidationError):
            profile.weekly_hours = 20


class TestLearningState:
    def test_valid_state(self) -> None:
        state = LearningState.model_validate(_valid_state_data())
        assert state.updated_at == date(2026, 12, 9)
        assert state.active_module == "p1-m1-autograd"

    def test_recent_focus_max_five(self) -> None:
        data = _valid_state_data()
        data["recent_focus"] = ["a", "b", "c", "d", "e"]
        state = LearningState.model_validate(data)
        assert len(state.recent_focus) == 5

        data["recent_focus"] = ["a", "b", "c", "d", "e", "f"]
        with pytest.raises(ValidationError):
            LearningState.model_validate(data)

    def test_invalid_date_rejected(self) -> None:
        data = _valid_state_data()
        data["updated_at"] = "2026-02-30"
        with pytest.raises(ValidationError):
            LearningState.model_validate(data)

    def test_extra_field_rejected(self) -> None:
        data = _valid_state_data()
        data["journal_entry"] = "not allowed"
        with pytest.raises(ValidationError):
            LearningState.model_validate(data)


class TestCurriculumPlan:
    def test_valid_plan(self) -> None:
        plan = CurriculumPlan.model_validate(_valid_plan_data())
        assert plan.track_name == "LLM Core & Research"
        assert len(plan.phases) == 1
        assert isinstance(plan.phases[0], CurriculumPhase)
        assert isinstance(plan.phases[0].modules[0], CurriculumModule)

    def test_invalid_module_status_rejected(self) -> None:
        data = _valid_plan_data()
        data["phases"][0]["modules"][0]["status"] = "in-progress"
        with pytest.raises(ValidationError):
            CurriculumPlan.model_validate(data)

    def test_duplicate_phase_ids_rejected(self) -> None:
        data = _valid_plan_data()
        phase_copy = {
            "id": "phase-1-foundations",
            "title": "Duplicate Phase",
            "modules": [
                {
                    "id": "p1-m2-makemore",
                    "title": "Makemore",
                    "status": "locked",
                    "primary_source": "Karpathy makemore",
                    "lab_dir": "labs/01-foundations",
                    "target_concepts": [],
                    "definition_of_done": "Done",
                }
            ],
        }
        data["phases"].append(phase_copy)
        with pytest.raises(ValidationError, match="Duplicate phase id"):
            CurriculumPlan.model_validate(data)

    def test_duplicate_module_ids_across_phases_rejected(self) -> None:
        data = _valid_plan_data()
        data["phases"].append(
            {
                "id": "phase-2-llm-core",
                "title": "LLM Core",
                "modules": [
                    {
                        "id": "p1-m1-autograd",
                        "title": "Duplicate Module",
                        "status": "locked",
                        "primary_source": "Raschka",
                        "lab_dir": "labs/02-llm-core",
                        "target_concepts": [],
                        "definition_of_done": "Done",
                    }
                ],
            }
        )
        with pytest.raises(ValidationError, match="Duplicate module id"):
            CurriculumPlan.model_validate(data)

    def test_extra_field_rejected(self) -> None:
        data = _valid_plan_data()
        data["phases"][0]["modules"][0]["extra_key"] = True
        with pytest.raises(ValidationError):
            CurriculumPlan.model_validate(data)


class TestConceptFrontmatter:
    def test_valid_concept(self) -> None:
        concept = ConceptFrontmatter.model_validate(_valid_concept_data())
        assert concept.id == "cross-entropy-loss"
        assert concept.mastery == "exposed"
        assert concept.confidence == 3

    @pytest.mark.parametrize(
        "bad_id",
        ["Autograd", "cross_entropy", "cross--entropy", "-autograd", "autograd-", "has space", ""],
    )
    def test_invalid_kebab_case_id_rejected(self, bad_id: str) -> None:
        data = _valid_concept_data()
        data["id"] = bad_id
        with pytest.raises(ValidationError):
            ConceptFrontmatter.model_validate(data)

    def test_summary_over_160_chars_rejected(self) -> None:
        data = _valid_concept_data()
        data["summary"] = "x" * 161
        with pytest.raises(ValidationError):
            ConceptFrontmatter.model_validate(data)

    @pytest.mark.parametrize("bad_confidence", [0, 6, -1, True])
    def test_confidence_out_of_bounds_rejected(self, bad_confidence: Any) -> None:
        data = _valid_concept_data()
        data["confidence"] = bad_confidence
        with pytest.raises(ValidationError):
            ConceptFrontmatter.model_validate(data)

    def test_invalid_category_and_mastery_rejected(self) -> None:
        data = _valid_concept_data()
        data["category"] = "notes"
        with pytest.raises(ValidationError):
            ConceptFrontmatter.model_validate(data)

        data = _valid_concept_data()
        data["mastery"] = "mastered"
        with pytest.raises(ValidationError):
            ConceptFrontmatter.model_validate(data)

    def test_extra_field_rejected(self) -> None:
        data = _valid_concept_data()
        data["tags"] = ["llm"]
        with pytest.raises(ValidationError):
            ConceptFrontmatter.model_validate(data)


class TestParser:
    def test_load_yaml_file_validates_model(self, tmp_path: Path) -> None:
        yaml_path = tmp_path / "profile.yaml"
        yaml_path.write_text(
            "north_star: LLM Core & Research Engineer\n"
            "background: Software engineer\n"
            "hardware: RTX 5060 8GB\n"
            "weekly_hours: 12\n"
            "tutor_style: balanced\n"
            "public_repo: true\n",
            encoding="utf-8",
        )
        profile = load_yaml_file(yaml_path, LearnerProfile)
        assert profile.weekly_hours == 12
        raw = load_yaml_file(yaml_path)
        assert raw["tutor_style"] == "balanced"

    def test_load_yaml_file_rejects_non_mapping(self, tmp_path: Path) -> None:
        yaml_path = tmp_path / "list.yaml"
        yaml_path.write_text("- item1\n- item2\n", encoding="utf-8")
        with pytest.raises(ParseError):
            load_yaml_file(yaml_path)

    def test_frontmatter_round_trip_preserves_body(self) -> None:
        concept = ConceptFrontmatter.model_validate(_valid_concept_data())
        body = (
            "\n# Cross-Entropy Loss\n\n"
            "## 핵심 직관\n\n"
            "예측 확률 분포와 정답 분포 사이의 차이를 측정한다.\n\n"
            "```python\n"
            "loss = -torch.log(probs[target])\n"
            "---\n"
            "```\n"
        )
        rendered = dump_markdown_frontmatter(concept, body)
        parsed_concept, parsed_body = parse_markdown_frontmatter(rendered, ConceptFrontmatter)
        assert parsed_concept == concept
        assert parsed_body == body

    def test_parse_markdown_frontmatter_missing_delimiters_raises(self) -> None:
        with pytest.raises(ParseError):
            parse_markdown_frontmatter("# No frontmatter here\n")

        with pytest.raises(ParseError):
            parse_markdown_frontmatter("---\nid: autograd\n# Unclosed frontmatter\n")

    def test_count_file_lines(self, tmp_path: Path) -> None:
        file_path = tmp_path / "sample.txt"
        file_path.write_text("line1\nline2\nline3\n", encoding="utf-8")
        assert count_file_lines(file_path) == 3

        empty_path = tmp_path / "empty.txt"
        empty_path.write_text("", encoding="utf-8")
        assert count_file_lines(empty_path) == 0
