# Strona olchawa.net

Strona jest budowana z wpisów w głównym katalogu repo przez [Hugo](https://gohugo.io).

| Adres | Skąd |
|---|---|
| `olchawa.net/` | `site/layouts/index.html` + linki z `site/data/links.yaml` |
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

## Nowy link na stronie startowej
Dopisz dwie linijki w `site/data/links.yaml`.

## Podgląd lokalnie
```
python3 site/prepare_content.py
cd site && hugo server
```
