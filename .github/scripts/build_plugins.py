#!/usr/bin/env python3
"""Build the category plugins and the plugin marketplaces from skills/ and README.md.

The category plugins go to plugins/. The marketplace files list every skill as
one plugin per language edition. Claude Code reads
.claude-plugin/marketplace.json, Codex reads .agents/plugins/marketplace.json,
and GitHub Copilot reads .github/plugin/marketplace.json.

GitHub Actions runs this script when a change reaches main. To update the files
by hand, run it from any folder of the repository, then commit plugins/ and the
three marketplace files:

    python3 .github/scripts/build_plugins.py

The skill lists in README.md decide the categories and the marketplace order,
so a new skill, a moved skill or a renamed category needs no change here. Files
whose content is unchanged stay the same byte for byte.
"""

import functools
import hashlib
import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKILLS = ROOT / "skills"
PLUGINS = ROOT / "plugins"
MARKETPLACE = ROOT / ".claude-plugin" / "marketplace.json"
CODEX_MARKETPLACE = ROOT / ".agents" / "plugins" / "marketplace.json"
COPILOT_MARKETPLACE = ROOT / ".github" / "plugin" / "marketplace.json"
CHECKSUMS = "SHA256SUMS.txt"

# Each category of these repositories holds one skill, so category plugins
# would only repeat the plugin packages of the skills.
SINGLE_PLUGIN_REPOSITORIES = {"music-agent-skills"}

# Heading of the skill list in README.md for each language edition.
SKILL_LIST_HEADINGS = {"ko": "스킬 목록", "en": "Skills"}

LITE_SUFFIX = "-lite"
ADDON_INFIX = "-addon-"

# Plugin name suffix -> edition label in the plugin description.
EDITION_LABELS = {
    "": {"ko": "", "en": ""},
    "-lite": {"ko": "(경량판)", "en": " (lite edition)"},
    "-all": {"ko": "(일반판 및 경량판 통합)", "en": " (standard and lite editions combined)"},
}

# Fields that a marketplace entry copies from plugin.json. The version is left
# out so that updates follow the commits of the repository.
MARKETPLACE_FIELDS = ("description", "author", "homepage", "repository", "license")

# Codex requires a policy and a category in each entry. The category is one of
# the titles that the OpenAI documentation lists for plugins.
CODEX_POLICY = {"installation": "AVAILABLE", "authentication": "ON_INSTALL"}
CODEX_CATEGORIES = {"art-agent-skills": "Creativity", "music-agent-skills": "Creativity"}
CODEX_DEFAULT_CATEGORY = "Productivity"

# A fixed timestamp keeps the bytes of unchanged files equal between builds,
# which lets Git store only the changed part of a large archive.
ZIP_TIMESTAMP = (2026, 1, 1, 0, 0, 0)
ZIP_FILE_MODE = 0o100644 << 16
ZIP_UNIX_SYSTEM = 3
ZIP_COMPRESSION_LEVEL = 9


def read_categories(readme, language):
    """Return [(category heading or "", [skill names])] in README order."""
    heading = SKILL_LIST_HEADINGS[language]
    match = re.search(rf"^## {heading}\n(.*?)(?=^## |\Z)", readme, re.M | re.S)
    if not match:
        sys.exit(f"README.md: heading '## {heading}' not found")
    categories = [("", [])]
    for line in match.group(1).splitlines():
        if line.startswith("### "):
            categories.append((line[4:].strip(), []))
        elif skill := re.match(r"- \[`([^`]+)`\]\(skills/", line):
            categories[-1][1].append(skill.group(1))
    return [category for category in categories if category[1]]


def check_categories(categories):
    """Stop when the two skill lists and the skills/ folder disagree."""
    korean, english = ([skills for _, skills in categories[k]] for k in ("ko", "en"))
    if korean != english:
        sys.exit("README.md: the Korean and English skill lists differ")
    listed = sorted(name for skills in english for name in skills)
    folders = sorted(path.name for path in SKILLS.iterdir() if path.is_dir())
    if listed != folders:
        difference = ", ".join(sorted(set(listed) ^ set(folders))) or "a skill is listed twice"
        sys.exit(f"README.md and skills/ list different skills: {difference}")


