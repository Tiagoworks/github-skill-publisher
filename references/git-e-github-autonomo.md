# Git, GitHub CLI (`gh`) e GitHub MCP para Pushing Autônomo

**Quando usar:** ao executar, automatizar ou diagnosticar pushing via `git`, `gh` CLI ou GitHub MCP (criação de repo, branch/PR, Release ou erros como `non-fast-forward`).

Referência técnica direta para agentes com acesso a terminal/PC, conta autenticada (`gh` / SSH / PAT) ou **GitHub MCP** executarem qualquer tipo de pushing no GitHub sem ruído.

## 1. Regra de Autonomia e Segurança Antes de Subir

- **Autorização explícita para escrita remota:** só execute `git push`, `gh repo create`, `gh pr merge`, `gh release create` ou `push_files` no MCP quando o usuário pedir/autorizar publicar ou enviar ao GitHub; se não autorizou ainda, prepare `git init`/`add`/`commit` localmente e peça confirmação em 1 linha.
- **Pré-checagem obrigatória de conta e e-mail:** rode `gh auth status` para confirmar a conta ou organização ativa antes de criar ou enviar qualquer repositório, e verifique `git config user.email` (em repositório público, use `<ID>+<usuario>@users.noreply.github.com` para proteger o e-mail pessoal e evitar bloqueio `GH007`).
- **Varredura cega (nunca vaze nem leia segredos):** antes de `git add`, rode `python3 scripts/validate_skill_repo.py --profile B .` (ou `gitleaks detect --redact`). Nunca abra `.env*` (exceto `.env.example`) ou chaves com `cat`, nunca embuta token na URL remota (`https://TOKEN@github.com`) e bloqueie o push até sanear e revogar qualquer chave já commitada.
- **Nunca use `--force` cego em `main`/`master`:** quando precisar reenviar branch reescrita localmente, use `git push --force-with-lease` apenas em branch própria com ciência do usuário.

## 2. Escolha do Canal (Terminal Git/gh vs. GitHub MCP)

| Ambiente disponível | Canal ideal | Quando usar |
|---|---|---|
| PC/terminal com `git` + `gh` autenticado | `git` + `gh` CLI | Melhor opção para qualquer repo, preservando histórico, tags, `.gitignore`, arquivos binários/`.zip` grandes e proteção via `gh api` |
| PC/terminal só com `git` (SSH ou credential helper) | `git` local + checklist web | Primeiro push, branches, PRs via URL de retorno, tags e correção de histórico |
| Agente sem terminal ou operando direto via MCP | **GitHub MCP** | Criar repo remoto, criar branch, enviar lotes pequenos de arquivos (`push_files`), abrir/revisar PR e ler árvore remota |
| Híbrido (PC + GitHub MCP) | `git` local para código + MCP para gestão | Sobe commits/tags via `git` e abre PR, issue ou lê checks via MCP |

## 3. Git Completo (Comandos, Flags e Atalhos Essenciais)

### Inicialização, Configuração e Remotes
- **`git init -b main`:** inicia repositório novo já na branch `main`. Em repositório existente ou fork, respeite o `defaultBranchRef` remoto (`gh repo view --json defaultBranchRef`) e não force `git branch -M main` sobre uma branch `master` já existente.
- **`git config --local user.name "Nome"` / `user.email "<ID>+<usuario>@users.noreply.github.com"`:** define autoria local sem alterar o global (em repo público, prefira o e-mail noreply do GitHub).
- **`git config --global push.autoSetupRemote true`:** evita erro de upstream ao dar `git push` em branch nova.
- **`git config --global pull.rebase true`:** evita commits de merge automáticos em `git pull`.
- **`git remote -v`:** lista URLs configuradas (`origin`, `upstream`).
- **`git remote add origin <url>` / `git remote set-url origin <url>`:** adiciona ou troca entre HTTPS (`https://github.com/user/repo.git`) e SSH (`git@github.com:user/repo.git`).
- **Forks e `upstream`:** adicione o repositório original com `git remote add upstream <url-original>` e sincronize com `git fetch upstream` seguido de `git rebase upstream/<branch-padrao>` (ou `gh repo sync`).
- **`gh auth setup-git` / `git config --global credential.helper <helper>`:** configura o credential helper HTTPS (como `manager`, `osxkeychain` ou `libsecret`) para autenticar sem pedir senha.

