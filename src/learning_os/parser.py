"""YAML and Markdown frontmatter parsing utilities."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any, overload

import yaml
from pydantic import BaseModel


class ParseError(ValueError):
    """Raised when YAML or Markdown frontmatter cannot be parsed cleanly."""


def _parse_yaml_mapping(raw_yaml: str, *, source: str) -> dict[str, Any]:
    try:
        loaded: Any = yaml.safe_load(raw_yaml)
    except yaml.YAMLError as exc:
        raise ParseError(f"Invalid YAML in {source}: {exc}") from exc

    if loaded is None:
        return {}
    if not isinstance(loaded, dict):
        raise ParseError(f"Expected a YAML mapping in {source}, got {type(loaded).__name__}")
    return {str(k): v for k, v in loaded.items()}


@overload
def load_yaml_file(path: Path) -> dict[str, Any]: ...


@overload
def load_yaml_file[ModelT: BaseModel](path: Path, model: type[ModelT]) -> ModelT: ...


def load_yaml_file[ModelT: BaseModel](
    path: Path,
    model: type[ModelT] | None = None,
) -> dict[str, Any] | ModelT:
    """Load a YAML mapping from disk and optionally validate it with a Pydantic model."""
    text = path.read_text(encoding="utf-8")
    data = _parse_yaml_mapping(text, source=str(path))
    if model is not None:
        return model.model_validate(data)
    return data


@overload
def parse_markdown_frontmatter(text: str) -> tuple[dict[str, Any], str]: ...


@overload
def parse_markdown_frontmatter[ModelT: BaseModel](
    text: str,
    model: type[ModelT],
) -> tuple[ModelT, str]: ...


def parse_markdown_frontmatter[ModelT: BaseModel](
    text: str,
    model: type[ModelT] | None = None,
) -> tuple[dict[str, Any], str] | tuple[ModelT, str]:
    """Split YAML frontmatter from a Markdown document and optionally validate it."""
    if text.startswith("---\r\n"):
        rest = text[5:]
    elif text.startswith("---\n"):
        rest = text[4:]
    else:
        raise ParseError("Markdown document must start with a '---' YAML frontmatter delimiter")

    yaml_lines: list[str] = []
    pos = 0
    found_closing = False

    while pos < len(rest):
        newline_idx = rest.find("\n", pos)
        if newline_idx == -1:
            line = rest[pos:]
            next_pos = len(rest)
        else:
            line = rest[pos:newline_idx]
            next_pos = newline_idx + 1

        if line.rstrip("\r") == "---":
            found_closing = True
            body = rest[next_pos:]
            break

        yaml_lines.append(line.rstrip("\r"))
        pos = next_pos

    if not found_closing:
        raise ParseError("Markdown frontmatter is missing a closing '---' delimiter")

    raw_yaml = "\n".join(yaml_lines)
    data = _parse_yaml_mapping(raw_yaml, source="markdown frontmatter")
    if model is not None:
        return model.model_validate(data), body
    return data, body


def dump_markdown_frontmatter(
    frontmatter: BaseModel | Mapping[str, Any],
    body: str,
) -> str:
    """Serialize frontmatter and Markdown body while preserving body content cleanly."""
    data: dict[str, Any]
    if isinstance(frontmatter, BaseModel):
        data = frontmatter.model_dump(mode="python")
    else:
        data = dict(frontmatter)

    dumped_yaml = yaml.safe_dump(
        data,
        sort_keys=False,
        allow_unicode=True,
        default_flow_style=False,
    )
    return f"---\n{dumped_yaml}---\n{body}"


def count_file_lines(path: Path) -> int:
    """Count the number of lines in a UTF-8 text file."""
    return len(path.read_text(encoding="utf-8").splitlines())
