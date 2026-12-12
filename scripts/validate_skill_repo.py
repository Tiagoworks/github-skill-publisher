#!/usr/bin/env python3
"""Deterministic validator for single-skill and multi-skill GitHub repositories."""

import os
import re
import sys

EXCLUDED_DIRS = {
    ".git", ".github", "dist", "build", "tmp",
    "__pycache__", ".pytest_cache", ".venv", "venv",
    "node_modules", ".vscode", ".idea",
}
ALLOWED_EMPTY_FILES = {"__init__.py", ".gitkeep", ".keep"}
PORTABLE_FM_KEYS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
REPO_GOV_MD = {"security.md", "contributing.md", "changelog.md", "code_of_conduct.md"}

NAME_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?$")
FM_RE = re.compile(r"^\ufeff?---[ \t]*\n(.*?)\n---[ \t]*(?:\n|$)", re.DOTALL)

ABS_PATH_PATTERNS = [
    re.compile(r"/working_dir/(?!\.\.\.|<)[A-Za-z0-9_-]+"),
    re.compile(r"/Users/(?!\.\.\.|<|(?:user|username|your-?user|seu-?usuario)/)[A-Za-z0-9][A-Za-z0-9._-]*/"),
    re.compile(r"/home/(?!\.\.\.|<|(?:user|username|your-?user|seu-?usuario)/)[A-Za-z0-9][A-Za-z0-9._-]*/"),
    re.compile(r"[A-Za-z]:\\{1,2}Users\\{1,2}(?!\.\.\.|<|(?:user|username|your-?user|seu-?usuario)\\)[A-Za-z0-9][A-Za-z0-9._-]*"),
]
SECRET_PATTERNS = [
    re.compile(r"ghp_[A-Za-z0-9]{20,}"),
    re.compile(r"github_pat_[A-Za-z0-9_]{20,}"),
    re.compile(r"sk-(?:proj-|ant-[A-Za-z0-9_-]+-)?[A-Za-z0-9_-]{20,}"),
    re.compile(r"AIza[0-9A-Za-z\-_]{35}"),
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
]
BACKTICK_REF_RE = re.compile(r"`(?:\./)?((?:references|scripts|assets|templates)/[A-Za-z0-9._/\-]+)`")
MD_LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)(?:\s+[\"'][^\"']*[\"'])?\)")
FENCE_OPEN_RE = re.compile(r"^[ \t]*(`{3,}|~{3,})(.*)$")


def _strip_inline_comment(val):
    in_single = False
    in_double = False
    escaped = False
    for idx, ch in enumerate(val):
        if escaped:
            escaped = False
            continue
        if in_double:
            if ch == "\\":
                escaped = True
            elif ch == '"':
                in_double = False
        elif in_single:
            if ch == "'":
                in_single = False
        else:
            if ch == '"':
                in_double = True
            elif ch == "'":
                in_single = True
            elif ch == "#" and (idx == 0 or val[idx - 1] in (" ", "\t")):
                return val[:idx].rstrip()
    return val.rstrip()


def _unquote(val):
    if len(val) >= 2 and val[0] == val[-1] and val[0] in ('"', "'"):
        return val[1:-1]
    return val


def _is_closed_quoted(val):
    if len(val) < 2 or val[0] not in ('"', "'"):
        return False
    quote = val[0]
    if quote == '"':
        escaped = False
        for idx in range(1, len(val)):
            ch = val[idx]
            if escaped:
                escaped = False
                continue
            if ch == "\\":
                escaped = True
            elif ch == '"':
                return idx == len(val) - 1
        return False
    # Single-quoted YAML string ('' escapes a literal ')
    idx = 1
    while idx < len(val):
        if val[idx] == "'":
            if idx + 1 < len(val) and val[idx + 1] == "'":
                idx += 2
                continue
            return idx == len(val) - 1
        idx += 1
    return False


def parse_frontmatter(text):
    norm = text.replace("\r\n", "\n").replace("\r", "\n")
    m = FM_RE.match(norm)
    if not m:
        return None, text
    raw_fm = m.group(1)
    body = norm[m.end():]
    fields = {}
    current_key = None
    block_mode = None  # None, "|", ">", "plain"
    block_lines = []

    def flush():
        nonlocal current_key, block_mode, block_lines
        if current_key is not None and block_mode is not None:
            if block_mode == "|":
                joined = "\n".join(block_lines).strip()
            elif block_mode == ">":
                joined = " ".join(l.strip() for l in block_lines if l.strip()).strip()
            else:
                cleaned = [_strip_inline_comment(l.strip()) for l in block_lines if l.strip()]
                joined = _unquote(" ".join(c for c in cleaned if c).strip())
            fields[current_key] = joined
        current_key = None
        block_mode = None
        block_lines = []

    for line in raw_fm.splitlines():
        if block_mode is not None and (line.startswith((" ", "\t")) or not line.strip()):
            block_lines.append(line.strip() if block_mode != "|" else line.lstrip())
            continue
        flush()
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if ":" in line and not line.startswith((" ", "\t")):
            k, v = line.split(":", 1)
            k = k.strip()
            v_str = _strip_inline_comment(v.strip())
            if v_str in (">", ">-", ">+", "|", "|-", "|+"):
                current_key = k
                block_mode = "|" if v_str.startswith("|") else ">"
            elif v_str == "":
                current_key = k
                block_mode = "plain"
            elif _is_closed_quoted(v_str):
                fields[k] = _unquote(v_str)
            else:
                current_key = k
                block_mode = "plain"
                block_lines = [v_str]
    flush()
    return fields, body


def strip_fenced_code_blocks(md_text):
    out = []
    in_fence = False
    fence_char = None
    fence_len = 0
    for line in md_text.splitlines():
        if not in_fence:
            m = FENCE_OPEN_RE.match(line)
            if m:
                cand_fence = m.group(1)
                rest = m.group(2)
                if cand_fence[0] == "`" and "`" in rest:
                    out.append(line)
                else:
                    in_fence = True
                    fence_char = cand_fence[0]
                    fence_len = len(cand_fence)
            else:
                out.append(line)
        else:
            stripped = line.lstrip(" \t").rstrip(" \t")
            if len(stripped) >= fence_len and set(stripped) == {fence_char}:
                in_fence = False
                fence_char = None
                fence_len = 0
    return "\n".join(out)


def extract_local_refs(md_text):
    cleaned = strip_fenced_code_blocks(md_text)
    refs = set(BACKTICK_REF_RE.findall(cleaned))
    for target in MD_LINK_RE.findall(cleaned):
        if target.startswith(("http://", "https://", "mailto:", "#")):
            continue
        clean = target.split("#", 1)[0].split("?", 1)[0]
        if clean.startswith("./"):
            clean = clean[2:]
        if clean:
            refs.add(clean)
    return sorted(refs)


def discover_skills(repo_root):
    errors = []
    root_skill = os.path.isfile(os.path.join(repo_root, "SKILL.md"))
    skills_dir = os.path.join(repo_root, "skills")
    nested = []

    if os.path.isdir(skills_dir):
        for entry in sorted(os.listdir(skills_dir)):
            if entry in EXCLUDED_DIRS:
                continue
            sub = os.path.join(skills_dir, entry)
            if not os.path.isdir(sub):
                continue
            if os.path.isfile(os.path.join(sub, "SKILL.md")):
                nested.append((sub, True))
                continue
            sub_dirs = [
                c for c in sorted(os.listdir(sub))
                if c not in EXCLUDED_DIRS and os.path.isdir(os.path.join(sub, c))
            ]
            if sub_dirs:
                for child in sub_dirs:
                    child_dir = os.path.join(sub, child)
                    if os.path.isfile(os.path.join(child_dir, "SKILL.md")):
                        nested.append((child_dir, True))
                    else:
                        errors.append(f"skills/{entry}/{child}: directory under skills/{entry}/ is missing SKILL.md")
            else:
                errors.append(f"skills/{entry}: directory under skills/ is missing SKILL.md")

    if root_skill and nested:
        errors.append("hybrid layout detected: SKILL.md exists at root AND under skills/")
        return [(repo_root, False)] + nested, errors
    if root_skill:
        return [(repo_root, False)], errors
    return nested, errors


def check_text_hygiene(full_path, rel_path, errors, check_dashes=True):
    try:
        with open(full_path, "r", encoding="utf-8") as fh:
            content = fh.read()
    except UnicodeDecodeError:
        return

    for pat in SECRET_PATTERNS:
        if pat.search(content):
            errors.append(f"{rel_path}: potential secret/token pattern detected ({pat.pattern})")

    if os.path.realpath(full_path) != os.path.realpath(__file__):
        for pat in ABS_PATH_PATTERNS:
            if pat.search(content):
                errors.append(f"{rel_path}: local absolute path detected ({pat.pattern})")

    if check_dashes and ("\u2013" in content or "\u2014" in content):
        errors.append(f"{rel_path}: contains en-dash or em-dash")


def validate_refs_in_md(md_path, skill_dir, md_body, errors):
    skill_real = os.path.realpath(skill_dir)
    md_dir = os.path.dirname(os.path.abspath(md_path))
    rel_md = os.path.relpath(md_path, skill_dir)
    for rel_ref in extract_local_refs(md_body):
        cand_skill = os.path.realpath(os.path.join(skill_dir, rel_ref))
        cand_local = os.path.realpath(os.path.join(md_dir, rel_ref))
        inside_skill = os.path.commonpath([skill_real, cand_skill]) == skill_real
        inside_local = os.path.commonpath([skill_real, cand_local]) == skill_real
        if not ((inside_skill and os.path.exists(cand_skill)) or (inside_local and os.path.exists(cand_local))):
            errors.append(f"{rel_md}: referenced file not found or escapes skill dir: {rel_ref}")


def validate_skill_dir(skill_dir, enforce_folder_match):
    errors = []
    warnings = []
    skill_md = os.path.join(skill_dir, "SKILL.md")
    try:
        with open(skill_md, "r", encoding="utf-8") as fh:
            text = fh.read()
    except UnicodeDecodeError:
        errors.append(f"{skill_md}: file is not valid UTF-8")
        return errors, warnings

    fm, body = parse_frontmatter(text)
    if fm is None:
        errors.append(f"{skill_md}: missing or malformed YAML frontmatter")
        return errors, warnings

    name = fm.get("name", "")
    desc = fm.get("description", "")

    if not name or not NAME_RE.match(name) or "--" in name:
        errors.append(f"{skill_md}: invalid frontmatter 'name': {name!r}")

    folder_name = os.path.basename(os.path.abspath(skill_dir))
    if name and folder_name != name:
        msg = f"{skill_md}: folder name {folder_name!r} != frontmatter name {name!r}"
        if enforce_folder_match:
            errors.append(msg)
        else:
            warnings.append(msg)

    if not desc:
        errors.append(f"{skill_md}: missing frontmatter 'description'")
    elif len(desc) > 1024:
        errors.append(f"{skill_md}: description length {len(desc)} exceeds 1024 chars")

    extra_keys = sorted(set(fm.keys()) - PORTABLE_FM_KEYS)
    if extra_keys:
        warnings.append(f"{skill_md}: non-standard frontmatter key(s): {', '.join(extra_keys)}")

    body_lines = body.splitlines()
    if not body.strip():
        errors.append(f"{skill_md}: empty body")
    elif len(body_lines) > 500:
        warnings.append(f"{skill_md}: body has {len(body_lines)} lines (recommended <= 500)")

    validate_refs_in_md(skill_md, skill_dir, body, errors)

    for root, dirs, files in os.walk(skill_dir):
        dirs[:] = sorted(d for d in dirs if d not in EXCLUDED_DIRS)
        for fn in sorted(files):
            full = os.path.join(root, fn)
            rel = os.path.relpath(full, skill_dir)
            if os.path.islink(full) and not os.path.exists(full):
                errors.append(f"{rel}: broken symlink")
                continue
            if os.path.getsize(full) == 0:
                if fn not in ALLOWED_EMPTY_FILES:
                    errors.append(f"{rel}: file is empty")
                continue

            is_md = fn.lower().endswith(".md")
            check_dashes = is_md and fn.lower() not in REPO_GOV_MD
            check_text_hygiene(full, rel, errors, check_dashes=check_dashes)

            if is_md and os.path.realpath(full) != os.path.realpath(skill_md):
                rel_parts = rel.replace("\\", "/").split("/")
                if rel_parts[0] in ("references", "templates"):
                    try:
                        with open(full, "r", encoding="utf-8") as fh:
                            ref_text = fh.read()
                        validate_refs_in_md(full, skill_dir, ref_text, errors)
                    except UnicodeDecodeError:
                        pass

    return errors, warnings


def main():
    repo_root = sys.argv[1] if len(sys.argv) > 1 else "."
    if not os.path.isdir(repo_root):
        print(f"ERROR: directory not found: {repo_root}")
        return 1

    skills, disc_errors = discover_skills(repo_root)
    all_errors = list(disc_errors)
    all_warnings = []

    if not skills:
        print(f"ERROR: no SKILL.md found in {repo_root} or {os.path.join(repo_root, 'skills')}")
        for e in all_errors:
            print(f"ERROR: {e}")
        return 1

    if not os.path.isfile(os.path.join(repo_root, "README.md")):
        all_warnings.append("README.md not found at repository root")
    if not any(os.path.isfile(os.path.join(repo_root, n)) for n in ("LICENSE", "LICENSE.md", "LICENSE.txt")):
        all_warnings.append("LICENSE not found at repository root")

    # Scan root-level files (important for multi-skill repos)
    for fn in sorted(os.listdir(repo_root)):
        full = os.path.join(repo_root, fn)
        if os.path.isfile(full) and not os.path.islink(full):
            if os.path.getsize(full) > 0:
                is_readme = fn.lower() == "readme.md"
                check_text_hygiene(full, fn, all_errors, check_dashes=is_readme)

    for skill_dir, enforce_folder_match in skills:
        errs, warns = validate_skill_dir(skill_dir, enforce_folder_match)
        all_errors.extend(errs)
        all_warnings.extend(warns)

    # Deduplicate while preserving order
    all_errors = list(dict.fromkeys(all_errors))
    all_warnings = list(dict.fromkeys(all_warnings))

    for w in all_warnings:
        print(f"WARN: {w}")
    for e in all_errors:
        print(f"ERROR: {e}")

    if all_errors:
        print(f"FAILED: {len(all_errors)} error(s), {len(all_warnings)} warning(s) across {len(skills)} skill(s)")
        return 1

    print(f"OK: {len(skills)} skill(s) validated, 0 errors, {len(all_warnings)} warning(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
