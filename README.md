# Preparar Pushing GitHub

Repositórios sem preparo costumam subir com `.env` exposto, `.gitignore` incompleto, `README.md` genérico ou, no caso de Agent Skills, frontmatter inválido e `.zip` de Release sujo. O **Preparar Pushing GitHub** é uma **Skill Agent** no padrão aberto `SKILL.md` feita para auditar, estruturar, documentar e publicar tanto **Agent Skills (Perfis A1 e A2)** quanto **projetos comuns de software, apps, sites, CLIs ou docs (Perfil B)** no GitHub. Otimizada para economia de janela de contexto (carregamento progressivo).

**Tipo:** Skill Agent (opera em etapas obrigatórias com gates de validação e carregamento progressivo de referências para economizar janela de contexto).

## O que a skill resolve antes do `git push`

Em vez de revisar manualmente arquivos de governança, regras da especificação Agent Skills, `.gitignore` e YAML de GitHub Actions toda vez que você pública um repositório, a skill executa um fluxo em 5 passos com verificação automatizada.

- **Triagem de `.zip` e proteção de arquivos existentes:** achata pastas duplicadas (`app/app/`), limpa `__MACOSX/`, `.DS_Store`, `node_modules/` e caches de build, verifica se existe `.git/` embutido antes de iniciar e nunca sobrescreve `README.md`, `LICENSE` ou `.gitignore` já existentes sem exibir diff e obter aprovação.
- **Auditoria determinística para Agent Skills (Perfis A1/A2):** roda `scripts/validate_skill_repo.py` para validar frontmatter YAML (`name` em `kebab-case` de 1 a 64 caracteres e `description` de até 1024 caracteres), checar o teto de 500 linhas no corpo do `SKILL.md` e coerência de pasta (`ERROR` para nome divergente no Perfil A2; `WARN` no Perfil A1 ou acima de 500 linhas), verificar links locais em `references/`, `scripts/`, `assets/` e `templates/`, barrar caminhos absolutos locais e acusar segredos expostos.
- **Varredura cega anti-vazamento para projetos comuns (Perfil B):** roda `scripts/validate_skill_repo.py --profile B` sem abrir o conteúdo de `.env` ou chaves privadas, reportando apenas `arquivo:linha` e tipo (`[REDACTED]`), checando `.gitignore` e histórico Git. Se detectar qualquer vazamento, bloqueia o push até o saneamento e revalidação.
- **Visibilidade privada por padrão e governança proporcional:** adota **`privado`** como padrão seguro e exige confirmação explícita antes de `--public`. Em repositórios privados, mantém apenas `README.md` enxuto e `.gitignore` (omitindo `CODE_OF_CONDUCT.md`, `SECURITY.md` público, `CONTRIBUTING.md` de fork e templates de issue por padrão); em repositórios públicos, monta a governança completa quando solicitada.
- **Análise de nuance, licença e checagem pré-pública:** lê os arquivos reais do projeto antes de redigir `README.md`, pergunta qual licença usar sem presumir `MIT`, coleta dados opcionais do autor em uma única mensagem e verifica dependências copyleft (`GPL`/`AGPL`), necessidade de `THIRD_PARTY_NOTICES`/`NOTICE`, assets pagos e URLs `localhost` ou staging antes de abrir o repo ao público.
- **CI e Releases ajustados à stack:** detecta stack e lockfile (`npm`/`pnpm`/`yarn`/`bun`, Python, Go, Rust, HTML estático, plugin Obsidian ou extensão Chrome) antes de gerar workflows de CI (`test`/`lint`/`build`) e Release, além de gerar `.github/workflows/validate-skill.yml` e `.github/workflows/release-zip.yml` para skills (A1/A2), sempre com `permissions:` mínimas e `persist-credentials: false`.

## Limites de segurança e autonomia

A skill atua exclusivamente na camada de publicação, documentação, CI e empacotamento.

