# Eksport moich wpisów z LinkedIn

Narzędzie zbiera Twoje wpisy z LinkedIn i zapisuje je jako pliki Markdown
w tym samym kształcie co wpisy bloga (`NN.RRRRMMDD.md`, pierwsza linia to tytuł).
Ten folder nie trafia na stronę: `site/prepare_content.py` czyta tylko pliki
z głównego folderu repozytorium, a wyniki (`out/`) są w `.gitignore`.

## Dlaczego dwie drogi, a nie „logowanie do API”

LinkedIn nie ma publicznego API, które pozwalałoby zwykłemu użytkownikowi
odczytać własne wpisy (API dla postów jest tylko dla zatwierdzonych firm
partnerskich). Automatyczne logowanie skryptem na Twoje konto łamie regulamin
i kończy się zwykle blokadą lub CAPTCHA. Dlatego są tu dwie drogi:

| | A. Oficjalny eksport danych | B. Wtyczka Chrome |
|---|---|---|
| Skąd dane | LinkedIn sam wysyła Ci archiwum .zip | Twoja otwarta karta LinkedIn |
| Kompletność | wszystkie wpisy, pełny tekst, dokładne daty | to, co strona pokaże po przewinięciu |
| Odporność na zmiany | bardzo duża (format CSV) | średnia (LinkedIn zmienia HTML) |
| Ryzyko dla konta | żadne | małe (działa jak Ty: przewija i klika „więcej”) |
| Czas | czekasz na maila (minuty do doby) | od razu, kilka minut przewijania |

**Polecam zacząć od A**, a B traktować jako uzupełnienie albo drogę „na już”.
Skrypt potrafi połączyć oba źródła i usunąć powtórzenia.

## A. Oficjalny eksport (Shares.csv)

1. LinkedIn → **Ja** → **Ustawienia i prywatność** → **Prywatność danych** →
   **Pobierz kopię swoich danych**.
2. Zaznacz **Posty** (Shares) albo całe archiwum i kliknij **Poproś o archiwum**.
3. Gdy przyjdzie mail, pobierz `.zip` (np. do `Pobrane`).
4. W Git Bash, w folderze repozytorium:

   ```bash
   python linkedin-export/linkedin_posts.py ~/Downloads/Basic_LinkedInDataExport_*.zip
   ```

## B. Wtyczka Chrome

1. Chrome → `chrome://extensions` → włącz **Tryb dewelopera** (prawy górny róg).
2. **Załaduj rozpakowane** → wskaż folder `linkedin-export\chrome-extension`.
3. Zaloguj się na LinkedIn, kliknij ikonę wtyczki → **Moje wpisy na LinkedIn**.
   Jeśli adres nie zadziała: profil → **Aktywność** → **Pokaż wszystkie** →
   zakładka **Posty** (ta zakładka pomija komentarze i polubienia).
4. Kliknij ikonę wtyczki jeszcze raz → **Zbierz wszystkie wpisy**.
   W rogu strony zobaczysz licznik. Wtyczka celowo działa powoli, jak czytający
   człowiek: przewija o jeden ekran, czeka 3–7 s, rozwija „…więcej” po kolei,
   a co 12–20 ekranów robi przerwę na 15–40 s. Kilkaset wpisów to 10–30 minut.
   Kończy, gdy na dole strony przez kilka rund nie pojawi się nic nowego.
   Możesz przerwać przyciskiem **Zatrzymaj i zapisz** i zachować to, co zebrała.
   Tempo zmienisz w obiekcie `PACE` w `chrome-extension/extractor.js`.
   Zapisuje tylko Twoje własne wpisy, od najstarszego. Pomija zwykłe reposty,
   reposty z Twoim komentarzem, komentarze i polubienia. Reposty z komentarzem
   włączysz, ustawiając `keepQuotes: true` w `PACE`.
5. Przeglądarka pobierze `linkedin-posts.json` (dla skryptu) i
   `linkedin-posts.md` (wszystko w jednym pliku, do szybkiego przejrzenia).
6. Zamień JSON na pliki wpisów:

   ```bash
   python linkedin-export/linkedin_posts.py ~/Downloads/linkedin-posts.json
   ```

Wtyczka nic nigdzie nie wysyła. Ma uprawnienia tylko do linkedin.com i działa
tylko po kliknięciu.

## Co dostajesz w `linkedin-export/out/`

- `001.20240315.md`, `002...`: jeden plik na wpis, od najstarszego.
- `report.md`: tabela wpisów z kolumną **Na blogu**. Skrypt porównuje początek
  każdego wpisu z plikami bloga, więc od razu widać, czego jeszcze nie
  przeniosłeś.
- `posts.json`: wszystko razem, z datami i linkami, do własnych skryptów.

Przydatne opcje:

```bash
# oba źródła naraz, powtórzenia usunięte
python linkedin-export/linkedin_posts.py export.zip linkedin-posts.json

# numeracja od 33, żeby pliki pasowały do bloga (ostatni wpis ma numer 32)
python linkedin-export/linkedin_posts.py export.zip --start-number 33

# na końcu każdego pliku link do wpisu na LinkedIn; także same udostępnienia
python linkedin-export/linkedin_posts.py export.zip --link --include-reposts
```

Uwaga: plik z `out/` skopiowany do głównego folderu **od razu trafi na bloga**
po pushu do `main`. Numer w nazwie jest adresem strony (`/blog/33/`), więc
nie kopiuj plików z numerami, które już istnieją.

## Jak to działa (dla ciekawych)

- **Daty z identyfikatora.** Id wpisu (`urn:li:activity:7319359487372754945`)
  to liczba, której górne 41 bitów to milisekundy od 1970 roku
  (`id >> 22`). Dzięki temu znamy dokładną datę, choć strona pokazuje tylko „3 mies.”.
- **Hashtagi.** Eksport zapisuje je jako `{hashtag|\#|AI}`, a tekst skopiowany
  ze strony jako `hasztag#AI` (ukryte słowo dla czytników ekranu). Skrypt
  zamienia oba na `#AI`.
- **Powtórzenia.** Ten sam wpis z dwóch źródeł ma różne linki, więc skrypt
  porównuje pierwsze słowa (bez polskich znaków i hashtagów) i zostawia dłuższą wersję.
- **Jak wtyczka rozpoznaje Twoje wpisy.** Od 2025 roku LinkedIn ma na stronie
  aktywności losowe nazwy klas i nie oznacza wpisów atrybutem `data-urn`.
  Każdy wpis, którego jesteś autorem, ma jednak link „Wyświetl statystyki”
  z identyfikatorem w adresie (`/analytics/post-summary/urn:li:activity:…/`).
  Cudze wpisy i zwykłe reposty go nie mają, więc ten link jest jednocześnie
  wyszukiwarką i filtrem „tylko moje”. Kartą wpisu jest największy element,
  który zawiera dokładnie jeden taki link. Starszy układ strony (z `data-urn`)
  też jest obsługiwany.
- **Gdy wtyczka zwróci 0 wpisów**, zapisze dodatkowo `linkedin-debug.json`:
  same liczniki elementów strony, bez treści wpisów. Na jego podstawie łatwo
  poprawić selektory w obiekcie `SEL` na górze `chrome-extension/extractor.js`.

## Testy

```bash
python -m unittest discover linkedin-export/tests
```

Testy używają przykładowych danych z `tests/fixtures/` (wymyślone wpisy, poza
jednym fragmentem wpisu 32 do sprawdzenia porównania z blogiem).
`tests/fixtures/activity.html` i `activity-new.html` to uproszczone kopie
strony aktywności (stary i nowy układ), na których można sprawdzić wtyczkę.
