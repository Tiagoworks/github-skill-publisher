---
name: preparar-pushing-github
description: "Skill Agent Preparar Pushing GitHub: prepara, audita com varredura cega anti-vazamento e executa ou orienta qualquer pushing no GitHub (skills ou apps/sites), via git, gh CLI ou GitHub MCP (README, LICENSE, .gitignore, PR, CI e Release .zip). Otimizada para economia de janela de contexto (carregamento progressivo). Não use para lógica interna, copy ou revisão editorial PT-BR avulsa."
license: MIT
---

# Preparar Pushing GitHub

Prepare, audite e publique qualquer repositório (Agent Skill ou projeto comum de software) no GitHub, cobrindo estrutura, documentação limpa, `.gitignore`, segurança pré-push, CI/Releases e **pushing autônomo** via terminal (`git` + `gh`) ou **GitHub MCP**.

## Limites de escopo e autonomia

- **Freio de escopo:** não altere a lógica de negócio nem scripts internos do projeto durante a preparação de repositório; limite as edições a estrutura, documentação, `.gitignore`, workflows, empacotamento e comandos Git/GitHub.
- **Autonomia para pushing (PC, conta ou MCP):** quando o ambiente tiver terminal (`git`/`gh` autenticado) ou **GitHub MCP**, execute criação de repo, `commit`, `push`, branch/PR e Release **se o usuário já autorizou publicar/subir**. Se ainda não autorizou escrita remota, prepare tudo localmente e peça confirmação antes de `git push`, `gh repo create` ou `gh release create`.
- **Varredura cega (nunca leia segredos no chat):** nunca abra `.env`, `.env.*` (exceto `.env.example`), `*.pem`, `*.key`, `id_rsa*`, `*service-account*.json`, `.npmrc` ou `.pypirc` com leitura de texto (`cat`/`view_file`). Use `scripts/validate_skill_repo.py --profile B` (ou `gitleaks detect --redact`), que devolve apenas `arquivo:linha`, tipo do achado e `[REDACTED]`.
- **Bloqueio absoluto ao achar vazamento ou chave:** nunca faça `commit`, `push`, `gh repo create` nem envie via MCP com chaves ou `.env` expostos (e nunca use bypass de Push Protection). Interrompa o envio, informe apenas `arquivo:linha` (ou commit) e o tipo (`[REDACTED]`), e conduza o saneamento seguro (`.gitignore` para arquivo local não rastreado, `git rm --cached <arquivo>` para arquivo rastreado, variável de ambiente no lugar de chave hardcoded, ou `git commit --amend`/`git filter-repo` + alerta de **revogação/rotação imediata da chave** se já tiver ido para commit remoto). Só libere o push após revalidar com `0` erros.

## Execução em etapas obrigatórias

Execute toda tarefa em etapas dinâmicas e enxutas compatíveis com o escopo (classificação de perfil -> auditoria/varredura cega -> arquivos e workflows aplicáveis -> validação determinística -> pré-checagem e pushing). Cada etapa fecha com gate binário (`PASS`/`CORRIGIR`) para segurança/segredos, validação (`validate_skill_repo.py`), documentação e identidade/branch; se qualquer gate reprovar (ex.: vazamento `[REDACTED]`, link quebrado ou erro de push), rode loop cirúrgico apenas na etapa em `CORRIGIR` e revalide antes de avançar ou liberar o envio.

## Passo 1. Identificar Perfil, Layout e Dados do Repositório

Classifique o alvo antes de gerar arquivos ou rodar comandos.

- **Perfil A1 (Agent Skill única):** `SKILL.md`, `references/`, `scripts/`, `assets/` na raiz, acompanhados de `README.md`, `LICENSE`, `.gitignore` e `.github/`.
- **Perfil A2 (Repositório multi-skill):** 2 ou mais skills sob `skills/<nome-kebab-case>/SKILL.md` (ou `skills/<categoria>/<nome-kebab-case>/SKILL.md`), com `README.md`, `LICENSE`, `.gitignore` e `.github/` na raiz.
- **Perfil B (Projeto comum de software, app, plugin, CLI ou docs):** repositório sem `SKILL.md`; preserve a estrutura do código-fonte e foque em `.gitignore`, detecção de segredos, `README.md`, `LICENSE`, workflows de CI/Release se pedidos e fluxo exato de push (`git`, `gh` ou MCP).
- **Triagem de `.zip`:** ao receber projeto compactado, achate pasta duplicada (`app/app/`), limpe `__MACOSX/`, `.DS_Store`, `node_modules/` e caches de build, e verifique se existe `.git/` embutido antes de iniciar.
- **Sugestão opcional de nome claro:** se o `name` atual estiver vago ou redundante (como incluir `skill` no título), sugira 2 a 3 opções autoexplicativas em `kebab-case` (focadas na essência do que resolve ou produz) e só renomeie `name`, pasta e referências se o usuário aprovar.

