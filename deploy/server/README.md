# Konfiguracja serwera olchawa.net (jednorazowo)

Wszystko poniżej robi się **raz**. Potem publikacja = `git push` do `main`.

Zmiany konfiguracji serwera (nginx, statystyki) po instalacji wdraża sam serwer:
zobacz [sync/README.md](sync/README.md).

## 1. Podejrzyj serwer (nic nie zmienia)
```bash
scp -r deploy/server ubuntu@memoritta.com:olchawa-setup
ssh ubuntu@memoritta.com 'sudo bash olchawa-setup/inspect.sh'
```
Sprawdź: działa nginx? olchawa.net nie jest już skonfigurowane w innym pliku?
DNS olchawa.net i www.olchawa.net wskazuje na ten serwer?

## 2. Klucz do wdrożeń (na swoim komputerze, NIE na serwerze)
```bash
ssh-keygen -t ed25519 -N "" -C github-deploy-olchawa -f ~/.ssh/olchawa_deploy
```
`olchawa_deploy.pub` (publiczny) idzie na serwer, `olchawa_deploy` (prywatny) tylko do GitHub Secrets.

## 3. Konfiguracja serwera
```bash
ssh -t ubuntu@memoritta.com "sudo bash olchawa-setup/setup.sh '$(cat ~/.ssh/olchawa_deploy.pub)' twoj@email"
```
Zapyta o hasło do statystyk (użytkownik `stats`).

## 4. GitHub (z komputera z `gh`)
```bash
R=TOlchawa/ai_and_philosophy
gh api -X PUT repos/$R/environments/production \
  -F 'deployment_branch_policy[protected_branches]=false' \
  -F 'deployment_branch_policy[custom_branch_policies]=true'
gh api -X POST repos/$R/environments/production/deployment-branch-policies -f name=main -f type=branch
gh secret set DEPLOY_SSH_KEY     --repo $R --env production < ~/.ssh/olchawa_deploy
ssh-keyscan -t ed25519 olchawa.net | gh secret set DEPLOY_KNOWN_HOSTS --repo $R --env production
gh variable set DEPLOY_TARGET  --repo $R --body deploy@olchawa.net
gh variable set DEPLOY_ENABLED --repo $R --body true
gh workflow run site --repo $R --ref main
```
Po tym kroku możesz usunąć prywatny klucz z komputera — jest już tylko w GitHubie.

## 5. Sprawdź
- https://olchawa.net/, https://olchawa.net/blog/
- `curl -sI https://olchawa.net | grep -i -E 'strict|content-security'`
- https://olchawa.net/stats/ (raport odświeża się co godzinę)
- memoritta.com działa jak wcześniej

## Ustawienia repo (klik w GitHubie)
- Konto: 2FA włączone.
- Settings → Rules → Rulesets: `main` — blokuj force push i usuwanie.
- Settings → Actions → General → „Require approval for all external contributors”.

## Licznik wejść (statystyki z logów)
Liczone wyłącznie z logów nginx na serwerze, na stronie bloga nie ma żadnego skryptu.
Raz, w Git Bash (pyta o hasło `sudo`, potem o nowe hasło do statystyk):
```bash
tar -C deploy/server -cf - . | ssh -i ~/.ssh/memoritta_key ubuntu@memoritta.com 'mkdir -p olchawa-setup && tar -C olchawa-setup -xf -'
ssh -t -i ~/.ssh/memoritta_key ubuntu@memoritta.com 'sudo bash olchawa-setup/stats-setup.sh'
```
Potem (login `stats`):
- https://olchawa.net/stats/posts.html: tabela wejść na każdy wpis (wszystkie języki razem)
- https://olchawa.net/stats/: pełny raport GoAccess (kraje, przeglądarki, skąd przychodzą)

Odświeża się co godzinę. Zmiana hasła: `sudo htpasswd /etc/nginx/olchawa-stats.htpasswd stats`.