def split_editions(skills):
    """Return {plugin name suffix: skill names}. A lite edition swaps in lite skills."""
    replaced = {
        name.removesuffix(LITE_SUFFIX)
        for name in skills
        if name.endswith(LITE_SUFFIX) and name.removesuffix(LITE_SUFFIX) in skills
    }
    if not replaced:
        return {"": skills}
    lite_names = {name + LITE_SUFFIX for name in replaced}
    # An add-on extends the standard skill that it is named after.
    standard_only = replaced | {
        name for name in skills if name.split(ADDON_INFIX)[0] in replaced and ADDON_INFIX in name
    }
    return {
        "": [name for name in skills if name not in lite_names],
        "-lite": [name for name in skills if name not in standard_only],
        "-all": skills,
    }


@functools.lru_cache(maxsize=None)
def read_skill(name, language):
    """Return {path inside the skill folder: content} without ignored files."""
    folder = SKILLS / name / language / "skills" / name
    command = ["git", "-C", str(folder), "ls-files", "-z", "--cached", "--others", "--exclude-standard"]
    listed = subprocess.run(command, check=True, capture_output=True).stdout.decode("utf-8")
    paths = [path for path in listed.split("\0") if path and (folder / path).is_file()]
    if "SKILL.md" not in paths:
        sys.exit(f"{folder.relative_to(ROOT)}: SKILL.md not found")
    return {path: (folder / path).read_bytes() for path in sorted(paths)}


def read_manifest(name, language):
    """Return the plugin.json content of one language edition of a skill."""
    return json.loads((SKILLS / name / language / "plugin.json").read_text(encoding="utf-8"))


def read_shared_manifest(skills, language):
    """Return the manifest fields that every skill in the plugin has in common."""
    shared = []
    for name in skills:
        manifest = read_manifest(name, language)
        for field in ("name", "description", "homepage"):
            manifest.pop(field, None)
        if manifest not in shared:
            shared.append(manifest)
    if len(shared) != 1:
        sys.exit(f"plugin.json: author, license or other shared fields differ among {', '.join(skills)}")
    return shared[0]


def describe(repository, category, label, skills, language):
    names = ", ".join(skills)
    if language == "ko":
        scope = f"{category} 카테고리" if category else "전체"
        return f"{repository} 저장소의 {scope} 스킬 모음{label}입니다. 포함 스킬: {names}"
    scope = f"Skills in the {category} category" if category else "All skills"
    return f"{scope} of {repository}{label}. Includes {names}."


