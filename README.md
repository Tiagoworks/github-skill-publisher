# GitHub Skill Publisher

Muita skill excelente morre em um repositório pelado: o frontmatter sobe com campo inválido, faltam instruções claras de instalação, o `.zip` da Release carrega arquivos temporários e ninguém confia no pacote para rodar no próprio agente. O **GitHub Skill Publisher** é uma **Agent Skill** no padrão aberto `SKILL.md` feita para auditar, estruturar, documentar e empacotar repositórios de Agent Skills prontos para publicação no GitHub, tanto no layout de skill única quanto multi-skill (plano ou agrupado por categoria).

## O que a skill resolve antes do `git push`

Em vez de revisar manualmente arquivos de governança, regras da especificação Agent Skills e YAML de GitHub Actions toda vez que você publica uma pasta, a skill executa um fluxo em 5 passos com verificação automatizada.

- **Auditoria determinística em Python:** roda `scripts/validate_skill_repo.py` para validar frontmatter YAML (`name` em `kebab-case` de 1 a 64 caracteres e `description` de até 1024 caracteres), checar o teto de 500 linhas no corpo do `SKILL.md`, verificar links locais em `references/`, `scripts/`, `assets/` e `templates/`, barrar caminhos absolutos locais e acusar segredos ou chaves de API expostos.
- **Estrutura completa de repositório:** cria `README.md` direto e sem clichês de IA, `LICENSE` e `.gitignore`. Quando o repositório for público, monta também `SECURITY.md`, `CONTRIBUTING.md`, `CHANGELOG.md`, `CODE_OF_CONDUCT.md`, `.github/PULL_REQUEST_TEMPLATE.md` e templates de Issue.
- **CI de validação e Release em `.zip`:** gera `.github/workflows/validate-skill.yml` (rodando em `push`, `pull_request` e `workflow_dispatch`) e `.github/workflows/release-zip.yml` (disparado em tags SemVer `vX.Y.Z` para empacotar um `.zip` limpo só com a pasta da skill e publicar via `gh release`). Todos os workflows nascem com permissões mínimas e `persist-credentials: false`.
- **Protocolo opcional de dados do autor:** antes de gerar `README.md`, `LICENSE`, `SECURITY.md`, `CODE_OF_CONDUCT.md` e `.github/ISSUE_TEMPLATE/config.yml`, pergunta em uma única mensagem opcional por usuário/organização do GitHub, nome do repositório, titular do copyright, e-mail de segurança, visibilidade e licença. Nenhum dado pessoal fica gravado na skill; qualquer campo omitido recebe placeholders explícitos (`<SEU-USUARIO>`, `<REPO>`, `[TITULAR]`, `[ANO]`, `[EMAIL-DE-SEGURANCA]`).

## Limites de segurança e autonomia

A skill atua exclusivamente na camada de publicação, documentação, CI e empacotamento:

- **Freio de escopo:** nunca altera a lógica interna do `SKILL.md` nem de scripts da skill alvo durante o preparo do repositório.
- **Bloqueio de segredos:** se o validador encontrar token, credencial ou defeito fora do escopo de empacotamento, o processo para e exibe o erro literal para decisão humana.
- **Sem publicação silenciosa:** nunca executa `git push` nem cria tags remotas sem confirmação explícita sua. No final, entrega os comandos prontos em ordem segura e a lista curta do que configurar na interface do GitHub (About, Secret scanning, Push protection e proteção da branch `main`).

## Exemplos de pedidos que acionam a skill

```text
Audita a pasta minha-skill/ e prepara tudo para publicar como repositório público no GitHub com Release em .zip.
```

```text
Tenho 6 Agent Skills organizadas em skills/ por categoria. Monta o repositório multi-skill com validação no GitHub Actions, gerando direto com placeholders.
```

```text
Confere antes do git push se o frontmatter, os links de references/ e os workflows desta skill passam no validador.
```

## Estrutura da skill

```text
preparar-pushing-github/
├── SKILL.md
├── README.md
├── LICENSE
├── references/
│   ├── github-workflows.md
│   └── repo-templates.md
└── scripts/
    └── validate_skill_repo.py
```

- `SKILL.md`: regras de acionamento, protocolo opcional de dados do autor e fluxo em 5 passos.
- `references/repo-templates.md`: modelos de `README.md` (single-skill e multi-skill), `.gitignore`, `LICENSE`, `SECURITY.md`, `CONTRIBUTING.md`, `CHANGELOG.md`, `CODE_OF_CONDUCT.md` e templates de Issue e PR.
- `references/github-workflows.md`: workflows de validação contínua e publicação automática de `.zip` na aba Releases.
- `scripts/validate_skill_repo.py`: validador determinístico para repositórios de skill única e multi-skill.

## Requisitos e instalação

- **Agente:** funciona em qualquer ambiente compatível com o padrão **Agent Skills**.
- **Validação local e CI:** exige Python 3 para rodar `scripts/validate_skill_repo.py` localmente e GitHub Actions com `gh` CLI (já disponível no runner padrão) para gerar Releases com `.zip`.

Baixe `preparar-pushing-github.zip` na aba **Releases** e importe pela interface de skills, ou copie a pasta `preparar-pushing-github/` para o diretório de skills do seu agente:

- **Chats e apps com suporte a Agent Skills (upload do `.zip`):** Claude (Claude.ai), Gemini (web e Chrome), ChatGPT (planos com Skills) e Grok Build
- **Claude Code:** `~/.claude/skills/preparar-pushing-github` ou `.claude/skills/preparar-pushing-github`
- **Google Antigravity, Codex, Grok Build, OpenCode, Roo Code e padrão aberto:** `.agents/skills/preparar-pushing-github`
- **Cursor:** `.cursor/skills/preparar-pushing-github`
- **GitHub Copilot e VS Code:** `.github/skills/preparar-pushing-github`
- **Gemini CLI:** `~/.gemini/skills/preparar-pushing-github` ou `.gemini/skills/preparar-pushing-github`

## Licença

Distribuído sob a licença MIT. Veja o texto integral em [LICENSE](LICENSE).
