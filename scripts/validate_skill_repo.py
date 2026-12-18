#!/usr/bin/env python3
"""Deterministic validator for Agent Skills (A1/A2) and blind secret scanner for software repos (Perfil B)."""

import argparse
import os
import re
import subprocess
import sys

EXCLUDED_DIRS = {
    ".git", ".github", "dist", "build", "tmp",
    "__pycache__", ".pytest_cache", ".venv", "venv",
    "node_modules", ".vscode", ".idea",
    ".next", "coverage", "out", "target", "vendor",
    ".dart_tool", "Pods", ".gradle", "__MACOSX",
}
ALLOWED_EMPTY_FILES = {"__init__.py", ".gitkeep", ".keep"}
PORTABLE_FM_KEYS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
REPO_GOV_MD = {"security.md", "contributing.md", "changelog.md", "code_of_conduct.md", "license.md"}

NAME_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?$")
FM_RE = re.compile(r"^\ufeff?---[ \t]*\n(.*?)\n---[ \t]*(?:\n|$)", re.DOTALL)

ABS_PATH_PATTERNS = [
    re.compile(r"/working_dir/c_[A-Za-z0-9]+"),
    re.compile(r"/Users/(?!\.\.\.|<|(?:user|username|your-?user|seu-?usuario)/)[A-Za-z0-9][A-Za-z0-9._-]*/"),
    re.compile(r"/home/(?!\.\.\.|<|(?:user|username|your-?user|seu-?usuario)/)[A-Za-z0-9][A-Za-z0-9._-]*/"),
    re.compile(r"[A-Za-z]:\\{1,2}Users\\{1,2}(?!\.\.\.|<|(?:user|username|your-?user|seu-?usuario)\\)[A-Za-z0-9][A-Za-z0-9._-]*"),
]
SECRET_PATTERNS = [
    ("github_token", re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}")),
    ("github_pat", re.compile(r"github_pat_[A-Za-z0-9_]{20,}")),
    ("aws_access_key", re.compile(r"(?:AKIA|ASIA)[0-9A-Z]{16}")),
    ("google_api_key", re.compile(r"AIza[0-9A-Za-z\-_]{35}")),
    ("ai_api_key", re.compile(r"sk-(?:proj-|ant-[A-Za-z0-9_-]+-)?[A-Za-z0-9_-]{20,}")),
    ("stripe_live_key", re.compile(r"(?:sk|rk)_live_[0-9A-Za-z]{16,}")),
    ("stripe_webhook_secret", re.compile(r"whsec_[0-9A-Za-z]{20,}")),
    ("slack_token", re.compile(r"xox[baprs]-[0-9A-Za-z-]{10,}")),
    ("private_key_header", re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH |PGP )?PRIVATE KEY-----")),
    ("uri_with_credentials", re.compile(r"(?:postgres(?:ql)?|mysql|mongodb(?:\+srv)?|redis|amqp)://[^/\s:@]+:[^/\s@]{4,}@")),
    ("jwt_or_supabase_token", re.compile(r"eyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}")),
    ("sendgrid_key", re.compile(r"SG\.[A-Za-z0-9_-]{16,}\.[A-Za-z0-9_-]{16,}")),
    ("resend_key", re.compile(r"re_[A-Za-z0-9_]{20,}")),
    ("twilio_key", re.compile(r"(?:SK|AC)[0-9a-fA-F]{32}")),
    ("telegram_bot_token", re.compile(r"\b\d{8,10}:[A-Za-z0-9_-]{35}\b")),
    ("mercadopago_token", re.compile(r"APP_USR-[0-9A-Za-z-]{20,}")),
    ("bearer_token", re.compile(r'''(?i)authorization\s*[:=]\s*['"]?bearer\s+[A-Za-z0-9._-]{20,}''')),
]
HARDCODED_ASSIGN_RE = re.compile(
    r'''(?i)\b(?:api_?key|secret_?key|private_?key|access_?token|auth_?token|client_?secret|database_?password|db_?password)\b\s*[:=]\s*(?:['"]([^'"\s]{16,})['"]|([^\s'"#;,()\[\]{}]{16,}))'''
)
PLACEHOLDER_HINTS = (
    "your_", "seu_", "example", "sample", "placeholder", "changeme",
    "change_me", "replace", "dummy", "fake", "test_", "xxx", "<", "${", "{{",
    "user:pass", "usuario:senha", "troque-por-", "troque_por_",
)
ENV_REF_PREFIXES = ("$", "process.env.", "os.environ", "os.getenv", "env.", "secrets.", "vars.")
SENSITIVE_FILE_ALLOWLIST = {".env.example", ".env.sample", ".env.template", ".env.dist"}
SENSITIVE_EXTENSIONS = (
    ".pem", ".key", ".p12", ".pfx", ".jks", ".keystore",
    ".sqlite", ".sqlite3", ".db", ".sql", ".har", ".log",
    ".kubeconfig", ".env",
)
SENSITIVE_EXACT_NAMES = {
    ".env", ".npmrc", ".pypirc", ".netrc",
    "id_rsa", "id_ed25519", "id_ecdsa",
    "google-services.json", "googleservice-info.plist", ".htpasswd",
}
SKIP_TEXT_SCAN_NAMES = {"package-lock.json", "yarn.lock", "pnpm-lock.yaml"}
SKIP_TEXT_SCAN_SUFFIXES = (".min.js", ".min.css", ".map")
TEST_OR_FIXTURE_DIRS = {"tests", "__tests__", "test", "fixtures"}
PII_EXTENSIONS = (".csv", ".json", ".sql")
CPF_RE = re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b")
EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
IGNORED_EMAIL_MARKERS = ("example.com", "test.com", "noreply")
FILE_SIZE_WARN_BYTES = 50 * 1024 * 1024
FILE_SIZE_ERROR_BYTES = 100 * 1024 * 1024
MAX_SCAN_BYTES = 2 * 1024 * 1024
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
        else:
            return None, text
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


