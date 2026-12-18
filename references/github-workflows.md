# Workflows do GitHub Actions para Agent Skills

**Quando usar:** quando o repositório precisar configurar ou atualizar workflows de GitHub Actions para CI (`validate-skill.yml`/testes) ou Release em `.zip`.

Ambos os workflows suportam repositório de skill única (`SKILL.md` na raiz) e multi-skill (`skills/<nome>/SKILL.md` ou `skills/<categoria>/<nome>/SKILL.md`).

## 1. `.github/workflows/validate-skill.yml`

Resolve automaticamente o validador em `scripts/validate_skill_repo.py` ou `.github/scripts/validate_skill_repo.py`.

```yaml
name: Validate Skill

on:
  push:
    branches: [main, master]
  pull_request:
  workflow_dispatch:

permissions:
  contents: read

concurrency:
  group: validate-${{ github.ref }}
  cancel-in-progress: ${{ github.event_name == 'pull_request' }}

jobs:
  validate:
    runs-on: ubuntu-latest
    timeout-minutes: 15
    steps:
      - name: Checkout repository
        uses: actions/checkout@v7
        with:
          persist-credentials: false

      - name: Set up Python
        uses: actions/setup-python@v7
        with:
          python-version: "3.12"

      - name: Validate skill structure and links
        run: |
          if [ -f scripts/validate_skill_repo.py ]; then
            python3 scripts/validate_skill_repo.py .
          elif [ -f .github/scripts/validate_skill_repo.py ]; then
            python3 .github/scripts/validate_skill_repo.py .
          else
            echo "ERROR: validate_skill_repo.py not found in scripts/ or .github/scripts/" >&2
            exit 1
          fi
```

## 2. `.github/workflows/release-zip.yml`

Empacota cada skill em `.zip` limpo (sem symlinks, arquivos de governança ou temporários) e cria ou atualiza a GitHub Release via `gh release` nativo do runner `ubuntu-latest`.

```yaml
name: Release Skill Zip

on:
  push:
    tags:
      - "v[0-9]+.[0-9]+.[0-9]+*"

permissions:
  contents: write

concurrency:
  group: release-${{ github.ref }}
  cancel-in-progress: false

jobs:
  release:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout repository
        uses: actions/checkout@v7
        with:
          persist-credentials: false

      - name: Set up Python
        uses: actions/setup-python@v7
        with:
          python-version: "3.12"

      - name: Validate before packaging
        run: |
          if [ -f scripts/validate_skill_repo.py ]; then
            python3 scripts/validate_skill_repo.py .
          elif [ -f .github/scripts/validate_skill_repo.py ]; then
            python3 .github/scripts/validate_skill_repo.py .
          else
            echo "ERROR: validate_skill_repo.py not found in scripts/ or .github/scripts/" >&2
            exit 1
          fi

      - name: Package clean skill zip(s)
        run: |
          python3 - << 'PY'
          import os, re, zipfile

          os.makedirs("dist", exist_ok=True)
          exclude_dirs = {
              ".git", ".github", "dist", "build", "tmp",
              "__pycache__", ".pytest_cache", ".venv", "venv",
              "node_modules", ".vscode", ".idea",
          }
          exclude_files = {
              ".gitignore", ".gitattributes", ".editorconfig",
              ".DS_Store", "Thumbs.db", "Desktop.ini",
              "SECURITY.md", "CONTRIBUTING.md", "CHANGELOG.md", "CODE_OF_CONDUCT.md",
          }

          def get_skill_name(skill_md_path):
              text = open(skill_md_path, encoding="utf-8").read().replace("\r\n", "\n").replace("\r", "\n")
              m_fm = re.match(r"^\ufeff?---[ \t]*\n(.*?)\n---[ \t]*(?:\n|$)", text, re.DOTALL)
              if not m_fm:
                  raise SystemExit(f"Missing or unclosed frontmatter in {skill_md_path}")
              m = re.search(r"""^name:\s*["']?([a-z0-9-]+)["']?\s*$""", m_fm.group(1), re.M)
              if not m:
                  raise SystemExit(f"Missing valid name in {skill_md_path}")
              return m.group(1)

          def find_root_license():
              for cand in ("LICENSE", "LICENSE.md", "LICENSE.txt"):
                  if os.path.isfile(cand):
                      return cand
              return None

          def pack_dir(src_dir, skill_name, fallback_license=None):
              out_zip = os.path.join("dist", f"{skill_name}.zip")
              has_license = False
              with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED) as zf:
                  for root, dirs, files in os.walk(src_dir):
                      dirs[:] = sorted(d for d in dirs if d not in exclude_dirs)
                      for fn in sorted(files):
                          if (
                              fn in exclude_files
                              or fn.startswith((".env", "._"))
                              or fn.endswith((".zip", ".pyc", ".pyo", ".pem", ".key", ".swp"))
                          ):
                              continue
                          full = os.path.join(root, fn)
                          if os.path.islink(full):
                              continue
                          rel = os.path.relpath(full, src_dir)
                          if rel in ("LICENSE", "LICENSE.md", "LICENSE.txt"):
                              has_license = True
                          zf.write(full, os.path.join(skill_name, rel))
                  if fallback_license and not has_license and os.path.isfile(fallback_license):
                      zf.write(fallback_license, os.path.join(skill_name, os.path.basename(fallback_license)))
              print(f"Created {out_zip}")

          packed = 0
          root_license = find_root_license()
          if os.path.isfile("SKILL.md"):
              pack_dir(".", get_skill_name("SKILL.md"))
              packed += 1
          elif os.path.isdir("skills"):
              for entry in sorted(os.listdir("skills")):
                  if entry in exclude_dirs:
                      continue
                  sub = os.path.join("skills", entry)
                  if not os.path.isdir(sub):
                      continue
                  skill_md = os.path.join(sub, "SKILL.md")
                  if os.path.isfile(skill_md):
                      pack_dir(sub, get_skill_name(skill_md), fallback_license=root_license)
                      packed += 1
                  else:
                      for child in sorted(os.listdir(sub)):
                          if child in exclude_dirs:
                              continue
                          child_dir = os.path.join(sub, child)
                          child_md = os.path.join(child_dir, "SKILL.md")
                          if os.path.isdir(child_dir) and os.path.isfile(child_md):
                              pack_dir(child_dir, get_skill_name(child_md), fallback_license=root_license)
                              packed += 1
          if packed == 0:
              raise SystemExit("No SKILL.md found at root or under skills/")
          PY

      - name: Create or update GitHub Release with zip assets
        env:
          GH_TOKEN: ${{ secrets.GITHUB_TOKEN }}
        run: |
          shopt -s nullglob
          zips=(dist/*.zip)
          if [ ${#zips[@]} -eq 0 ]; then
            echo "ERROR: no .zip assets generated in dist/" >&2
            exit 1
          fi
          if gh release view "${GITHUB_REF_NAME}" >/dev/null 2>&1; then
            gh release upload "${GITHUB_REF_NAME}" "${zips[@]}" --clobber
          else
            prerelease_flag=()
            if [[ "${GITHUB_REF_NAME}" == *-* ]]; then
              prerelease_flag=(--prerelease)
            fi
            gh release create "${GITHUB_REF_NAME}" \
              --title "${GITHUB_REF_NAME}" \
              --generate-notes \
              "${prerelease_flag[@]}" \
              -- "${zips[@]}"
          fi
```

