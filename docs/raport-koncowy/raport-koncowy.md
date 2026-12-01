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
- rekomendację krajów **bazowych i zapasowych** do dalszego poszukiwania dostawców,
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

| Źródło | Co daje | Dlaczego to źródło |
|---|---|---|
| FAOSTAT (produkcja + handel) | zbiory, plon, eksport w tonach i USD | jedyne bezpłatne źródło z produkcją *i* handlem kawą dla wszystkich krajów w jednej metodyce |
| Bank Światowy — klimat (ERA5) | temperatura i opady w kraju | ta sama metoda pomiaru dla każdego kraju i roku |
| Bank Światowy — Pink Sheet | światowe ceny arabiki i robusty | standardowy punkt odniesienia ceny na rynku |
| Bank Światowy — CPI USA | inflacja | przeliczenie USD na ceny stałe z 2023 r. |
| ICO / USDA | dominujący gatunek w kraju | porównanie kraju z ceną *właściwego* gatunku |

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

| KPI | Wzór | Po co hurtowni |
|---|---|---|
| K1 | eksport kraju [t] | skala dostaw |
| K2 | eksport kraju [USD] | waga handlowa |
| K3 | K2 / K1 [USD/kg] | poziom cen |
| K4 / K5 | K1(t) / K1(t−1) − 1 · K2(t) / K2(t−1) − 1 | stabilność r/r |
| K6 | K3 × CPI(2023) / CPI(t) | czy kraj naprawdę drożeje, czy to inflacja |
| K7–K9 | korelacja temperatura–plon; % lat z pogodą w normie kraju 1991–2020; RMS anomalii | tło ryzyka |
| **K10** | **mediana K4** w latach, gdy zbiory spadły o &gt; 10% r/r (min. 3 takie lata) | **główne kryterium dostawcy** |
| M1 | ΔK2 = efekt ilości (ΔK1 × średnia cena) + efekt ceny (ΔK3 × średni wolumen) | skąd bierze się zmiana wartości |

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

### 5 najważniejszych wniosków biznesowych

1. **Słabe zbiory oznaczają mniej kawy w tym samym roku** — przy spadku zbiorów &gt; 10% eksport zmienia się o −12,8% (mediana), w innych latach o +1,7% (H1).
2. **Wyższa cena nie rekompensuje braków** — utrzymuje wartość eksportu tylko w 21% przypadków (H2). W słabym roku trzeba szukać ilości u innego dostawcy.
3. **Rynek jest skoncentrowany** — Brazylia, Wietnam i Kolumbia dają 62% eksportu w 2023 r., więc ryzyko jednego kraju jest duże.
4. **Wzrost wartości rynku to głównie cena i inflacja** — w latach 2000–2023 wartość +203% przy ilości +31%; ok. 58% nominalnego wzrostu USD/kg to inflacja. Wartość za kg podąża za ceną światową gatunku (korelacja ok. 0,95–0,96).
5. **Pogoda krajowa nie przewiduje plonu** (H3) — nie jest kryterium wyboru dostawcy.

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

### 9.1 Kraje bazowe i zapasowe

Rynek jest skoncentrowany (top 3 = 62% eksportu w 2023 r.), a hurtownia najpewniej już kupuje u liderów. Dlatego dzielimy rekomendację na dwie grupy. Wybieramy spośród eksporterów ≥ 50 tys. t/rok z ≥ 3 latami słabych zbiorów.

**Podstawa — skala i stabilność**

| Kraj | Gatunek | Śr. eksport | K10 | Uzasadnienie |
|---|---|---|---|---|
| **Brazylia** | arabika | ~1,7 mln t | **−3,8%** | Największy eksporter; w słabym roku spadek łagodny względem typowego kraju (mediana K10 ≈ −13%) |
| **Kolumbia** | arabika | ~597 tys. t | **−1,0%** | Duża skala, eksport prawie stabilny |

**Zapas — inny rytm zbiorów niż u liderów**

| Kraj | Gatunek | Śr. eksport | K10 | Gdy Brazylia ma słaby rok |
|---|---|---|---|---|
| **Etiopia** | arabika | ~187 tys. t | **+7,5%** | eksport średnio **+23%** (7 słabych lat Brazylii) |
| **Nikaragua** | arabika | ~105 tys. t | **+26,8%** | 0 wspólnych słabych lat z Brazylią (Nikaragua: 7 słabych lat) |

