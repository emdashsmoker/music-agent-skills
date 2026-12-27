# SPDX-License-Identifier: AGPL-3.0-or-later
# Copyright (C) 2026 Em Dash Smoker
# Part of Spectro Maestro. See LICENSE and THIRD-PARTY-NOTICES.md at the root of the skill.
"""Open a song from disk: a YAML spec is compiled, a project JSON is loaded as is."""
from __future__ import annotations

import os
import re

from . import export, instruments, sampler, spec


def sections_suffix(sections: str | None) -> str:
    """What the result files of a run on some sections add to their names, so that the whole song's files stay:
    'verse1, chorus1' -> '_verse1+chorus1'. Empty for a run on the whole song."""
    names = [re.sub(r"[^\w-]+", "_", name.strip()) for name in (sections or "").split(",") if name.strip()]
    return "_" + "+".join(names) if names else ""


def load(path: str, sections: str | None = None) -> dict:
    """Spec (.yaml) or project (.json) -> project dict. `sections` keeps only the named sections (fast preview)."""
    folder = os.path.dirname(os.path.abspath(path))
    if path.endswith(".json"):
        if sections:
            raise spec.SpecError("--sections needs the YAML song file; a project JSON is always rendered whole")
        return sampler.anchor(export.load_project(path), folder)
    song = spec.load_spec(path)
    if sections:
        wanted = [name.strip() for name in sections.split(",")]
        song["sections"] = [s for s in song["sections"] if s.get("name") in wanted]
        if not song["sections"]:
            raise spec.SpecError(f"none of the sections {wanted} exist in {path}")
    project = sampler.anchor(spec.compile_spec(song, instruments.drum_names()), folder)
    for track in project["tracks"] if sections else []:
        if track.get("kind") == "vocal":
            track["report_suffix"] = sections_suffix(sections)
    return project