- **Freio de escopo:** nunca altera a lógica de negócio nem scripts internos do projeto ou skill alvo durante o preparo do repositório.
- **Bloqueio de segredos:** se detectar token, credencial ou defeito fora do escopo de publicação, interrompe o processo e exibe o arquivo/linha literal para decisão humana.
- **Pré-checagem de identidade e branch:** valida `gh auth status` (conta ou organização correta) e `git config user.email` (sugerindo `@users.noreply.github.com` em repo público), respeita o `defaultBranchRef` remoto (`main` ou `master`) e garante commit inicial antes de rodar `gh repo create --push`.
- **Dois modos de publicação:** quando há ambiente autenticado (`git`/`gh` ou GitHub MCP) e autorização explícita sua, executa diretamente criação de repositório (`gh repo create`), `commit`, `push`, branch/PR e Release; sem acesso remoto ou sem autorização, prepara tudo localmente e entrega a sequência exata de comandos pronta com o checklist curto da interface do GitHub (About, Secret scanning, Push protection e proteção da branch padrão).

## Exemplos de pedidos que acionam a skill

```text
Audita a pasta minha-skill/ (Perfil A1) e prepara tudo para publicar como repositório público no GitHub com Release em .zip.
```

```text
Tenho 6 Agent Skills organizadas em skills/ por categoria (Perfil A2). Monta o repositório multi-skill com validação no GitHub Actions.
```

```text
Prepara este app web em React/Node (Perfil B) para o primeiro push no GitHub. Confere o .gitignore, verifica se vazou alguma chave de API, cria o repo privado e faz o commit e push.
```

```text
Deu erro non-fast-forward no meu git push. Corrige o fluxo e sobe minha branch para abrir o PR.
```

## Estrutura da skill

```text
preparar-pushing-github/
├── SKILL.md
├── README.md
├── LICENSE
├── references/
│   ├── git-e-github-autonomo.md
│   ├── github-workflows.md
│   └── repo-templates.md
└── scripts/
    └── validate_skill_repo.py
```

- **`SKILL.md`:** regras de acionamento, perfis (A1, A2 e B), triagem de `.zip`, protocolo de dados do autor e fluxo em 5 passos.
- **`references/git-e-github-autonomo.md`:** guia de execução autônoma via `git`, `gh` CLI e GitHub MCP, além de diagnóstico e correção de erros de push.
- **`references/repo-templates.md`:** modelos de `README.md` (single-skill, multi-skill e projetos), `.gitignore`, `LICENSE`, `SECURITY.md`, `CONTRIBUTING.md`, `CHANGELOG.md`, `CODE_OF_CONDUCT.md` e templates de Issue e PR.
- **`references/github-workflows.md`:** workflows de validação contínua e publicação automática de `.zip` na aba Releases.
- **`scripts/validate_skill_repo.py`:** validador determinístico para skills (Perfis A1/A2) e scanner cego de segredos e `.env` (`--profile B`) com saída `[REDACTED]`.

## Requisitos e instalação

- **Agente:** funciona em qualquer ambiente compatível com o padrão **Agent Skills** e em repositórios de software comuns.
- **Validação local e CI:** exige Python 3 para rodar `scripts/validate_skill_repo.py` localmente e GitHub Actions com `gh` CLI (já disponível no runner padrão) para gerar Releases com `.zip`.

Baixe `preparar-pushing-github.zip` na aba **Releases** e importe pela interface de skills, ou copie a pasta `preparar-pushing-github/` para o diretório de skills do seu agente.

- **Chats e apps com suporte a Agent Skills (upload do `.zip`):** Claude (Claude.ai), Gemini (web e Chrome), ChatGPT (planos com Skills) e Grok Build
- **Claude Code:** `~/.claude/skills/preparar-pushing-github` ou `.claude/skills/preparar-pushing-github`
- **Google Antigravity, Codex, Grok Build, OpenCode, Roo Code e padrão aberto:** `.agents/skills/preparar-pushing-github`
- **Cursor:** `.cursor/skills/preparar-pushing-github`
- **GitHub Copilot e VS Code:** `.github/skills/preparar-pushing-github`
- **Gemini CLI:** `~/.gemini/skills/preparar-pushing-github` ou `.gemini/skills/preparar-pushing-github`

## Licença

Distribuído sob a licença MIT. Veja o texto integral em [LICENSE](LICENSE).