def is_sensitive_filename(filename):
    low = filename.lower()
    if low in SENSITIVE_FILE_ALLOWLIST:
        return False
    if low in SENSITIVE_EXACT_NAMES or low.startswith(".env.") or low.startswith("terraform.tfstate"):
        return True
    if any(low.endswith(ext) for ext in SENSITIVE_EXTENSIONS):
        return True
    if low.endswith(".json") and (
        "service-account" in low
        or "service_account" in low
        or "credentials" in low
        or "firebase-adminsdk" in low
    ):
        return True
    if low.startswith(("id_rsa", "id_ed25519", "id_ecdsa")) and not low.endswith(".pub"):
        return True
    return False


def _should_skip_text_scan(filename):
    low = filename.lower()
    return low in SKIP_TEXT_SCAN_NAMES or any(low.endswith(suf) for suf in SKIP_TEXT_SCAN_SUFFIXES)


def _is_test_or_fixture_path(rel_path):
    parts = rel_path.replace("\\", "/").lower().split("/")
    return any(p in TEST_OR_FIXTURE_DIRS for p in parts[:-1])


def _is_placeholder_value(val):
    low = val.lower()
    if low.startswith(ENV_REF_PREFIXES):
        return True
    return any(h in low for h in PLACEHOLDER_HINTS)


def _git_output(repo_root, args):
    try:
        proc = subprocess.run(
            ["git", "-C", repo_root] + args,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=15,
            check=False,
        )
        if proc.returncode == 0:
            return proc.stdout
    except (OSError, subprocess.SubprocessError):
        pass
    return None


def _get_git_status_sets(repo_root):
    if not os.path.isdir(os.path.join(repo_root, ".git")):
        return None, None
    tracked_out = _git_output(repo_root, ["ls-files"])
    ignored_out = _git_output(repo_root, ["ls-files", "--others", "-i", "--exclude-standard"])
    tracked = set(tracked_out.splitlines()) if tracked_out is not None else set()
    ignored = set(ignored_out.splitlines()) if ignored_out is not None else set()
    return tracked, ignored


def check_git_user_email(repo_root, warnings):
    if not os.path.isdir(os.path.join(repo_root, ".git")):
        return
    email_out = _git_output(repo_root, ["config", "user.email"])
    if not email_out:
        return
    email = email_out.strip()
    if email and not email.lower().endswith("users.noreply.github.com"):
        warnings.append(
            "git config user.email does not end with users.noreply.github.com (personal email may be exposed in commits)"
        )


def check_pii_in_file(full_path, rel_path, warnings):
    fn = os.path.basename(full_path)
    low = fn.lower()
    if not any(low.endswith(ext) for ext in PII_EXTENSIONS):
        return
    if _should_skip_text_scan(fn):
        return
    try:
        if os.path.getsize(full_path) > MAX_SCAN_BYTES:
            return
        with open(full_path, "r", encoding="utf-8") as fh:
            content = fh.read()
    except (OSError, UnicodeDecodeError):
        return

    if CPF_RE.search(content):
        warnings.append(f"{rel_path}: [REDACTED] potential PII detected (formatted CPF pattern)")

    real_emails = set()
    for email in EMAIL_RE.findall(content):
        em_low = email.lower()
        if any(marker in em_low for marker in IGNORED_EMAIL_MARKERS):
            continue
        real_emails.add(em_low)
    if len(real_emails) >= 5:
        warnings.append(
            f"{rel_path}: [REDACTED] potential PII detected ({len(real_emails)} email addresses)"
        )