### Inspeção, Staging e Commits
- **`git status -sb`:** estado resumido com branch e upstream.
- **`git diff` (não staged) | `git diff --staged` (staged) | `git diff main..HEAD`:** compara mudanças reais antes de commitar.
- **`git log --oneline --graph --decorate -n 20`:** histórico limpo de commits e branches.
- **`git add -A` (tudo respeitando `.gitignore`) | `git add -p` (seleciona trechos interativamente) | `git add <arquivo>`**
- **`git restore --staged <arquivo>`:** tira do stage sem perder edição. **`git restore <arquivo>`:** descarta edição local no working tree.
- **`git commit -m "tipo: resumo"`:** cria commit (`feat:`, `fix:`, `docs:`, `chore:`, `refactor:`).
- **`git commit --amend --no-edit` (ou `-m "nova msg"`):** corrige último commit **apenas se ainda não foi enviado ao remoto**.

### Branches, Merge, Rebase, Stash e Cherry-Pick
- **`git switch -c <branch>` / `git switch <branch>`:** cria/troca de branch (mais seguro que `checkout`). Em estado `detached HEAD`, rode `git switch -c <branch>` para salvar os commits antes do push.
- **`git merge --no-ff <branch>`:** une mantendo commit de merge. **`git merge --abort`:** cancela merge em conflito.
- **`git rebase main`:** reaplica commits da branch atual sobre `main` atualizada (`git rebase --continue` / `--abort`). **Nunca faça rebase de commits já públicos em branch compartilhada.**
- **`git stash push -u -m "wip"` | `git stash list` | `git stash pop`:** guarda mudanças locais (inclusive untracked com `-u`) e restaura depois.
- **`git cherry-pick <hash>`:** traz 1 commit específico para a branch atual.
- **`git revert <hash>`:** cria novo commit desfazendo um commit já publicado (seguro para `main`).

### Sync, Push, Tags e Limpeza de Rastros
- **`git fetch --all --prune`:** baixa referências remotas e limpa branches removidas no GitHub.
- **`git pull --rebase origin <branch-padrao>`:** atualiza a branch padrão local antes de subir.
- **`git push --dry-run origin <branch>`:** pré-valida refs e hooks locais ou remotos antes de enviar commits ao remoto.
- **`git push -u origin <branch-padrao>`:** primeiro push travando upstream (`-u`).
- **`git push origin <branch>` | `git push --force-with-lease origin <branch>` | `git push origin --delete <branch>`**
- **`git tag -a v1.0.0 -m "Release v1.0.0"` | `git push origin v1.0.0` | `git push origin --tags` | `git tag -d v1.0.0` + `git push origin :refs/tags/v1.0.0`**
- **`git rm --cached <arquivo>` (ou `-r --cached <pasta>`):** remove do rastreamento do Git sem apagar do disco (útil após adicionar arquivo ao `.gitignore`).
- **Limites de tamanho do GitHub:** aviso em arquivos `> 50 MB`, bloqueio duro em arquivos `> 100 MB` (use Git LFS) e limite de `2 GB` por pack de push.

### Compatibilidade Windows vs. Linux/Mac
- **Quebras de linha:** inclua `.gitattributes` na raiz com `* text=auto eol=lf` para padronizar LF e evitar diffs falsos entre sistemas.
- **Permissão executável em scripts:** no Windows, registre o bit `+x` no índice com `git update-index --chmod=+x <script.sh>` antes de commitar.
- **Troca de maiúsculas/minúsculas:** em sistemas case-insensitive (Windows/macOS), renomeie em 2 passos (`git mv Arquivo.md arquivo.tmp && git mv arquivo.tmp arquivo.md`).

## 4. GitHub CLI (`gh`) Completo

- **Autenticação:** `gh auth status` (pré-checagem obrigatória da conta/org ativa, escopos e protocolo SSH/HTTPS); `gh auth login -p https -w` (login via navegador).
- **Criar e subir repo do zero em 1 comando:** garanta ao menos um commit inicial (`git add -A && git commit -m "chore: initial commit"`) antes de executar `gh repo create <usuario-ou-org>/<repo> --private --source=. --remote=origin --push`. O padrão é sempre `--private`; só use `--public` com confirmação explícita do usuário (omita `<usuario>/` para criar na conta logada).
- **Editar metadados (About e tópicos):** `gh repo edit --description "..." --add-topic "tag1,tag2" --homepage "https://..."`.
- **Pull Requests:**
  - `gh pr create --base <branch-padrao> --head <branch> --title "..." --body "..."` (ou `--fill` usando commits).
  - `gh pr list` | `gh pr checks --watch` | `gh pr merge --squash --delete-branch` (ou `--merge` / `--rebase`).
- **Workflows e Secrets:**
  - `gh workflow list` | `gh workflow run <arquivo.yml>` | `gh run list --limit 5` | `gh run watch`.
  - `gh secret set NOME_DO_SECRET --body "$VALOR"` ou `gh secret set -f .env` (evita quebra de linha `\n` no segredo).
