# Instrukcja: uzupełnianie kategorii o brakujące preparaty (Pharmindex → aplikacja)

Wklej poniższy prompt w nowej sesji, podmieniając `<KATEGORIA>` (np. `Hipotensyjne`, plik `data/leki-hipotensyjne.json`).

---

## Prompt

Zadanie dla kategorii **<KATEGORIA>** (`data/<plik>.json`). Pracuj etapami i po każdym etapie czekaj na moją decyzję tam, gdzie jest to zaznaczone. Podgląd aplikacji: http://127.0.0.1:5500 (Live Server już działa, nie startuj własnego). Zasady z pamięci projektu obowiązują (typografia, format dawek, bez iniekcji, kolejność krajów, wskazania refundacyjne z obwieszczenia MZ).

### Etap 1 – analiza braków
1. Znajdź substancje w kategorii bez żadnych preparatów oraz substancje, którym brakuje preparatów dostępnych na rynku.
2. Z **Pharmindex** (jestem zalogowany w przeglądarce) pobierz WSZYSTKIE preparaty tych substancji (nie tylko refundowane), pomijając te, które już są w aplikacji. Pomiń iniekcje, krople do oczu, metadon i inne postaci, których aplikacja nie obejmuje.
   - Lista: POST `/listalekow` po wcześniejszym `/api/setallfilters` (filtry sesyjne; `advanced_filters_form[reimb]` 1=B, 2=R, 3=30%, 4=50%). Stronicuj przez `start += len(data)` (maks. 50 wierszy na stronę). Nazwy substancji są po angielsku.
   - Szczegóły (zalogowany): `/apil/prices?id=`, `/apil/other?id=` (podmiot odpowiedzialny), `/api/extendedrow`.
3. Przy każdym preparacie podaj: nazwę, moce/postacie/opakowania, oznaczenie refundacji (B/R/30%/50%), **producenta i kraj** z `data/producenci.json`; jeśli producenta nie ma w bazie, podaj tylko jego nazwę, bez szukania kraju.

### Etap 2 – strona wyboru
Wygeneruj samodzielną stronę HTML w `tools/` (wzór: `tools/wybor-przeciwbolowe.html`): podział na grupy leków i substancje, przy każdym preparacie checkbox, przycisk „✎ Uwaga” na własną notatkę, przycisk „Pokaż / skopiuj wybór”, stan w localStorage. **Czekaj, aż wkleję wybór.**

### Etap 3 – propozycja
Na podstawie wyboru przygotuj gotową propozycję zmian (plik JSON w `tools/` + zwięzłe podsumowanie): nowi producenci (id, nazwa, kraj), nowe substancje/grupy/wskazania, preparaty (dawki, refundacje ze wskazaniami wg obwieszczenia MZ, `senior`), usunięcia. Zaznacz wszystko, co niejednoznaczne (np. brak refundacji, dodatkowe opakowania, postacie płynne). **Czekaj na moje potwierdzenie.**

### Etap 4 – dostępność
Sprawdź w Pharmindex dostępność wybranych leków (`/api/extendedrow`, availabilityid 1 = bardzo ograniczona … 5 = dostępny, 100 = brak danych/specjalistyczny) i wypisz te o niskiej dostępności.

### Etap 5 – wpis do aplikacji (po potwierdzeniu)
Najpierw kopia zapasowa plików danych w scratchpadzie. Zapisz zmiany w `data/<plik>.json` i `data/producenci.json`:
- Schemat leku: `{nazwa, producent(id), dawki[], refundacja[{poziom, wskazania[nr]}], senior "auto"|false, cena, chpl}`; leki w substancji sortowane alfabetycznie bez rozróżniania wielkości liter.
- Format dawek: tabl./kaps. bez prefiksu, każda moc osobno; prefiks tylko dla innych postaci (np. `krople 100 mg/ml`, `plaster 35 µg/h`, `sasz. 100 mg`); kombinacje `37,5 + 325 mg`.
- Tagi wskazań tylko z `ustawienia.json`. Nerek i dawkowania nie uzupełniaj, jeśli o to nie poproszę.

### Etap 6 – ChPL
Dla każdego nowego preparatu:
- Wyszukaj w RPL: `https://rejestry.ezdrowie.gov.pl/api/rpl/medicinal-products/search/public?name=<nazwa>&size=40`; ChPL (PDF): `/api/rpl/medicinal-products/{id}/characteristic`.
- Wyciągnij pkt 4.1 „Wskazania do stosowania” (pypdf; uruchamiaj Pythona jako `python3 -I`, biblioteki w scratchpadzie). Oczyść: rozbite słowa („du żym”), numery stron, łamania wierszy; listy jako `- …`.
- Zapisz `chpl: {url, tekst, tytul}` (tytuł = krótki opis wskazań). Preparaty bez wpisu w RPL zostaw bez `chpl` i zgłoś mi.

### Etap 7 – ceny
Cena = cena 100% (bez refundacji) z **doz.pl**, zaokrąglona do pełnych zł.
- Wyszukiwanie: `https://www.doz.pl/szukaj?search=<nazwa>` (curl działa); strona produktu `/p/...`, cena w `<meta property="product:price:amount">`.
- Preparaty przewlekłe doustne: zakres min–max po mocach dla opakowań ~28–30 szt.; płyny: standardowe opakowanie (np. 10 ml); jedna moc = jedna liczba.
- Gdy doz.pl nie ma preparatu, zostaw cenę z Pharmindex (gdziepolek/apteline nie pokazują cen dla leków o niskiej dostępności) i wyraźnie to zgłoś; gdy brak jakiejkolwiek ceny: `null`.

### Etap 8 – weryfikacja i raport
Sprawdź w przeglądarce (http://127.0.0.1:5500/#/k/<kategoria>) brak błędów w konsoli i poprawne wyświetlanie. W raporcie wypisz: co dodano, czego nie udało się znaleźć (ChPL, ceny), niepewne ceny (np. duża rozbieżność doz.pl vs Pharmindex) i co zostało puste (dawkowanie, nerki).

---

## Wskazówki z poprzedniej sesji
- Pharmindex: bez `setallfilters` POST na `/listalekow` zwraca 500; pusty `price` filtruj; klucze producentów dopasowuj po nazwie podmiotu odpowiedzialnego.
- `sed -i` na macOS wymaga innej składni; do edycji JSON używaj Pythona (`json.dump(..., ensure_ascii=False, indent=2)`) – format pliku zostaje zgodny.
- Nazwy takie jak „Oramorph 2 mg/ml” (inna postać, bez refundacji) dodawaj jako osobne preparaty, jeśli o to poproszę.
