# Templates de Arquivos de Repositório (Skills e Projetos)

**Quando usar:** ao criar ou completar arquivos de governança (`README.md`, `LICENSE`, `.gitignore`, `SECURITY.md`, `CONTRIBUTING.md`, `CHANGELOG.md` ou templates de issue/PR).

Use os blocos abaixo apenas como **esqueleto de referência**. Antes de redigir `README.md` ou arquivos de governança, leia os arquivos reais do projeto para captar a nuance, o foco principal real, a stack e o público-alvo, adaptando o texto sob medida em vez de preencher frases genéricas.

- **Preservação de arquivos existentes:** nunca sobrescreva `README.md`, `LICENSE` ou `.gitignore` já existentes sem apresentar diff e obter aprovação explícita do usuário.
- **Repositórios privados:** omita arquivos de governança pública (`SECURITY.md`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md` e templates de issue), mantendo apenas o necessário para o time.

## 1. Estrutura de `README.md`

### 1.1 Variante Single-Skill (`SKILL.md` na raiz)

````markdown
# [Nome da Skill]

[1 ou 2 frases diretas dizendo o que a skill faz e qual problema resolve.]

## Requisitos

- [Liste se exige subagentes, Python 3, ferramentas específicas ou se funciona apenas com texto.]

## Como funciona

- [Resumo objetivo do fluxo em 3 a 6 bullets curtos.]

## Estrutura

- `SKILL.md`: instruções principais e regras de acionamento.
- `references/`: [descreva brevemente se existir; remova se não existir.]
- `scripts/`: [descreva brevemente se existir; remova se não existir.]
- `assets/`: [descreva brevemente se existir; remova se não existir.]

## Instalação

Baixe `[nome-da-skill].zip` na aba [Releases](https://github.com/<SEU-USUARIO>/<REPO>/releases) e importe pela interface de skills, ou clone o repositório (`git clone https://github.com/<SEU-USUARIO>/<REPO>.git`) diretamente na pasta `[nome-da-skill]` dentro do diretório de skills do seu agente:

- **Chats e apps com suporte a Agent Skills (upload do `.zip`):** Claude (Claude.ai), Gemini (web e Chrome), ChatGPT (planos com Skills) e Grok Build
- **Claude Code:** `~/.claude/skills/<nome-da-skill>` ou `.claude/skills/<nome-da-skill>`
- **Google Antigravity, Codex, Grok Build, OpenCode, Roo Code e padrão aberto:** `.agents/skills/<nome-da-skill>`
- **Cursor:** `.cursor/skills/<nome-da-skill>`
- **GitHub Copilot e VS Code:** `.github/skills/<nome-da-skill>`
- **Gemini CLI:** `~/.gemini/skills/<nome-da-skill>` ou `.gemini/skills/<nome-da-skill>`

## Licença

Distribuído sob a licença [MIT]. Veja [LICENSE](LICENSE).
````

### 1.2 Variante Multi-Skill (`skills/<nome>/SKILL.md` ou `skills/<categoria>/<nome>/SKILL.md`)

````markdown
# [Nome do Repositório de Skills]

[1 ou 2 frases diretas explicando o conjunto de skills deste repositório.]

## Skills disponíveis

| Skill | Descrição | Caminho |
|---|---|---|
| `[nome-skill-1]` | [Resumo curto] | `skills/[nome-skill-1]/SKILL.md` |
| `[nome-skill-2]` | [Resumo curto] | `skills/[nome-skill-2]/SKILL.md` |

## Instalação

Baixe o `.zip` individual da skill desejada na aba [Releases](https://github.com/<SEU-USUARIO>/<REPO>/releases) e importe pela interface de skills, ou clone o repositório (`git clone https://github.com/<SEU-USUARIO>/<REPO>.git`) e copie a subpasta da skill para o diretório de skills do seu agente (`.claude/skills/`, `.agents/skills/`, `.github/skills/` ou `.gemini/skills/`).

## Licença

Distribuído sob a licença [MIT]. Veja [LICENSE](LICENSE).
````

## 2. `.gitignore`

```gitignore
# Sistema operacional
.DS_Store
._*
Thumbs.db
Desktop.ini

# Editores e IDEs
.vscode/
.idea/
*.swp

# Ambientes e caches
__pycache__/
*.py[cod]
.pytest_cache/
.venv/
venv/
node_modules/

# Segredos locais
.env
.env.*
!.env.example
*.pem
*.key

# Pacotes e temporários locais
*.zip
dist/
build/
tmp/
```

## 3. `LICENSE` (Somente após escolha do usuário)

**Nunca crie `LICENSE` assumindo `MIT` por conta própria.** Pergunte primeiro qual licença o usuário deseja (`MIT`, `Apache-2.0`, `GPL-3.0`, `BSD-3-Clause`, proprietária ou sem licença). Se o usuário escolher `MIT`, substitua `[ANO]` e `[TITULAR]` abaixo; para outra licença open source, use o texto oficial SPDX correspondente; para código proprietário, registre aviso de todos os direitos reservados.

```text
MIT License

Copyright (c) [ANO] [TITULAR]

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## 4. `SECURITY.md` (Repositórios Públicos)

```markdown
# Política de Segurança

Instruções de skills são lidas como contexto confiável por agentes de IA. Se você encontrar qualquer risco de prompt injection, execução indevida de comandos, vazamento de dados ou script inseguro neste repositório, reporte de forma privada antes de abrir uma issue pública.

## Versões suportadas

Apenas a release mais recente (branch `main` e última tag `v1.x`) recebe correções de segurança.

## Como reportar

- Use a aba **Security -> Advisories -> Report a vulnerability** deste repositório no GitHub (quando habilitada), ou envie e-mail para `[EMAIL-DE-SEGURANCA]`.
- Inclua o arquivo afetado, os passos para reproduzir e o impacto observado.
```

## 5. `CONTRIBUTING.md` (Repositórios Públicos)

**Nota:** ajuste o comando de validação abaixo para `scripts/validate_skill_repo.py` apenas se o próprio repositório mantiver o validador em `scripts/`.

````markdown
# Como Contribuir

1. Faça um fork, clone o seu fork e crie uma branch a partir da `main` atualizada (`git switch -c fix/ajuste-regra`).
2. Mantenha `SKILL.md` enxuto (abaixo de 500 linhas), use caminhos relativos com `/` e, em repositórios multi-skill, garanta que o nome da pasta da skill em `skills/` seja idêntico ao campo `name` no frontmatter.
3. Rode a validação local antes de enviar:

   ```bash
   python3 .github/scripts/validate_skill_repo.py .
   ```

4. Envie a branch (`git push -u origin fix/ajuste-regra`) e abra o Pull Request explicando o problema encontrado e o que mudou.
````

## 6. `CHANGELOG.md`

```markdown
# Changelog

Todas as mudanças relevantes deste repositório são registradas aqui, seguindo Versionamento Semântico (tags `vX.Y.Z`).

## [Unreleased]

## [1.0.0] - AAAA-MM-DD

### Adicionado

- Primeira versão pública da skill.
```

## 7. `CODE_OF_CONDUCT.md` (Repositórios Públicos)

```markdown
# Código de Conduta

Este projeto adota o padrão **Contributor Covenant 2.1**. Todos os participantes devem manter respeito em issues, Pull Requests e discussões, sem assédio, discriminação ou ataques pessoais.

Casos de conduta inadequada podem ser reportados de forma confidencial ao mantenedor em `[EMAIL-DE-SEGURANCA]`. Texto integral em: https://www.contributor-covenant.org/version/2/1/code_of_conduct/
```

## 8. Templates de Issue e Pull Request (Repositórios Públicos)

**Arquivo `.github/ISSUE_TEMPLATE/config.yml`:**

```yaml
blank_issues_enabled: true
contact_links:
  - name: Reportar vulnerabilidade de segurança
    url: https://github.com/<SEU-USUARIO>/<REPO>/security/advisories/new
    about: Use este canal privado para falhas de segurança ou prompt injection
```

**Arquivo `.github/ISSUE_TEMPLATE/bug_report.md`** (remova a seção `Skill afetada` em repositórios de skill única).

```markdown
---
name: Reportar erro na skill
about: Relate um erro de acionamento, instrução ambígua ou falha de validação
title: "[Bug] "
labels: ['bug']
assignees: ''
---

## Skill afetada

Informe o nome da skill (para repositórios multi-skill).

## O que aconteceu

Descreva o comportamento inesperado.

## Prompt usado

Cole o pedido que acionou (ou falhou em acionar) a skill.

## Comportamento esperado

Descreva o que deveria ter acontecido.
```

**Arquivo `.github/PULL_REQUEST_TEMPLATE.md`:**

```markdown
## O que mudou

- [Descreva de forma objetiva a alteração]

## Checklist

- [ ] `SKILL.md` mantém frontmatter válido (`name` 1-64 chars kebab-case, `description <= 1024`, corpo <= 500 linhas)
- [ ] Todos os links para `references/`, `scripts/`, `assets/` e `templates/` foram conferidos
- [ ] Nenhum segredo ou caminho local absoluto foi incluído
- [ ] Validação local executada sem erros (`python3 .github/scripts/validate_skill_repo.py .`)
```

## 9. Templates para Apps, Sites e Software Comum (Perfil B)

**Adaptação de governança no Perfil B:** se reutilizar `SECURITY.md`, `CONTRIBUTING.md`, `PULL_REQUEST_TEMPLATE.md` ou templates de issue das seções acima em projetos de software comum, remova todas as referências a `SKILL.md`, frontmatter de skill e `validate_skill_repo.py`, trocando pelos comandos reais de lint, teste e build do projeto.

### `README.md` para App / Site / Software
````markdown
# <NOME-DO-PROJETO>

Resumo direto em 1 ou 2 frases explicando o que o app ou site resolve e para quem é.

## Stack principal
- Frontend / UI: <ex.: Next.js, React, Tailwind>
- Backend / Banco: <ex.: Node, FastAPI, PostgreSQL>

## Pré-requisitos
- <ex.: Node 20+, pnpm ou Python 3.11+>

## Como rodar localmente
```bash
git clone https://github.com/<SEU-USUARIO>/<REPO>.git
cd <REPO>
cp .env.example .env
npm install
npm run dev
```

## Variáveis de ambiente
Documente as chaves necessárias sem valores reais (ex.: `DATABASE_URL`, `API_KEY`).

## Scripts úteis
- `npm run lint`: checagem de estilo e regras
- `npm run typecheck`: validação de tipos
- `npm test`: suíte de testes
- `npm run build`: build de produção

## Licença
Distribuído sob a licença [DEFINIR LICENCA COM O USUARIO]. Veja [LICENSE](LICENSE).
````

### `.gitignore` completo para Apps, Sites e Código
```gitignore
# Dependências e builds
node_modules/
.pnpm-store/
dist/
build/
out/
target/
vendor/
.dart_tool/
Pods/
.gradle/
.next/
.nuxt/
.vercel/
.wrangler/

# Python
__pycache__/
*.py[cod]
.venv/
venv/
.pytest_cache/

# Segredos, infra e dados locais (mantém o exemplo)
.env
.env.*
*.env
!.env.example
*.pem
*.key
*.p12
*.kubeconfig
terraform.tfstate*
*.sqlite
*.sqlite3
*.db
*.har

# Logs, caches e sistema
*.log
npm-debug.log*
coverage/
.DS_Store
__MACOSX/
Thumbs.db
.vscode/*
!.vscode/extensions.json
```

### `.env.example` seguro
```env
# Banco e autenticação
DATABASE_URL="postgresql://user:password@localhost:5432/app"
AUTH_SECRET="troque-por-segredo-aleatorio"

# URL pública do app/site
NEXT_PUBLIC_APP_URL="http://localhost:3000"
```
