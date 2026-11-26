# Zbiory i wartość eksportu kawy — Część 3: modyfikacje danych

**Zespół:** Karol Bystrek, Mateusz Bielówka, Patryk Chamera, Olaf Grykałowski<br>
**System BI wybrany w Części 2:** Python — Streamlit + Plotly<br>
**Stan:** przygotowanie, integracja i model danych powstały wcześniej; poniżej opisujemy istniejący proces i jego kontrolę, bez powtarzania wykonanych transformacji.

## 1. Wynik etapu

Dane z FAOSTAT, Banku Światowego, ICO oraz źródeł mapujących kraje zostały przygotowane w notebookach i połączone w SQLite. Model obejmuje **51 krajów, lata 2000–2023 i 1224 unikalne rekordy kraj–rok**. Baza przechodzi `PRAGMA integrity_check`, nie ma naruszeń kluczy obcych ani powtórzonych par `iso3 + year`.

Przygotowanie wykonywały wcześniej notebooki `01_coffee_climate.ipynb`, `02_build_database.ipynb` i `03_quality_eda.ipynb`. Zachowujemy istniejące pliki wynikowe, tabele reguł jakości i model — nie wykonujemy ponownie oczyszczania tylko po to, aby powtórzyć wcześniejsze kroki. Kontrola bazy na potrzeby tego raportu potwierdziła ich wynik.

## 2. Źródła i problemy jakości danych

| Źródło | Wykorzystanie i klucz |
|---|---|
| FAOSTAT QCL | Zbiory, powierzchnia i plon kawy; kraj i rok |
| FAOSTAT TCL | Ilość i wartość eksportu zielonej kawy; kod M49 kraju i rok |
| World Bank CCKP / ERA5 | Roczna temperatura i opady; ISO3 kraju i rok |
| World Bank Pink Sheet | Roczne ceny arabiki i robusty; rok |
| World Bank WDI | CPI USA; rok |
| ICO oraz uzupełnienia USDA FAS | Dominujący gatunek w kraju; ISO3 po mapowaniu nazw |
| UN M49 | Kod M49, ISO3 i region kraju |
| Literatura agronomiczna | Pomocnicze przedziały pogody dla arabiki i robusty |

| Problem | Rozwiązanie i decyzja |
|---|---|
| Niepełny eksport w latach 2000–2023 | Z 75 producentów 51 ma komplet eksportu dla wszystkich 24 lat. Pozostałe 24 kraje wyłączono z modelu; żaden nie przekraczał 0,24% światowego eksportu. Lista jest w `data/processed/excluded_export_countries.csv`. |
| Zerowy wolumen eksportu | Zachowano 21 obserwacji w 5 krajach jako prawdziwe zera. Nie uzupełniano ich. Wartość za kg i jej wariant realny są niezdefiniowane przy zerowym wolumenie, więc widok używa `NULLIF`, a nie dzielenia przez zero. |
| Brak gatunku w ICO | Dwa przypisania uzupełniono na podstawie USDA FAS. Cztery kraje w modelu nadal nie mają gatunku; nie przypisujemy im ceny referencyjnej arabiki ani robusty. |
| Różne nazwy krajów w źródłach | Łączenie oparto na kodach M49/ISO3, a nie na tekstowych nazwach. Dla ICO zastosowano cztery jawne aliasy. Agregat FAOSTAT „China” pominięto, aby nie dublować Chin kontynentalnych. |
| Różne jednostki | Eksport FAOSTAT w tysiącach USD przeliczono na USD przez mnożenie przez 1000. Wolumeny zapisano w tonach, ceny za kg w USD/kg, a powierzchnię w hektarach. |
| Szacunki i imputacje FAOSTAT | Flagi źródłowe `A`, `E`, `I`, `X` zachowano w tabeli faktów; wartości nieoficjalnych nie usuwano ani nie zastępowano nowymi szacunkami. Udziały nieoficjalnych flag wynoszą w przybliżeniu: zbiory 22%, plon 44%, eksport ilościowo 25%, eksport wartościowo 22%. |
| Skrajne lub podejrzane wartości | Nie usuwano automatycznie obserwacji oznaczonych regułami R8–R11: 309 dużych zmian r/r, 152 przypadków eksportu większego niż zbiory, 150 odchyleń wartości za kg od ceny referencyjnej oraz 1 rozbieżności plonu. Zapisano je do kontroli w `data/processed/dq_review.csv`. |
| Krajowa pogoda nie odpowiada plantacjom | Średnie krajowe pozostają ograniczeniem analizy. Pogodę traktujemy jako kontekst, nie jako dowód przyczynowości ani samodzielne kryterium wyboru dostawcy. |

Puste wartości nie są zastępowane zerami. Brak wyniku KPI wynikający z zerowej podstawy pozostaje pusty; flagi jakości i podejrzane obserwacje pozostają dostępne do interpretacji.

## 3. Ważne transformacje

Wszystkie wymienione poniżej operacje wykonano wcześniej głównie w Pythonie (pandas) w notebookach; SQLite przechowuje ich wynik i egzekwuje reguły modelu.