def check_git_history_sensitive_files(repo_root, errors):
    if not os.path.isdir(os.path.join(repo_root, ".git")):
        return
    out = _git_output(repo_root, ["log", "--all", "--name-only", "--pretty=format:__COMMIT__%h"])
    if out:
        current_commit = ""
        seen = set()
        for raw in out.splitlines():
            line = raw.strip()
            if not line:
                continue
            if line.startswith("__COMMIT__"):
                current_commit = line[len("__COMMIT__"):]
                continue
            base = os.path.basename(line)
            if is_sensitive_filename(base) and line not in seen:
                seen.add(line)
                errors.append(
                    f"git history ({current_commit}): [REDACTED] sensitive file committed ({line})"
                )

    diff_out = _git_output(
        repo_root,
        ["log", "--all", "-n", "100", "-p", "--unified=0", "--pretty=format:__COMMIT__%h"],
    )
    if not diff_out:
        return
    current_commit = ""
    skip_current_file = False
    seen_diff = set()
    for raw in diff_out.splitlines():
        if raw.startswith("__COMMIT__"):
            current_commit = raw[len("__COMMIT__"):].strip()
            skip_current_file = False
            continue
        if raw.startswith("+++ "):
            path_part = raw[4:].strip()
            if path_part.startswith("b/"):
                path_part = path_part[2:]
            skip_current_file = _should_skip_text_scan(os.path.basename(path_part))
            continue
        if skip_current_file or not raw.startswith("+"):
            continue
        added_line = raw[1:]
        for label, pat in SECRET_PATTERNS:
            m = pat.search(added_line)
            if m:
                if label in ("uri_with_credentials", "bearer_token") and _is_placeholder_value(m.group(0)):
                    continue
                key = (current_commit, label)
                if key not in seen_diff:
                    seen_diff.add(key)
                    errors.append(
                        f"git history ({current_commit}): [REDACTED] potential secret in diff ({label})"
                    )


def check_text_hygiene(full_path, rel_path, errors, warnings=None, check_dashes=True, check_abs_paths=True):
    fn = os.path.basename(full_path)
    if is_sensitive_filename(fn):
        errors.append(f"{rel_path}: [REDACTED] sensitive file detected (content not read)")
        return
    if _should_skip_text_scan(fn):
        return
    try:
        if os.path.getsize(full_path) > MAX_SCAN_BYTES:
            return
        with open(full_path, "r", encoding="utf-8") as fh:
            content = fh.read()
    except (OSError, UnicodeDecodeError):
        return

    is_self = os.path.realpath(full_path) == os.path.realpath(__file__)
    secret_sink = warnings if (warnings is not None and _is_test_or_fixture_path(rel_path)) else errors
    for lineno, line in enumerate(content.splitlines(), 1):
        for label, pat in SECRET_PATTERNS:
            m = pat.search(line)
            if m:
                if label in ("uri_with_credentials", "bearer_token") and _is_placeholder_value(m.group(0)):
                    continue
                secret_sink.append(f"{rel_path}:{lineno}: [REDACTED] potential secret detected ({label})")
        if not is_self:
            m_assign = HARDCODED_ASSIGN_RE.search(line)
            if m_assign:
                assigned_val = m_assign.group(1) or m_assign.group(2) or ""
                if assigned_val and not _is_placeholder_value(assigned_val):
                    secret_sink.append(
                        f"{rel_path}:{lineno}: [REDACTED] potential secret detected (hardcoded_assignment)"
                    )

    if check_abs_paths and not is_self:
        for pat in ABS_PATH_PATTERNS:
            if pat.search(content):
                errors.append(f"{rel_path}: local absolute path detected ({pat.pattern})")

    if check_dashes:
        prose_only = strip_fenced_code_blocks(content)
        if "\u2013" in prose_only or "\u2014" in prose_only:
            errors.append(f"{rel_path}: contains en-dash or em-dash")


