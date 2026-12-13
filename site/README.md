# Strona olchawa.net

Strona jest budowana z wpisów w głównym katalogu repo przez [Hugo](https://gohugo.io).

| Adres | Skąd |
|---|---|
| `olchawa.net/` | strona o mnie: tekst w `site/data/about/<język>.yaml`, wygląd w `site/layouts/partials/home-<wariant>.html` + `site/static/home-<wariant>.css` |
| `olchawa.net/blog/` | wpisy `N.RRRRMMDD.md` |
| `olchawa.net/pl/blog/` | wpisy `N.RRRRMMDD.pl.md` |
| `olchawa.net/fr/blog/` | wpisy `N.RRRRMMDD.fr.md` |
| `olchawa.net/de/blog/` | wpisy `N.RRRRMMDD.de.md` |

## Nowy wpis
Dodaj `33.RRRRMMDD.md` i/lub tłumaczenia `33.RRRRMMDD.pl.md`, `.fr.md`, `.de.md`, push do `main`. Gotowe.
Brakujące tłumaczenie nie psuje strony: wpis po prostu nie pojawi się w tym języku.
Tytuł to pierwsza linijka (np. `**Tytuł**`). Żeby go nadpisać, zacznij plik od:

```
---
title: "Mój tytuł"
---
```

Data, numer i powiązanie z tłumaczeniem dalej biorą się z nazwy pliku.
Jeśli w treści jest linijka z tym samym tytułem, zostanie pominięta (żeby tytuł nie był dwa razy).
`draft: true` w tym samym bloku ukrywa wpis na stronie.

## Nowy język
Blok `[languages.xx]` w `site/hugo.toml` + kod `xx` w `LANGS` i w wyrażeniach w `site/prepare_content.py`.

## Strona startowa (o mnie)
Treść zmieniasz w `site/data/about/en.yaml`, `pl.yaml`, `fr.yaml`, `de.yaml` (te same klucze w każdym).
Akapity to Markdown, więc link wstawiasz w zdaniu: `[na blogu](/pl/blog/)`. `{posts}` zamienia się w liczbę wpisów.
Wygląd wybiera `homeVariant` w `site/hugo.toml`: `a` (Esej), `b` (Bento), `c` (Scena), `d` (Specjalista: problemy, technologie, nacisk na AI; treść w bloku `pro` w `data/about/*.yaml`).
Podgląd innego wariantu bez zmiany pliku: `HUGO_PARAMS_HOMEVARIANT=b hugo server`.

## Podgląd lokalnie
```
python3 site/prepare_content.py
cd site && hugo server
```
