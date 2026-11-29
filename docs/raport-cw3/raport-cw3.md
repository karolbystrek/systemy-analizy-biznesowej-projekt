# Zbiory i wartość eksportu kawy — Część 3: modyfikacje danych

**Zespół:** Karol Bystrek, Mateusz Bielówka, Patryk Chamera, Olaf Grykałowski<br>
**System BI wybrany w Części 2:** Python - Streamlit + Plotly<br>

## 1. Wynik etapu

Dane z FAOSTAT, Banku Światowego, ICO oraz źródeł mapujących kraje zostały przygotowane w notebookach i połączone w SQLite. Model obejmuje **51 krajów, lata 2000–2023 i 1224 unikalne rekordy kraj–rok**. Baza przechodzi `PRAGMA integrity_check`, nie ma naruszeń kluczy obcych ani powtórzonych par `iso3 + year`.

Przygotowane wcześniej notebooki `01_coffee_climate.ipynb`, `02_build_database.ipynb` i `03_quality_eda.ipynb` zapewniły kompleksowe przygotowanie danych. Istniejące pliki wynikowe, tabele reguł jakości i model nie wymagały wielu dodatkowych operacji oczyszczania, czy innych transformacji. W aplikacji Streamlit rozszerzono wcześniejszy wireframe o prezentację wybranego rekordu kraju i roku z widoku `v_kpi_country_year`.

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

| Problem | Status i decyzja |
|---|---|
| Niepełny eksport w latach 2000–2023 | Zrobione w etapie 2: 24 kraje z niekompletnymi danymi wyłączono z modelu; żaden nie przekraczał 0,24% światowego eksportu. |
| Brak gatunku w ICO | Zrobione w etapie 2: dwa przypisania uzupełniono na podstawie USDA FAS. Cztery kraje nadal nie mają przypisanego gatunku; nie przypisujemy im ceny referencyjnej arabiki ani robusty. |
| Różne nazwy krajów w źródłach | Zrobione w etapie 2: łączenie oparto na kodach M49/ISO3, a nie na tekstowych nazwach. |
| Różne jednostki | Zrobione w etapie 2: eksport FAOSTAT w tysiącach USD przeliczono na USD przez mnożenie przez 1000. Wolumeny zapisano w tonach, ceny za kg w USD/kg, a powierzchnię w hektarach. |
| Szacunki i imputacje FAOSTAT | Zrobione w etapie 2: zachowano flagi źródłowe `A`, `E`, `I`, `X`; wartości nieoficjalnych nie usuwano ani nie zastępowano nowymi szacunkami. Ich udziały wynoszą w przybliżeniu: zbiory 22%, plon 44%, eksport ilościowo 25%, eksport wartościowo 22%. |
| Skrajne lub podejrzane wartości | Zrobione w etapie 2: obserwacji oznaczonych regułami R8–R11 nie usuwano automatycznie. Oznaczono 309 dużych zmian r/r, 152 przypadki eksportu większego niż zbiory, 150 odchyleń wartości za kg od ceny referencyjnej oraz 1 rozbieżność plonu. Wykaz kontroli zapisano w `dq_review.csv`. |
| Krajowa pogoda nie odpowiada plantacjom | Decyzja z E2: średnie krajowe pozostają ograniczeniem analizy. Pogodę traktujemy jako kontekst, nie jako dowód przyczynowości ani samodzielne kryterium wyboru dostawcy. |

Puste wartości nie są zastępowane zerami. Brak wyniku KPI wynikający z zerowej podstawy pozostaje pusty; flagi jakości i podejrzane obserwacje pozostają dostępne do interpretacji.

## 3. Wykonane ważne transformacje

Poniższe czynności są wymienione w celu udokumentowania pochodzenia modelu. Szczegółowy opis integracji, jakości danych i wyników znajduje się w raporcie Części 2.

| Operacja | Status |
|---|---|
| Filtrowanie FAOSTAT do zielonej kawy, wymaganych elementów eksportu i lat 2000–2023 | Wykonano w E2 |
| Pivot eksportu FAOSTAT z wierszy „ilość / wartość” do kolumn oraz przeliczenie 1000 USD → USD | Wykonano w E2 |
| Mapowanie krajów przez M49 i ISO3 oraz ujednolicenie nazw ICO | Wykonano w E2 |
| Pivot danych pogodowych do kolumn temperatury i opadów | Wykonano w E2 |
| Obliczenie anomalii pogody względem średniej kraju z lat 1991–2020 | Wykonano w E2 |
| Ograniczenie modelu do krajów z kompletnym eksportem w całym okresie | Wykonano w E2 |
| Dołączenie cen i CPI po roku oraz gatunku po kraju | Wykonano w E2 |
| Zapis flag FAOSTAT, ograniczeń `CHECK`, kluczy głównych i obcych w SQLite | Wykonano w E2 |