def build_files(plugin_name, homepage, description, skills, language):
    """Return {path inside the archive: content} of one plugin."""
    shared = read_shared_manifest(skills, language)
    manifest = {
        "$schema": shared.pop("$schema"),
        "name": plugin_name,
        "description": description,
        "author": shared.pop("author"),
        "homepage": homepage,
        **shared,
    }
    content = (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    files = {
        f"{plugin_name}/.claude-plugin/plugin.json": content,
        f"{plugin_name}/plugin.json": content,
    }
    for name in skills:
        for path, data in read_skill(name, language).items():
            files[f"{plugin_name}/skills/{name}/{path}"] = data
    return files


def read_archive(path):
    try:
        with zipfile.ZipFile(path) as archive:
            return {name: archive.read(name) for name in archive.namelist()}
    except (FileNotFoundError, zipfile.BadZipFile):
        return None


def write_archive(path, files):
    """Write the archive. Skip it when an existing archive already has the same content."""
    # Compressed bytes vary with the zlib version, so compare the content.
    if read_archive(path) == files:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w") as archive:
        for name, data in files.items():
            info = zipfile.ZipInfo(name, ZIP_TIMESTAMP)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = ZIP_UNIX_SYSTEM
            info.external_attr = ZIP_FILE_MODE
            archive.writestr(info, data, compresslevel=ZIP_COMPRESSION_LEVEL)
    print(f"built {path.relative_to(ROOT)}")


def write_checksums(folder, archives):
    lines = [f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.name}\n" for path in sorted(archives)]
    (folder / CHECKSUMS).write_text("".join(lines), encoding="utf-8", newline="\n")


def locate_skill(path, name, language):
    """Return the entry fields that lead a harness to the skill.

    Both editions have the same name in plugin.json, while a marketplace needs a
    different name for each entry. The source is therefore a folder below
    plugin.json, and "strict": false lets the entry define the plugin by itself.
    """
    source = f"./{SKILLS.name}/{name}/{language}/skills"
    if path == COPILOT_MARKETPLACE:
        # Copilot finds a skill in the source folder itself and ignores "skills".
        return {"source": f"{source}/{name}", "strict": False}
    # Codex finds a skill only through "skills", which must name a subfolder.
    return {"source": source, "strict": False, "skills": [f"./{name}"]}


def build_marketplace_entry(path, repository, name, language):
    """Return the marketplace entry of one language edition of a skill."""
    manifest = read_manifest(name, language)
    entry = {
        "name": f"{name}-{language}",
        **locate_skill(path, name, language),
        **{field: manifest[field] for field in MARKETPLACE_FIELDS},
    }
    if path == CODEX_MARKETPLACE:
        entry["policy"] = CODEX_POLICY
        entry["category"] = CODEX_CATEGORIES.get(repository, CODEX_DEFAULT_CATEGORY)
    return entry


def write_marketplace(path, repository, owner, skills):
    """Write a marketplace file. Skip it when the content is unchanged."""
    entries = [
        build_marketplace_entry(path, repository, name, language)
        for name in skills
        for language in SKILL_LIST_HEADINGS
    ]
    # Codex shows the display name as the title of the marketplace.
    header = {"interface": {"displayName": repository}} if path == CODEX_MARKETPLACE else {"owner": owner}
    marketplace = {"name": repository, **header, "plugins": entries}
    content = (json.dumps(marketplace, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    if path.is_file() and path.read_bytes() == content:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    print(f"built {path.relative_to(ROOT)}")


def remove_outdated(expected):
    """Delete generated files of categories and editions that no longer exist."""
    for path in [*PLUGINS.rglob("*-plugin.zip"), *PLUGINS.rglob(CHECKSUMS)]:
        if path not in expected:
            path.unlink()
            print(f"removed {path.relative_to(ROOT)}")
    for folder in PLUGINS.iterdir():
        if folder.is_dir() and not any(folder.iterdir()):
            folder.rmdir()


def main():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    categories = {language: read_categories(readme, language) for language in SKILL_LIST_HEADINGS}
    check_categories(categories)

    all_skills = [name for _, skills in categories["en"] for name in skills]
    shared = read_shared_manifest(all_skills, "en")
    repository_url = shared["repository"]
    repository = repository_url.rsplit("/", 1)[-1]
    if repository in SINGLE_PLUGIN_REPOSITORIES:
        categories = {language: [("", all_skills)] for language in categories}

    archives = {}
    for language, language_categories in categories.items():
        for (english, _), (category, skills) in zip(categories["en"], language_categories):
            slug = re.sub(r"[^a-z0-9]+", "-", english.lower()).strip("-")
            folder = PLUGINS / slug
            homepage = f"{repository_url}/tree/main/{folder.relative_to(ROOT).as_posix()}"
            for suffix, members in split_editions(skills).items():
                plugin_name = "-".join(filter(None, [repository, slug])) + suffix
                label = EDITION_LABELS[suffix][language]
                description = describe(repository, category, label, members, language)
                files = build_files(plugin_name, homepage, description, members, language)
                path = folder / f"{plugin_name}-{language}-plugin.zip"
                write_archive(path, files)
                archives.setdefault(folder, []).append(path)

    for folder, paths in archives.items():
        write_checksums(folder, paths)
    remove_outdated({path for paths in archives.values() for path in paths} | {f / CHECKSUMS for f in archives})
    for path in (MARKETPLACE, CODEX_MARKETPLACE, COPILOT_MARKETPLACE):
        write_marketplace(path, repository, shared["author"], all_skills)


if __name__ == "__main__":
    main()
