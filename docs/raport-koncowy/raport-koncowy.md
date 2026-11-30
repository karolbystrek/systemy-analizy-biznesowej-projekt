# Zbiory i wartość eksportu kawy — raport końcowy

**Przedmiot:** Systemy Analizy Biznesowej  
**Zespół:** Karol Bystrek, Mateusz Bielówka, Patryk Chamera, Olaf Grykałowski  
**Narzędzie BI:** Python — Streamlit + Plotly  
**Zakres:** 51 krajów, lata 2000–2023  
**Dashboard:** `dashboard/app.py` · **Baza:** `data/coffee.db`  
**Prezentacja:** `docs/prezentacja-cw5/index.html`

## 1. Cel i odbiorca

Odbiorcą jest właściciel hurtowni zielonej kawy zaopatrującej polskie palarnie.

Klient chce wiedzieć, **gdzie szukać dodatkowych dostawców**, gdy u dotychczasowych krajów będą słabe zbiory — kto ma sensowną skalę eksportu i potrafi utrzymać dostawy w trudnym roku.

W projekcie przygotowaliśmy:

- połączone dane z kilku źródeł w jednej bazie SQLite,
- definicje KPI (K1–K10 + M1),
- eksploracyjną analizę i test hipotez H1–H3,
- działający dashboard (3 strony),
- rekomendację **3 krajów** do dalszego poszukiwania dostawców,
- prezentację HTML i ten raport końcowy.

## 2. Przebieg pracy (CRISP-DM)

| Etap | Co zrobiliśmy |
|---|---|
| Business Understanding | opis problemu, KPI, hipotezy (`Opis_projektu_kawa.md`) |
| Data Understanding | źródła, profilowanie, EDA, porównanie BI (`docs/raport-cw2/`) |
| Data Preparation | czyszczenie, model SQLite, reguły jakości (`docs/raport-cw3/`) |
| Modeling / Evaluation | dashboard, wnioski, rekomendacje (`docs/raport-cw4/`) |
| Deployment | finalny dashboard + prezentacja + ten raport |

## 3. Źródła i model danych

| Źródło | Rola |
|---|---|
| FAOSTAT (produkcja + handel) | zbiory, plon, eksport w tonach i USD |
| Bank Światowy — klimat (ERA5) | temperatura i opady w kraju |
| Bank Światowy — Pink Sheet | światowe ceny arabiki i robusty |
| Bank Światowy — CPI USA | przeliczenie na ceny stałe z 2023 r. |
| ICO / USDA | dominujący gatunek w kraju |

Klucz łączenia: **kraj + rok** (kody M49/ISO3). Wynik: **51 krajów × 24 lata** (1224 rekordy), ok. **89%** światowego eksportu kawy w 2023 r.

Dane i KPI są w SQLite; raport i dashboard korzystają z tych samych widoków SQL (`sql/views.sql`).

![Model danych](img/model-er.png)

## 4. Jakość danych — najważniejsze decyzje

| Problem | Decyzja |
|---|---|
| Niepełny eksport 2000–2023 | 24 kraje wyłączone z modelu (żaden &gt; 0,24% rynku) |
| USA jako reeksporter | poza rekomendacjami (eksport ≫ zbiory) |
| Szacunki FAO (ok. 22–44%) | zachowane flagi; wartości nie „poprawiane” na siłę |
| Skrajne USD/kg | oznaczone jako outliery (premium / błędy), nie usuwane automatycznie |
| Pogoda krajowa ≠ plantacje | K8/K9 względem normy kraju 1991–2020; pogoda tylko jako tło |
| Mali eksporterzy | w analizie zmian próg ≥ 1 tys. t/rok |

## 5. KPI — co mierzymy

| KPI | Prosto mówiąc | Po co hurtowni |
|---|---|---|
| K1 | ile ton wyeksportowano | skala dostaw |
| K2 | wartość eksportu (USD) | waga handlowa |
| K3 | wartość za kg | poziom cen |
| K4 / K5 | zmiana ilości / wartości r/r | stabilność |
| K6 | K3 bez inflacji | czy kraj naprawdę drożeje |
| K7–K9 | pogoda vs plon / norma | tło ryzyka |
| **K10** | jak eksport reaguje na spadek zbiorów &gt; 10% | **główne kryterium dostawcy** |
| M1 | efekt ilości vs efekt ceny w zmianie K2 | skąd bierze się zmiana wartości |