## 4. Kolumny pochodne i KPI — przykłady

Wszystkie pola pochodne, wskaźniki K3–K10 i miara M1 zostały uprzednio zdefiniowane oraz zapisane w tabelach i widokach SQL aplikacja korzysta z istniejących definicji w `sql/views.sql`, wspólnych dla analizy i dashboardu.

| Pole | Logika | Cel biznesowy |
|---|---|---|
| `yield_deviation_pct` | Odchylenie plonu od liniowego trendu danego kraju z lat 2000–2023, w procentach trendu | Porównanie plonu z typowym trendem kraju. |
| `temperature_anomaly_c` | Temperatura roczna minus średnia kraju z lat 1991–2020 | Pokazanie nietypowo ciepłych lub chłodnych lat. |
| `precipitation_anomaly_pct` | `(opady roczne / średnia opadów 1991–2020 − 1) × 100` | Porównywanie odchyleń opadów pomiędzy krajami. |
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



Kontrola wykonana na dostarczonej bazie: 1224 różne pary kraj–rok, zero braków klucza i podstawowych miar, zero duplikatów, `integrity_check = ok`, `foreign_key_check` bez wyników. Widoki KPI zwracają odpowiednio 1224 i 51 wierszy.

**Zakres aplikacji:** w Części 2 `dashboard/app.py` był wireframe’em - pobierał z SQLite wymiary krajów i lat, a wykresy miały placeholdery. Na potrzeby Części 3 strona przeglądu pokazuje teraz wybrany rekord kraju i roku z `v_kpi_country_year`, łączący miary produkcji, eksportu, pogody i KPI. Właściwe wizualizacje oraz pełne działanie filtrów nadal należą do Części 4.

## 6. Finalne założenia

Poniższe decyzje zostały podjęte na podstawie EDA w E2. W Etapie 3 zachowujemy je bez zmiany zakresu:

1. **K8/K9:** zamiast oceniać średnią pogodę całego kraju względem optimum literaturowego, odnosimy anomalie do normy danego kraju z lat 1991–2020. Średnia krajowa nie opisuje wysokości i mikroklimatu plantacji.
2. **Pogoda i H3:** EDA nie wykazało przekonującego związku anomalii pogody z odchyleniem plonu. K7–K9 pozostają kontekstem, nie kryterium rankingu ani wnioskiem przyczynowym.
3. **Zakres geograficzny i czasowy:** pozostaje 51 krajów z kompletnym eksportem, lata 2000–2023. Brak pełnego eksportu eliminuje 24 producentów; nie zastępujemy brakujących lat danymi domyślnymi, ani interpolacją.
4. **Zakres części porównań EDA:** tabela faktów obejmuje 51 krajów, ale wybrane porównania zmian, cen i pogody obejmowały 42 kraje — bez USA (reeksporter) i ośmiu krajów o średnim eksporcie poniżej 1000 t rocznie. Zostało to zastosowane jako filtr analityczny, a nie jako pominięcie tych krajów w modelu.
5. **Odporność dostaw:** słabe zbiory definiujemy jako spadek produkcji większy niż 10% r/r. K10 przy małej liczbie takich lat wymaga ostrożności w analizie.

Hipoteza H2 w Części 2 nie została potwierdzona: wzrost wartości eksportu w cenach stałych rekompensował spadek wolumenu tylko w 21% analizowanych przypadków.

## 7. Materiał dowodowy

1. Widok Dashboardu z  widokiem wyfiltrowanego rekordu jako minimalny test działania SQL Connection:

   ![Dashboard](../raport-cw3/img/screenshot.png)

2. Model i relacje tabel:

   ![Diagram ER bazy](../raport-cw2/img/model-er.png)


## 8. Pliki procesu

- Notebook przygotowania produkcji i pogody `./notebooks/01_coffee_climate.ipynb`
- Notebook budowy bazy i integracji źródeł `./notebooks/02_build_database.ipynb`
- Notebook reguł jakości i EDA `./notebooks/03_quality_eda.ipynb`
- Schemat SQLite `../../sql/schema.sql` i widoki KPI `./sql/views.sql`
- Baza danych `./data/coffee.db`
- Aplikacja Streamlit `./dashboard/app.py`