Słabe lata Brazylii (spadek zbiorów > 10%): 2003, 2005, 2007, 2009, 2017, 2019, 2021 — często co 2 lata.

Dashboard liczy top 3 z niższym progiem (≥ 1 tys. t/rok), więc pokazuje też małe kraje, np. Burundi (~17 tys. t). Taka skala jest za mała dla hurtowni, dlatego w rekomendacji stosujemy próg 50 tys. t.

### 9.2 Rekomendacje operacyjne

1. Zawrzeć **stały mały kontrakt** w Etiopii lub Nikaragui już teraz, żeby relacja z dostawcą istniała przed słabym rokiem.
2. Traktować K10 jako pierwsze sito listy dostawców, a K1 jako warunek skali.
3. Porównywać K3 kraju z ceną światową przed negocjacjami (czy nie przepłacamy przez pośrednika).
4. Śledzić zbiory Brazylii i planować zakupy zapasowe z wyprzedzeniem (słabe lata często co 2 lata).
5. Nie opierać wyboru wyłącznie na pogodzie krajowej — w tym modelu jest zbyt gruba.
6. Po wyborze krajów: kontakty z eksporterami, próbki do palarni, warunki dostaw (poza zakresem tej analizy).

## 10. Ograniczenia, ryzyka i dalsze kroki

**Patrzymy na kraj, nie na kontener**

- Widzimy eksport całego kraju — nie wiemy, który eksporter, jaki grade ziarna ani czy kawa idzie prosto do Europy.
- Nie liczymy **logistyki**: fracht morski, czas w drodze, opóźnienia w porcie, cła, magazyn w PL.
- Nie mamy umów, MOQ, terminów płatności ani reputacji dostawcy — to decyzja handlowa po analizie.

**Cena w FAO ≠ cena dla hurtowni**

- Wartość za kg to średnia z handlu międzynarodowego, nie oferta „z dostawą do Polski”.
- **Reeksporterzy** (np. USA, czasem kraje UE) dokładają marżę i koszty przeładunku — kawa „z USA” bywa droższa niż z kraju plantacji, mimo że ziarno stamtąd nie pochodzi.
- Ryzyko polityczne, lokalna susza czy strajk w porcie nie mieszczą się w naszych KPI — K10 łapie tylko historię wolumenu.
- **K10 z małej próby:** Etiopia i Kolumbia mają tylko 3 słabe lata; porównanie z latami słabych zbiorów Brazylii opiera się na 7 latach.

**Dalsze kroki, gdyby projekt był kontynuowany:**

- import do Polski i UE (Eurostat Comext) — skąd i po ile realnie kupuje polski rynek, także jako kontrola danych FAO,
- koszt i czas dostawy (fracht, lead time) jako nowe KPI,
- osobna analiza robusty: Wietnam i Indonezja mają za mało słabych lat do K10, a Uganda ma słabe K10 (−12,9%),
- pogoda dla regionów upraw zamiast średniej kraju (ponowny test H3),
- scenariusz jednoczesnego słabego roku u kilku dużych eksporterów; prognozy zbiorów (USDA) jako wczesne ostrzeżenie,
- po stronie hurtowni: kontakt z eksporterami w Etiopii i Nikaragui, próbki i cupping, mały kontrakt testowy.

## 11. Technologie

| Obszar | Narzędzia |
|---|---|
| Dane | **Python** + pandas — pobranie, czyszczenie, łączenie; **SQLite** (`coffee.db`); **SQL** — schemat i widoki KPI |
| Analiza | **Jupyter** — EDA, jakość danych, hipotezy; te same wzory KPI w SQL co na dashboardzie |
| Dashboard i dokumenty | **Streamlit** — aplikacja z filtrami (3 strony); **Plotly** — wykresy; **Markdown → PDF** — raporty; prezentacja w **HTML** |

## 12. Podsumowanie

Projekt doprowadził od opisu problemu hurtowni do **działającego dashboardu** i **listy krajów bazowych (Brazylia, Kolumbia) i zapasowych (Etiopia, Nikaragua)** opartej o odporność eksportu (K10), skalę dostaw i inny rytm zbiorów niż u liderów. Hipoteza H1 potwierdziła sens takiego kryterium; H2 i H3 pokazały, czego nie wolno przeceniać (samej ceny oraz pogody krajowej). Dane, KPI i wizualizacje są spięte w jednym modelu SQLite i jednym stosie Python — liczby w raporcie i na dashboardzie są zgodne.