Duży eksport (K1) mówi o skali. K10 mówi, czy kraj dalej wysyła kawę, gdy ma słaby rok na plantacjach. K7–K9 są tylko tłem — nie decydują o rekomendacji.

## 6. Hipotezy i wyniki

### Co sprawdzaliśmy

| Hipoteza | Treść |
|---|---|
| **H1** | Gdy zbiory spadną o ponad 10% r/r, eksport w tym samym roku też spada mocniej niż w zwykłych latach. |
| **H2** | Gdy spada ilość eksportu, wyższa cena za kg sprawia, że wartość eksportu w cenach stałych nie maleje — w co najmniej połowie przypadków. |
| **H3** | Gdy pogoda odbiega od typowej dla kraju, plon jest przeciętnie gorszy niż w latach „w normie”. |

### Wyniki

| Hipoteza | Ocena | Uzasadnienie |
|---|---|---|
| **H1** | **potwierdzona** | Przy spadku zbiorów &gt; 10% mediana zmiany eksportu ≈ **−12,8%**, w pozostałych latach ≈ **+1,7%**. Słabe zbiory grożą mniejszymi dostawami — stąd potrzeba K10. |
| **H2** | **niepotwierdzona** | Wyższa cena „ratuje” wartość tylko w ok. **21%** przypadków (cel: ≥ 50%). Hurtownia nie może liczyć, że sama cena uratuje kontrakt. |
| **H3** | **niepotwierdzona** | Odchylenie plonu od trendu jest praktycznie takie samo w normie i poza nią (~0,1%). Pogoda w danych to średnia kraju, a kawa rośnie w górach — sygnał jest za gruby. |

### Inne wnioski z danych

1. Rynek jest **skoncentrowany** — kilka krajów daje większość eksportu.
2. Wartość eksportu rośnie mocniej niż ilość — dużą rolę grają **ceny i inflacja**.
3. Wartość za kg **podąża** za cenami światowymi gatunku (korelacja ok. 0,95–0,96).
4. **K10** lepiej wybiera dostawcę niż sam duży wolumen.

## 7. Ciekawostki i problemy znalezione w danych

- **USA = reeksporter.** Sprzedają ok. **12,8×** więcej kawy, niż zbierają — to handel, nie kraj plantacji. Wyłączyliśmy je z rekomendacji dostawców.
- **Pogoda w górach ≠ średnia kraju.** Optimum z literatury (DaMatta & Ramalho) prawie nigdy nie pasuje do średniej krajowej (w 26 z 29 krajów arabiki ani razu). Dlatego K8/K9 liczymy względem **normy kraju 1991–2020**, nie optimum literaturowego.
- **Inflacja „zjada” wzrost cen.** Średnia wartość za kg wzrosła nominalnie o ~161%, a w cenach stałych tylko o ~68% — ok. **58%** wzrostu to inflacja. Stąd KPI **K6** i przełącznik cen bieżących / stałych.
- **22–44%** wartości z FAO to szacunki (flagi E/I), nie oficjalne pomiary.
- **Dziwnie drogie kraje.** Np. Jamajka ~8× cena światowa arabiki — kawa premium *Blue Mountain*. W Azji bywają też niszówki typu *kopi luwak*. Takie rekordy traktujemy jako **outliery**: szukamy klasycznej zielonej kawy dla polskiego rynku.
- **Dziwnie tanie kraje.** Np. Timor Wschodni, Togo, Gwinea ~25–34% ceny światowej — podejrzane / możliwe błędy FAO; oznaczamy, nie „naprawiamy” automatycznie.
- **Małe kraje = dzikie %.** 8 najmniejszych eksporterów (&lt; 1 tys. t/rok) to 0,01% wolumenu, ale większość skoków ±50% r/r — stąd próg w analizie zmian.
- **Cena za kg bywa myląca.** W typowym kraju to ok. **2–3 USD/kg**. Skrajności (prawie za darmo albo kilkadziesiąt–ponad 100 USD/kg) to wyjątki albo błędy, nie „normalna” kawa dla hurtowni.

## 8. Dashboard