**Protocolo de Dados do Autor (política para dados ausentes):**

- Antes de gerar `README.md`, `LICENSE`, `SECURITY.md`, `CODE_OF_CONDUCT.md` e `.github/ISSUE_TEMPLATE/config.yml`, se o usuário ainda não informou seus dados na conversa (e não houver conta `gh`/git já identificada para confirmar), apresente em 1 única mensagem um bloco curto perguntando o que ele quiser preencher.
  1. **Usuário/organização do GitHub e nome do repositório:** para links de clone, aba Releases e advisories (`<SEU-USUARIO>` e `<REPO>`).
  2. **Titular do copyright (`LICENSE`):** nome pessoal ou marca (ano padrão = ano atual).
  3. **E-mail de segurança (`SECURITY.md` e `CODE_OF_CONDUCT.md`):** para reporte privado de vulnerabilidades.
  4. **Visibilidade e licença:** padrão seguro de visibilidade é **`privado`**; exija confirmação explícita antes de usar `--public`. Pergunte qual licença adotar (`MIT`, `Apache-2.0`, `GPL-3.0`, proprietária/todos os direitos reservados ou sem `LICENSE`), sem nunca presumir `MIT` nem criar `LICENSE` sem aprovação.
- **Governança mínima em repo privado:** omita `CODE_OF_CONDUCT.md`, `SECURITY.md` público, `CONTRIBUTING.md` de fork e templates de issue por padrão, mantendo apenas `README.md` enxuto e `.gitignore`.
- **Checagem legal e de ambiente pré-público:** antes de abrir repo público ou escolher licença, verifique dependências copyleft (`GPL`/`AGPL`), necessidade de `THIRD_PARTY_NOTICES`/`NOTICE`, assets pagos e URLs `localhost` ou staging.
- **Proteção de arquivos existentes:** nunca sobrescreva `README.md`, `LICENSE` ou `.gitignore` já existentes sem mostrar diff e obter aprovação.
- **Campos opcionais:** preencha o que foi informado, use placeholders explícitos (`<SEU-USUARIO>`, `<REPO>`, `[TITULAR]`, `[ANO]`, `[EMAIL-DE-SEGURANCA]`) apenas nos campos omitidos e liste no final onde substituir antes do `git push`. Se o usuário já passou os dados ou pediu direto com placeholders, execute imediatamente.

## Passo 2. Auditoria Pré-Push (Skill ou Projeto Comum)

- **Para Perfis A1/A2 (Agent Skills):** rode `scripts/validate_skill_repo.py` apontando para `<caminho-do-repo>` e confirme YAML válido (`name` idêntico à pasta, `len(description) <= 1024`), corpo `<= 500` linhas, zero links quebrados, zero caminhos absolutos locais e zero segredos hardcoded (divergência entre `name` e pasta gera `ERROR` no Perfil A2 e `WARN` no Perfil A1; corpo `> 500` linhas ou ausência de `README.md`/`LICENSE` gera `WARN`).
- **Para Perfil B (qualquer projeto de software):** rode a varredura cega `python3 scripts/validate_skill_repo.py --profile B <caminho-do-repo>` (e `gitleaks detect --redact` se instalado no ambiente).
  - O script checa `.gitignore` (`.env*`, `*.pem`, `*.key`), arquivos sensíveis sem ler conteúdo, padrões de chaves/tokens no código com saída `[REDACTED]`, histórico Git (`.env`/chaves já commitados) e caminhos absolutos locais.
  - Se retornar qualquer erro de segredo ou arquivo sensível exposto, aplique o bloqueio absoluto do push e só avance após limpar e revalidar com `0` erros.