| Operacja | Dlaczego / wynik |
|---|---|
| Filtrowanie FAOSTAT do zielonej kawy, wymaganych elementów eksportu i lat 2000–2023 | Ogranicza dane do zakresu biznesowego i wspólnego okresu analizy. |
| Pivot FAOSTAT eksportu z wierszy „ilość / wartość” do kolumn oraz przeliczenie 1000 USD → USD | Daje jeden rekord kraju–roku i spójne jednostki dla KPI. |
| Mapowanie kraju przez M49 i ISO3; ujednolicenie nazw ICO przez aliasy | Pozwala bezpiecznie łączyć źródła, których nazwy krajów się różnią. |
| Pivot danych pogodowych z układu zmienna–rok do kolumn temperatury i opadów | Umożliwia połączenie z produkcją po `iso3 + year`. |
| Obliczenie anomalii pogody względem średniej kraju z lat 1991–2020 | Ujednolica punkt odniesienia dla poszczególnych krajów. |
| Ograniczenie faktów do krajów z kompletnym eksportem w całym okresie | Zapewnia porównywalny panel 51 × 24; niepełne kraje są jawnie zapisane na liście wykluczeń. |
| Dołączenie cen i CPI po roku oraz gatunku po kraju | Umożliwia obliczenie wartości realnych i zestawienie eksportu z ceną światową. |
| Zapis flag FAOSTAT, ograniczeń `CHECK`, kluczy głównych i obcych w SQLite | Zachowuje pochodzenie wartości oraz wymusza podstawową spójność modelu. |

## 4. Kolumny pochodne i KPI

Pola istnieją już w tabelach i widokach SQL. Wzory w `sql/views.sql` są wspólne dla analizy i aplikacji.

| Pole | Logika | Cel biznesowy |
|---|---|---|
| `yield_deviation_pct` | Odchylenie plonu od liniowego trendu danego kraju z lat 2000–2023, w procentach trendu | Porównanie plonu z typowym trendem kraju. |
| `temperature_anomaly_c` | Temperatura roczna minus średnia kraju z lat 1991–2020 | Pokazanie nietypowo ciepłych lub chłodnych lat. |
| `precipitation_anomaly_pct` | `(opady roczne / średnia opadów 1991–2020 − 1) × 100` | Porównywanie odchyleń opadów pomiędzy krajami. |
| K3 `usd_per_kg` | `export_value_usd / (export_t × 1000)`; brak wyniku, gdy wolumen wynosi zero | Średnia wartość eksportowa za kg; nie jest ceną konkretnego kontraktu. |
| K4 i K5: zmiana r/r | `100 × (wartość bieżąca / wartość poprzednia − 1)` dla wolumenu i wartości; zero w podstawie daje brak wyniku | Stabilność dostaw i zmiana wartości eksportu. |
| K6 `k6_usd_2023_per_kg` | `K3 × CPI(2023) / CPI(rok)` | Porównanie wartości za kg po korekcie o inflację. |
| K7 | Korelacja Pearsona między odtrendowanym plonem a odtrendowaną temperaturą oraz opadami, osobno | Pomocniczy kontekst wrażliwości plonu. |
| K8 i K9 | K8: udział lat z obiema anomaliami w granicach ±1 odchylenia standardowego kraju. K9: RMS anomalii temperatury i opadów | Opis zmienności pogody bez udawania, że średnia krajowa opisuje warunki na plantacji. |
| K10 `k10_export_resilience_pct` | Mediana K4 w latach, gdy zbiory spadły o ponad 10% r/r; obok liczba takich lat | Ocena odporności eksportu. Małe liczby słabszych lat należy interpretować ostrożnie. |
| M1: efekty ilości i ceny | Symetryczny podział zmiany wartości: `ΔQ × (P₀ + P₁)/2` oraz `ΔP × (Q₀ + Q₁)/2`; suma równa zmianie wartości | Rozdzielenie, czy wartość eksportu zmieniła się przez ilość, czy wartość za kg. |

## 5. Integracja w systemie BI i finalny model

W Części 2 zarekomendowano **Streamlit + Plotly**. Dane są przygotowywane w Pythonie, a finalny wspólny model źródeł jest w `data/coffee.db`. `dashboard/app.py` otwiera tę bazę w trybie tylko do odczytu. Nie deklarujemy importu do Power BI ani innego niewybranego systemu.

| Tabela / widok | Zawartość | Liczba wierszy |
|---|---|---:|
| `fact_country_year` | Zbiory, plon, eksport, pogoda i flagi FAOSTAT; PK (`iso3`, `year`) | 1224 |
| `dim_country` | Nazwa, kody M49/ISO3, region, gatunek i normy pogody; PK `iso3` | 51 |
| `dim_year` | Ceny światowe, CPI i mnożnik cen stałych; PK `year` | 24 |
| `ref_weather_optimum` | Dwa rekordy referencyjne: arabika i robusta | 2 |
| `weather_yield_correlation` | Korelacje K7 i liczba obserwacji; PK/FK `iso3` | 51 |
| `v_kpi_country_year` | KPI i pochodne dla kraju–roku | 1224 |
| `v_kpi_country` | KPI zagregowane dla kraju, w tym K10 | 51 |