def validate_project_blind(repo_root):
    errors = []
    warnings = []
    tracked, ignored = _get_git_status_sets(repo_root)

    if not os.path.isfile(os.path.join(repo_root, "README.md")):
        warnings.append("README.md not found at repository root")
    if not any(os.path.isfile(os.path.join(repo_root, n)) for n in ("LICENSE", "LICENSE.md", "LICENSE.txt")):
        warnings.append("LICENSE not found at repository root")

    gitignore_path = os.path.join(repo_root, ".gitignore")
    if not os.path.isfile(gitignore_path):
        errors.append(".gitignore not found at repository root (required to protect .env and private keys)")
    else:
        try:
            gi_text = open(gitignore_path, "r", encoding="utf-8").read()
            if ".env" not in gi_text:
                warnings.append(".gitignore does not mention .env")
            if "*.pem" not in gi_text and "*.key" not in gi_text:
                warnings.append(".gitignore does not mention *.pem or *.key")
        except (OSError, UnicodeDecodeError):
            pass

    for cur_root, dirs, files in os.walk(repo_root):
        dirs[:] = sorted(d for d in dirs if d not in EXCLUDED_DIRS)
        for fn in sorted(files):
            full = os.path.join(cur_root, fn)
            rel = os.path.relpath(full, repo_root).replace("\\", "/")
            if os.path.islink(full) and not os.path.exists(full):
                errors.append(f"{rel}: broken symlink")
                continue

            is_ignored = tracked is not None and rel not in tracked and rel in ignored

            if not is_ignored:
                try:
                    fsize = os.path.getsize(full)
                    if fsize > FILE_SIZE_ERROR_BYTES:
                        errors.append(f"{rel}: file size ({fsize / (1024 * 1024):.1f} MB) exceeds GitHub 100 MB limit")
                    elif fsize > FILE_SIZE_WARN_BYTES:
                        warnings.append(f"{rel}: file size ({fsize / (1024 * 1024):.1f} MB) exceeds GitHub 50 MB warning")
                except OSError:
                    pass

            if is_sensitive_filename(fn):
                if is_ignored:
                    warnings.append(
                        f"{rel}: [REDACTED] local sensitive file present (ignored by .gitignore; do not include in archives)"
                    )
                else:
                    errors.append(
                        f"{rel}: [REDACTED] sensitive file exposed (unignored or tracked; content not read)"
                    )
                    if fn.lower().endswith(".sql"):
                        check_pii_in_file(full, rel, warnings)
                continue

            if is_ignored:
                continue

            check_pii_in_file(full, rel, warnings)
            check_text_hygiene(full, rel, errors, warnings=warnings, check_dashes=False, check_abs_paths=True)

    check_git_user_email(repo_root, warnings)
    check_git_history_sensitive_files(repo_root, errors)
    return errors, warnings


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
            rel_lower = rel.replace("\\", "/").lower()
            check_dashes = (
                is_md
                and fn.lower() not in REPO_GOV_MD
                and (rel_lower in ("skill.md", "readme.md") or rel_lower.startswith("references/"))
            )
            check_text_hygiene(full, rel, errors, warnings=warnings, check_dashes=check_dashes)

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
    parser = argparse.ArgumentParser(
        description="Validate Agent Skills repos (A1/A2) or run blind secret scan for software repos (Perfil B)."
    )
    parser.add_argument("repo_root", nargs="?", default=".", help="Path to target repository")
    parser.add_argument(
        "--profile",
        choices=("auto", "A1", "A2", "B"),
        default="auto",
        help="Validation profile: auto/A1/A2 for Agent Skills, B for blind secret scan on any software repo",
    )
    parser.add_argument(
        "--blind-scan",
        action="store_true",
        help="Alias for --profile B (blind secret and .env scan without printing secret values)",
    )
    args = parser.parse_args()
    repo_root = args.repo_root
    if not os.path.isdir(repo_root):
        print(f"ERROR: directory not found: {repo_root}")
        return 1

    if args.blind_scan or args.profile == "B":
        all_errors, all_warnings = validate_project_blind(repo_root)
        all_errors = list(dict.fromkeys(all_errors))
        all_warnings = list(dict.fromkeys(all_warnings))
        for w in all_warnings:
            print(f"WARN: {w}")
        for e in all_errors:
            print(f"ERROR: {e}")
        if all_errors:
            print(f"FAILED: {len(all_errors)} error(s), {len(all_warnings)} warning(s) [blind scan Perfil B]")
            return 1
        print(f"OK: blind scan (Perfil B) passed, 0 errors, {len(all_warnings)} warning(s)")
        return 0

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

    # Scan root-level files for multi-skill repos (Perfil A2); Perfil A1 is covered by validate_skill_dir
    root_real = os.path.realpath(repo_root)
    root_is_skill = any(os.path.realpath(s) == root_real for s, _ in skills)
    if not root_is_skill:
        for fn in sorted(os.listdir(repo_root)):
            full = os.path.join(repo_root, fn)
            if os.path.islink(full) and not os.path.exists(full):
                all_errors.append(f"{fn}: broken symlink")
                continue
            if os.path.isfile(full):
                if os.path.getsize(full) == 0:
                    if fn not in ALLOWED_EMPTY_FILES:
                        all_errors.append(f"{fn}: file is empty")
                    continue
                is_readme = fn.lower() == "readme.md"
                check_text_hygiene(full, fn, all_errors, warnings=all_warnings, check_dashes=is_readme)

    for skill_dir, enforce_folder_match in skills:
        errs, warns = validate_skill_dir(skill_dir, enforce_folder_match)
        all_errors.extend(errs)
        all_warnings.extend(warns)

    check_git_history_sensitive_files(repo_root, all_errors)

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