## Passo 3. Gerar ou Ajustar Arquivos do Repositório

Leia `references/repo-templates.md` apenas quando precisar criar ou completar arquivos de governança (`README.md`, `LICENSE`, `.gitignore`, `SECURITY.md`, `CONTRIBUTING.md`, `CHANGELOG.md`, templates de issue/PR). Em projetos já prontos que só precisam de push/PR/Release, pule a criação de arquivos extras não pedidos.

**Regras para `README.md` e textos do repositório:**

- **Análise a nuance antes de escrever:** leia os arquivos reais do projeto (`SKILL.md`, código principal, `package.json`/`pyproject.toml`, scripts e estrutura) para entender o foco principal real (sem confundir com recursos secundários), o problema resolvido, a stack, o público-alvo e o contexto. Use `references/repo-templates.md` apenas como esqueleto de referência, nunca como texto genérico colado.
- Explique com precisão o que o projeto/skill faz, requisitos reais, estrutura e instalação/uso adaptados ao projeto.
- Escreva de forma direta e natural. Proibido clichês de IA (`"não é sobre X, é sobre Y"`, `"eleve o nível"`, `"revolucione"`, `"ouro puro"`, `"potencialize"`), travessões ou en-dash.
- **Integração opcional com `escrita-humana-sem-ia-ptbr`:** se estiver instalada no ambiente, passe o `README.md` pela revisão dela; caso contrário, entregue normalmente pelas regras anti-clichê.

## Passo 4. Configurar GitHub Actions (quando aplicável)

Leia `references/github-workflows.md` nesta etapa quando o repositório precisar de CI/Release automatizado.

- **Detecção de stack e lockfile:** identifique gerenciador e lockfile (`npm`/`pnpm`/`yarn`/`bun`), Python, Go, Rust, HTML estático, plugin Obsidian ou extensão Chrome antes de gerar workflows de CI ou Release.
- **Skills (A1/A2):** copie `scripts/validate_skill_repo.py` para `.github/scripts/validate_skill_repo.py` (se ainda não existir) e configure `.github/workflows/validate-skill.yml` + `.github/workflows/release-zip.yml`.
- **Projetos comuns (B):** configure workflow de CI (`test`/`lint`/`build`) ou Release conforme a stack e o lockfile detectados.

## Passo 5. Executar ou Orientar o Pushing (Git, `gh` ou GitHub MCP)

Leia `references/git-e-github-autonomo.md` nesta etapa sempre que for executar, automatizar ou diagnosticar qualquer pushing.

1. **Pré-checagem de identidade e branch:** valide `gh auth status` (conta ou organização correta) e `git config user.email` (sugira `@users.noreply.github.com` em repo público). Respeite o `defaultBranchRef` remoto (`main` ou `master`) e garanta commit inicial antes de `gh repo create --push`.
2. **Com acesso ao PC/conta (`git`/`gh`) ou GitHub MCP:** valide a árvore limpa, crie o repositório remoto (`gh repo create` privado por padrão, ou MCP `create_repository` com `autoInit: false` quando já houver código local), faça o commit, envie a branch principal/PR/tag e acompanhe os checks ou publique a Release com `.zip`.
3. **Sem acesso direto ao ambiente remoto:** entregue a sequência exata de comandos adaptada ao estado real do repo (primeiro push, branch/PR, tag/Release ou correção de erro `non-fast-forward`/Push Protection) mais o checklist curto de configurações manuais no GitHub (About, Secret scanning + Push protection, Private vulnerability reporting e proteção da branch padrão).

## Gotchas

- **Conteúdo do `.zip` em skills:** inclua `<name>/` com `SKILL.md` e recursos da skill, nunca `.git/`, `.github/`, `SECURITY.md`, `CONTRIBUTING.md`, `CHANGELOG.md` ou `CODE_OF_CONDUCT.md`.
- **Repositório criado na web com `README`/`LICENSE`:** gera erro `non-fast-forward` no primeiro push; sempre crie vazio (`autoInit: false`) quando já existir código local.
- **Permissões mínimas em workflows:** sempre declare `permissions:` mínimas e `persist-credentials: false`.
- **Licença nunca presumida:** se não existir `LICENSE` no repositório e o usuário não informou qual licença quer, pergunte antes de gerar o arquivo (não chute `MIT` por padrão).