Relacje: `dim_country.iso3` 1:N `fact_country_year.iso3`; `dim_year.year` 1:N `fact_country_year.year`; `dim_country.iso3` 1:0..1 `weather_yield_correlation.iso3`; gatunek w `dim_country` wskazuje `ref_weather_optimum.species`. Ceny kawy i CPI dołączono po roku, dane krajowe po kodzie kraju i roku; połączenia są walidowane pod kątem oczekiwanej liczności.

Kontrola wykonana na dostarczonej bazie: 1224 różne pary kraj–rok, zero braków klucza i podstawowych miar, zero duplikatów, `integrity_check = ok`, `foreign_key_check` bez wyników. Widoki KPI zwracają odpowiednio 1224 i 51 wierszy.

**Zakres aplikacji:** w Części 2 `dashboard/app.py` był wireframe’em — pobierał z SQLite wymiary krajów i lat, a wykresy miały placeholdery. Na potrzeby Części 3 strona przeglądu pokazuje teraz wybrany rekord kraju i roku z `v_kpi_country_year`, łączący miary produkcji, eksportu, pogody i KPI. Właściwe wizualizacje oraz pełne działanie filtrów nadal należą do Części 4; placeholdery nie są przedstawiane jako ukończony dashboard.

## 6. Korekta założeń projektu

Najważniejsze korekty wykonano już po EDA w Części 2; w Części 3 je utrzymujemy i dokumentujemy, nie zmieniając ponownie zakresu:

1. **K8/K9:** zamiast oceniać średnią pogodę całego kraju względem optimum literaturowego, odnosimy anomalie do normy danego kraju z lat 1991–2020. Średnia krajowa nie opisuje wysokości i mikroklimatu plantacji.
2. **Pogoda i H3:** EDA nie wykazało przekonującego związku anomalii pogody z odchyleniem plonu. K7–K9 pozostają kontekstem, nie kryterium rankingu ani wnioskiem przyczynowym.
3. **Zakres geograficzny i czasowy:** pozostaje 51 krajów z kompletnym eksportem, lata 2000–2023. Brak pełnego eksportu eliminuje 24 producentów; nie zastępujemy brakujących lat imputacjami.
4. **Zakres części porównań EDA:** tabela faktów nadal obejmuje 51 krajów, ale wybrane porównania zmian, cen i pogody w Części 2 obejmowały 42 kraje — bez USA (reeksporter) i ośmiu krajów o średnim eksporcie poniżej 1000 t rocznie. To filtr analityczny, a nie usunięcie tych krajów z modelu.
5. **Odporność dostaw:** słabe zbiory definiujemy jako spadek produkcji większy niż 10% r/r. K10 przy małej liczbie takich lat wymaga ostrożności; przy wyborze dostawców raport Części 2 przyjmuje minimum 3 obserwacje.

Hipoteza H2 w Części 2 nie została potwierdzona: wzrost wartości eksportu w cenach stałych rekompensował spadek wolumenu tylko w 21% analizowanych przypadków. Nie zmieniamy definicji po fakcie; wynik i ograniczenie mają pozostać widoczne w dalszym dashboardzie.

## 7. Materiał dowodowy (8 ilustracji z wcześniejszych wyników)

To istniejące eksporty wykresów i diagramu z notebooka/raportu Części 2, wykorzystane ponownie, ponieważ analizy wykonano wcześniej. Nie są inscenizowanymi zrzutami nieukończonego dashboardu.

1. Model i relacje tabel:

   ![Diagram ER bazy](../raport-cw2/img/model-er.png)

2. Profil rozkładów i wykryte skrajności:

   ![Rozkłady danych](../raport-cw2/img/e1_distributions.png)

3. Porównanie krajów po integracji:

   ![Ranking eksporterów](../raport-cw2/img/e2_ranking.png)

4. Dane w szeregu czasowym i ceny stałe:

   ![Trend eksportu](../raport-cw2/img/e3_trend.png)

5. K3 i ceny referencyjne:

   ![Wartość za kg](../raport-cw2/img/e4_unit_value_vs_world_price.png)

6. Produkcja, eksport i opóźnienie:

   ![Zbiory a eksport](../raport-cw2/img/e5_harvest_vs_export.png)

7. Ograniczenia pomiaru pogody:

   ![Pogoda a plon](../raport-cw2/img/e6_weather_vs_yield.png)

8. Zależności pomiędzy polami pochodnymi:

   ![Macierz korelacji](../raport-cw2/img/e7_correlation.png)

## 8. Pliki procesu

- [Notebook przygotowania produkcji i pogody](../../notebooks/01_coffee_climate.ipynb)
- [Notebook budowy bazy i integracji źródeł](../../notebooks/02_build_database.ipynb)
- [Notebook reguł jakości i EDA](../../notebooks/03_quality_eda.ipynb)
- [Schemat SQLite](../../sql/schema.sql) i [widoki KPI](../../sql/views.sql)
- [Baza danych](../../data/coffee.db)
- [Aplikacja Streamlit](../../dashboard/app.py)
- [Raport i wyniki Części 2](../raport-cw2/raport-cw2.md)