## 3. Workflows para Apps, Sites e Software Comum (Perfil B)

### `.github/workflows/ci.yml` (Node/TS com lint, typecheck, test e build)

**Adaptação à stack detectada:** este modelo assume Node com `npm`; adapte o setup, o cache e os comandos quando o projeto usar `pnpm`, `yarn`, `bun`, Python (`pytest`/`ruff`), Go (`go test`), Rust (`cargo test`) ou HTML estático (validação leve sem build).

```yaml
name: CI

on:
  push:
    branches: [main, master]
  pull_request:
  workflow_dispatch:

permissions:
  contents: read

concurrency:
  group: ci-${{ github.ref }}
  cancel-in-progress: ${{ github.event_name == 'pull_request' }}

jobs:
  verify:
    runs-on: ubuntu-latest
    timeout-minutes: 15
    steps:
      - name: Checkout repository
        uses: actions/checkout@v7
        with:
          persist-credentials: false

      - name: Setup Node.js
        uses: actions/setup-node@v7
        with:
          node-version: '22'
          cache: 'npm'

      - name: Install dependencies
        run: npm ci

      - name: Lint and typecheck
        run: |
          npm run lint --if-present
          npm run typecheck --if-present

      - name: Run tests and build
        run: |
          npm test --if-present
          npm run build --if-present
```

### `.github/workflows/release-app.yml` (Tag SemVer -> Build + Release)

**Alvos especiais e notas de release:** para plugin Obsidian, publique tags sem prefixo `v` (`1.0.0`) e anexe `main.js`, `manifest.json` e `styles.css` soltos na Release; para extensão Chrome/WebExtension, garanta `manifest.json` na raiz do `.zip`. Quando o repositório mantiver `CHANGELOG.md` atualizado, prefira passar as notas da versão com `--notes-file` em vez de `--generate-notes`.

```yaml
name: Release App

on:
  push:
    tags:
      - 'v[0-9]+.[0-9]+.[0-9]+*'

permissions:
  contents: write

concurrency:
  group: release-${{ github.ref }}
  cancel-in-progress: false

jobs:
  release:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout repository
        uses: actions/checkout@v7
        with:
          persist-credentials: false

      - name: Setup Node.js
        uses: actions/setup-node@v7
        with:
          node-version: '22'
          cache: 'npm'

      - name: Install, test and build
        run: |
          npm ci
          npm test --if-present
          npm run build --if-present

      - name: Package build artifact
        env:
          REPO_NAME: ${{ github.event.repository.name }}
          TAG: ${{ github.ref_name }}
        run: |
          mkdir -p release_assets
          zip_path="release_assets/${REPO_NAME}-${TAG}.zip"
          out_dir=""
          for candidate in dist build out; do
            if [ -d "$candidate" ]; then
              out_dir="$candidate"
              break
            fi
          done
          if [ -n "$out_dir" ]; then
            extra_files=()
            for f in README.md LICENSE LICENSE.md LICENSE.txt; do
              [ -f "$f" ] && extra_files+=("$f")
            done
            zip -r "$zip_path" "$out_dir" "${extra_files[@]}"
          else
            git archive --format=zip -o "release_assets/${REPO_NAME}-${TAG}.zip" HEAD
          fi

      - name: Publish GitHub Release
        env:
          GH_TOKEN: ${{ github.token }}
          TAG: ${{ github.ref_name }}
        run: |
          shopt -s nullglob
          zips=(release_assets/*.zip)
          if [ ${#zips[@]} -eq 0 ]; then
            echo "ERROR: no .zip assets generated in release_assets/" >&2
            exit 1
          fi
          if gh release view "$TAG" >/dev/null 2>&1; then
            gh release upload "$TAG" "${zips[@]}" --clobber
          else
            prerelease_flag=()
            if [[ "$TAG" == *-* ]]; then
              prerelease_flag=(--prerelease)
            fi
            gh release create "$TAG" --title "$TAG" --generate-notes "${prerelease_flag[@]}" -- "${zips[@]}"
          fi
```
