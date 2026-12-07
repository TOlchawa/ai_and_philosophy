# olchawa-sync: serwer sam wdraża swoją konfigurację

Strona (HTML) wdraża się już sama: `push` do `main` → GitHub Actions → rsync.
Ten folder robi to samo dla **konfiguracji serwera** (nginx, licznik wejść), żeby po
scaleniu PR nie trzeba było logować się na serwer i uruchamiać skryptów z `sudo`.

## Jak to działa
Co 10 minut (cron, root) `olchawa-sync`:
1. pobiera gałąź `main` z publicznego repo (tylko odczyt, bez kluczy),
2. porównuje kilka **z góry ustalonych plików** z tym, co jest na serwerze,
3. jeśli coś się zmieniło, instaluje to bezpiecznie:

| plik w repo | na serwerze | zabezpieczenia |
|---|---|---|
| `deploy/server/nginx-olchawa.net.conf` | `/etc/nginx/sites-available/olchawa.net` | `check-nginx.py`, kopia zapasowa, `nginx -t`, test `https://olchawa.net/`, przy błędzie powrót do kopii |
| `deploy/server/stats/olchawa-stats.cron`, `stats/posts.py` | `/usr/local/lib/olchawa-stats/` | uruchamiane co godzinę jako użytkownik `olchawa-stats`, nie root |

Nic innego. Skrypty `.sh` z repo **nie są** uruchamiane przez roota.
Log (tylko zmiany i błędy): `sudo tail /var/log/olchawa-sync.log`.

## Instalacja (raz)
W Git Bash, z katalogu repo:
```bash
tar -C deploy/server -cf - . | ssh -i ~/.ssh/memoritta_key ubuntu@memoritta.com 'rm -rf olchawa-setup && mkdir olchawa-setup && tar -C olchawa-setup -xf -'
ssh -t -i ~/.ssh/memoritta_key ubuntu@memoritta.com 'sudo bash olchawa-setup/sync/install.sh'
```
Instalator pokaże „próbę na sucho” (co by się zmieniło), potem włączy zadanie co 10 minut.
`--no-cron` = tylko instalacja i próba, bez włączania.

## Na co dzień
- Zmiana nginx albo statystyk: edytujesz plik w repo, PR, scalasz. Najpóźniej po 10 min jest na serwerze.
- Co by się zmieniło teraz: `sudo olchawa-sync --check`
- Wymuś teraz: `sudo olchawa-sync`
- Wyłącz: `sudo rm /etc/cron.d/olchawa-sync`
- Kopie nginx: `/var/lib/olchawa-sync/backups/` (`olchawa.net.before-sync` = stan sprzed instalacji)
- Zmiana samego `olchawa-sync` lub `check-nginx.py`: ponownie `install.sh` (celowo nie aktualizują się same).

## Bezpieczeństwo, w skrócie
Automat, który instaluje rzeczy z repo jako root, oznacza: **kto może pisać do `main`,
ten ma dużo władzy nad serwerem.** Dlatego:
- lista plików jest stała i zapisana w skrypcie na serwerze, nie w repo;
- `check-nginx.py` przepuszcza tylko dyrektywy potrzebne tej stronie, z nazwami i ścieżkami
  `olchawa.net` (np. blokuje `access_log /etc/...`, `proxy_pass`, `server_name memoritta.com`,
  `default_server`), więc z repo nie da się przejąć innych stron ani zapisać plików poza logami;
- statystyki działają na zwykłym użytkowniku (grupa `adm` = może czytać logi);
- zabezpiecz `main`: 2FA na koncie, ruleset bez force push (patrz `../README.md`).