- **Releases e `.zip`:**
  - `gh release create v1.0.0 ./pacote.zip --title "v1.0.0" --notes "Resumo objetivo"` (adicione `--prerelease` para `-alpha`/`-rc`).
  - `gh release upload v1.0.0 ./outro.zip --clobber` (atualiza asset sem recriar release).
- **Hardening via `gh api`:**
  - Ative branch protection básica na branch padrão e Secret Scanning / Push Protection quando suportado pelo plano enviando payload JSON via `--input protection.json` ou campos `-f`/`-F` para evitar erro HTTP 422, com `gh api -X PUT repos/{owner}/{repo}/branches/main/protection --input protection.json` e `gh api -X PATCH repos/{owner}/{repo} -f security_and_analysis[secret_scanning][status]=enabled`.

## 5. GitHub MCP (`github-mcp-server`)

Quando estiver operando via ferramentas MCP do GitHub (sem shell local ou complementando o shell).

- **Criar repositório e subir arquivos:** `create_repository` (`name`, `description`, `private: true` por padrão e **`autoInit: true`** obrigatório) -> `push_files` (`owner`, `repo`, `branch`, `files[]`, `message`) ou `create_or_update_file` para ajustes pontuais. **`push_files` falha em repositório 100% vazio** sem ref/commit inicial, por isso crie com `autoInit: true` ao usar MCP.
- **Fluxo de feature e revisão:** `create_branch` -> `push_files` -> `create_pull_request` -> `list_commits` / `pull_request_read` (`method: "get_status"` ou `"get_diff"`) -> `merge_pull_request` (`merge_method: "squash" | "merge" | "rebase"`).
- **Leitura e auditoria remota:** `get_file_contents` (inspecionar `README.md`, workflows ou `.gitignore` antes de editar), `search_code` e `list_issues` / `create_issue`.
- **Limites práticos do MCP:** `push_files` perde permissão executável (`+x`) em scripts e tem limite prático de payload para muitos arquivos ou binários. Para subir apps inteiros, centenas de arquivos, binários grandes, `.zip` de Release ou tags SemVer sincronizadas, use `git` + `gh` local; reserve o MCP para arquivos pontuais, gestão remota e automações sem terminal.

## 6. Diagnóstico Rápido de Erros Comuns no Pushing

| Erro / Bloqueio | Causa real | Correção direta |
|---|---|---|
| `rejected ... non-fast-forward` ou `fetch first` | Repo no GitHub foi criado com `README`/`LICENSE` ou outro commit na frente | Se for repo recém-criado sem histórico útil remoto e usuário aprovar, rode `git pull --rebase origin <branch-padrao>` (resolva conflitos se houver) e `git push -u origin <branch-padrao>` |
| `GH006: Protected branch update failed` | Tentativa de push direto em branch protegida (`main`/`master`) | Crie uma branch nova com `git switch -c fix/...` e abra PR com `gh pr create` |
| `GH007: Your push would publish a private email address` | Privacidade de e-mail ativa no GitHub e commit assinado com e-mail real | Configure `git config --local user.email "<ID>+<usuario>@users.noreply.github.com"`, rode `git commit --amend --reset-author --no-edit` no último commit (ou reescreva commits locais) e reenvie |
| `GH001: Large files detected` / arquivo `> 100 MB` | Arquivo acima do limite de `100 MB` (aviso `> 50 MB`, pack `2 GB`) no commit ou histórico | Rastreie com `git lfs track "<extensao>"` ou reescreva o histórico com `git lfs migrate import --include="<arquivo>"` |
| `GH013: Repository rule violations` / Push Protection | Secret/token detectado no commit ou histórico | Remova o segredo do arquivo, mova para `.gitignore`/`.env`, reescreva o commit local (`git commit --amend` ou `git filter-repo` se em commits antigos) e tente novamente; **nunca** clique em bypass sem revisar |
| Submodule ausente ou não enviado no remoto | Submodule aponta para commit local ainda não publicado | Valide antes com `git push --recurse-submodules=check` ou envie junto com `git push --recurse-submodules=on-demand` |
| `Permission denied (publickey)` | Chave SSH ausente ou não carregada no `ssh-agent` | Teste `ssh -T git@github.com`, adicione a chave (`ssh-add ~/.ssh/id_ed25519`) ou troque remote para HTTPS com `gh auth setup-git` |
| `src refspec main does not match any` | Push antes de existir commit inicial ou branch local difere do `defaultBranchRef` remoto (`master`) | Garanta o primeiro `git commit` e respeite o `defaultBranchRef` remoto; só use `git branch -M main` em repo novo sem remoto |
| Arquivo ignorado continua no GitHub | Foi adicionado ao `.gitignore` depois de já ter sido commitado | Rode `git rm --cached <arquivo>` (ou `-r --cached <pasta>`), commite e dê `git push` |
