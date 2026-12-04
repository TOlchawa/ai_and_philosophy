# Strona olchawa.net

Strona jest budowana z wpisów w głównym katalogu repo przez [Hugo](https://gohugo.io).

| Adres | Skąd |
|---|---|
| `olchawa.net/` | `site/layouts/index.html` + linki z `site/data/links.yaml` |
| `olchawa.net/blog/` | wpisy `N.RRRRMMDD.md` |
| `olchawa.net/pl/blog/` | wpisy `N.RRRRMMDD.pl.md` |

## Nowy wpis
Dodaj `33.RRRRMMDD.md` i/lub `33.RRRRMMDD.pl.md`, push do `main`. Gotowe.
Tytuł to pierwsza linijka (np. `**Tytuł**`). Żeby go nadpisać, zacznij plik od:

```
---
title: "Mój tytuł"
---
```

Data, numer i powiązanie z tłumaczeniem dalej biorą się z nazwy pliku.
Jeśli w treści jest linijka z tym samym tytułem, zostanie pominięta (żeby tytuł nie był dwa razy).
`draft: true` w tym samym bloku ukrywa wpis na stronie.

## Nowy link na stronie startowej
Dopisz dwie linijki w `site/data/links.yaml`.

## Podgląd lokalnie
```
python3 site/prepare_content.py
cd site && hugo server
```