Trzy strony = trzy pytania klienta. Filtry: rok, region, gatunek, kraj, ceny bieżące/stałe. Wnioski na stronach są **dynamiczne** (zależą od filtrów). Top 3 dostawców na stronie odporności liczy się z filtra (najlepsze K10).

### Przegląd rynku

![Przegląd rynku](img/ui_przeglad.png)

### Odporność dostaw

![Odporność dostaw](img/ui_odpornosc.png)

### Wartość za kg

![Wartość za kg](img/ui_wartosc.png)

**Uruchomienie:**

```bash
.\.venv\Scripts\python.exe -m streamlit run dashboard/app.py
```

Adres: `http://localhost:8501`

## 9. Rekomendacje

### 9.1 Trzy kraje (pełny filtr / rekomendacja projektu)

| Kraj | Gatunek | Śr. eksport | K10 | Uzasadnienie |
|---|---|---|---|---|
| **Ethiopia** | arabika | ~187 tys. t | **+7,5%** | Przy słabych zbiorach eksport zwykle się utrzymuje |
| **Colombia** | arabika | ~597 tys. t | **−1,0%** | Duża skala, eksport prawie stabilny |
| **Brazil** | arabika | ~1,7 mln t | **−3,8%** | Największy eksporter; spadek łagodny względem wielu konkurentów |

Kryterium: sensowny wolumen + ≥ 3 lata słabych zbiorów + najlepsza odporność K10 wśród dużych eksporterów.

### 9.2 Rekomendacje operacyjne

1. Traktować K10 jako pierwsze sito listy dostawców, a K1 jako warunek skali.
2. Porównywać K3 kraju z ceną światową przed negocjacjami (czy nie przepłacamy przez pośrednika).
3. Nie opierać wyboru wyłącznie na pogodzie krajowej — w tym modelu jest zbyt gruba.
4. Po wyborze krajów: kontakty z eksporterami, próbki do palarni, warunki dostaw (poza zakresem tej analizy).

## 10. Ograniczenia — czego dashboard jeszcze nie rozstrzyga

**Patrzymy na kraj, nie na kontener**

- Widzimy eksport całego kraju — nie wiemy, który eksporter, jaki grade ziarna ani czy kawa idzie prosto do Europy.
- Nie liczymy **logistyki**: fracht morski, czas w drodze, opóźnienia w porcie, cła, magazyn w PL.
- Nie mamy umów, MOQ, terminów płatności ani reputacji dostawcy — to decyzja handlowa po analizie.

**Cena w FAO ≠ cena dla hurtowni**

- Wartość za kg to średnia z handlu międzynarodowego, nie oferta „z dostawą do Polski”.
- **Reeksporterzy** (np. USA, czasem kraje UE) dokładają marżę i koszty przeładunku — kawa „z USA” bywa droższa niż z kraju plantacji, mimo że ziarno stamtąd nie pochodzi.
- Ryzyko polityczne, lokalna susza czy strajk w porcie nie mieszczą się w naszych KPI — K10 łapie tylko historię wolumenu.

**Warto dokleić w kolejnym etapie (opcjonalnie):** lead time i koszt frachtu, ścieżka handlu (plantator vs reeksporter), cupping/jakość pod palarnię, scenariusz jednoczesnego słabego roku u kilku dużych eksporterów.

## 11. Technologie

| Obszar | Narzędzia |
|---|---|
| Dane | **Python** + pandas — pobranie, czyszczenie, łączenie; **SQLite** (`coffee.db`); **SQL** — schemat i widoki KPI |
| Analiza | **Jupyter** — EDA, jakość danych, hipotezy; te same wzory KPI w SQL co na dashboardzie |
| Dashboard i dokumenty | **Streamlit** — aplikacja z filtrami (3 strony); **Plotly** — wykresy; **Markdown → PDF** — raporty; prezentacja w **HTML** |

## 12. Podsumowanie

Projekt doprowadził od opisu problemu hurtowni do **działającego dashboardu** i **listy trzech krajów** opartych o odporność eksportu (K10) oraz skalę dostaw. Hipoteza H1 potwierdziła sens takiego kryterium; H2 i H3 pokazały, czego nie wolno przeceniać (samej ceny oraz pogody krajowej). Dane, KPI i wizualizacje są spięte w jednym modelu SQLite i jednym stosie Python — liczby w raporcie i na dashboardzie są zgodne.
