# Raport roboczy 1.0 – ćwiczenie 4

**Projekt:** Zbiory i wartość eksportu kawy  
**Zespół:** Karol Bystrek, Mateusz Bielówka, Patryk Chamera, Olaf Grykałowski  
**Narzędzie BI:** Python – Streamlit + Plotly (`dashboard/app.py`)  
**Dane:** `data/coffee.db` (51 krajów, 2000–2023)

## 1. Cel

Pierwsza działająca wersja dashboardu odpowiadająca na trzy pytania hurtowni zielonej kawy oraz robocze wnioski i rekomendacje (w tym 3 kraje do dalszego poszukiwania dostawców).

## 2. Struktura dashboardu

| Strona | Pytanie klienta | Główne elementy |
|---|---|---|
| Przegląd rynku | Gdzie szukać dostawców? | K1–K6, mapa, ranking top 10, trend, **automatyczne wnioski** |
| Odporność dostaw | Które kraje trzymają eksport przy słabych zbiorach? | K10/K7–K9, scatter (±80%), ranking K10, **top 3 dynamiczne wg filtrów** |
| Wartość za kg | Jak zmieniała się wartość za kg? | K3/K6 vs cena światowa, M1, **automatyczne wnioski dla kraju** |

Filtry wspólne: rok, region, gatunek, kraj, ceny bieżące / stałe z 2023 r.  
Pomoc KPI: przycisk **„❓ Co oznaczają KPI?”** na każdej stronie.

## 3. Screeny UI Streamlit (3 strony)

### 3.1 Przegląd rynku

![UI – przegląd rynku](img/ui_przeglad.png)

KPI z liczbami, mapa/ranking, filtry w sidebarze.

### 3.2 Odporność dostaw

![UI – odporność dostaw](img/ui_odpornosc.png)

Scatter zbiory–eksport (oś ±80%), ranking K10, rekomendacje liczone z filtra.

### 3.3 Wartość za kg

![UI – wartość za kg](img/ui_wartosc.png)

Porównanie K3 z ceną światową i rozkład M1 dla wybranego kraju.

## 4. Wybrane wizualizacje (interpretacja)

### 4.1 Ranking eksporterów

![Ranking top 10](img/01_ranking.png)

**Co widać:** Brazylia i Wietnam dominują wolumen; rynek jest skoncentrowany.  
**Dla hurtowni:** top 3 = duża skala; warto też patrzeć na średnich eksporterów z lepszą odpornością (K10).

### 4.2 Trend wolumenu i wartości

![Trend](img/02_trend.png)

**Co widać:** wartość w cenach stałych rośnie szybciej niż ilość.  
**Wniosek:** zmiany K2 wynikają mocno z cen (i inflacji) — stąd K6 i przełącznik cen.

### 4.3 Zbiory a eksport (scatter, oś ±80%)

![Scatter](img/03_scatter.png)

**Jak czytać:** kropka = kraj–rok; w lewo = spadły zbiory; w dół = spadł eksport; linia −10% = próg słabych zbiorów.  
**Czerwone tło:** słabe zbiory + spadek eksportu. **Zielone tło:** słabe zbiory, a eksport się trzyma.  
**Uwaga UX:** oś ograniczona do ±80% (bez skrajnych % z prawie zerowej bazy), żeby wykres był czytelny.  
**Wniosek:** przy słabych zbiorach eksport zwykle spada → potrzebny K10.

### 4.4 Ranking K10

![K10](img/04_k10.png)

**Co widać:** wśród krajów z ≥ 3 słabymi latami i eksportem ≥ 1 tys. t/rok najlepszą odporność mają m.in. Nikaragua, Burundi, Etiopia; wśród dużych graczy — Etiopia, Kolumbia, Brazylia.  
W dashboardzie **top 3 jest dynamiczne**: zmienia się przy filtrze regionu/gatunku.

### 4.5 Wartość za kg vs cena światowa (Brazylia)

![Unit value](img/05_unit_value.png)

**Co widać:** K3 podąża za ceną światową gatunku.  
**Wniosek:** da się sprawdzić, czy kraj sprzedaje drożej/taniej od rynku (negocjacje).

## 5. Pytania, na które odpowiada dashboard

1. Które kraje i regiony mają największy eksport w wybranym roku?
2. Jak zmieniały się wolumen i wartość w latach 2000–2023?
3. Które kraje utrzymują eksport mimo spadku zbiorów o ponad 10%?
4. Jak wygląda odporność (K10) względem wielkości eksportu?
5. Czy wartość za kg kraju podąża za ceną światową arabiki/robusy?
6. Czy zmiana wartości eksportu wynika głównie z ilości, czy z ceny (M1)?

## 6. Obserwacje, wnioski, rekomendacje

### Obserwacje

1. W 2023 r. łączny eksport w modelu to ok. **6,7 mln t** / **23 mld USD** (bez USA).
2. Rynek jest skoncentrowany; top eksporterzy to m.in. Brazylia, Wietnam, Kolumbia.
3. Przy słabych zbiorach eksport zwykle spada — mediana K10 w pełnym filtrze jest ujemna.
4. Etiopia ma dodatnie K10 (**+7,5%**); Kolumbia ≈ **−1%**, Brazylia ≈ **−3,8%** przy bardzo dużym wolumenie.

### Interpretacja biznesowa

Hurtownia kupująca z 1–2 krajów powinna mieć listę zapasowych dostawców o **wystarczającej skali** i **nie spadającym gwałtownie eksporcie** w latach słabych zbiorów. Pogoda krajowa (K7–K9) jest tylko tłem.

### Rekomendacja – 3 kraje (pełny filtr / raport projektu)

| Kraj | Gatunek | Śr. eksport | K10 | Uzasadnienie |
|---|---|---|---|---|
| **Ethiopia** | arabika | ~187 tys. t | **+7,5%** | Duży eksporter; w słabych latach eksport nawet rośnie |
| **Colombia** | arabika | ~597 tys. t | **−1,0%** | Bardzo duża skala; eksport prawie stabilny |
| **Brazil** | arabika | ~1,7 mln t | **−3,8%** | Największy eksporter; spadek łagodny vs Wietnam/Peru |

W aplikacji top 3 **przelicza się z filtrów** (najlepsze K10 przy ≥ 3 słabych latach i eksporcie ≥ 1 tys. t/rok). Przy wąskim filtrze lista może być inna niż powyższa.

## 7. Mini test UX

| Test | Wynik |
|---|---|
| Uruchomienie lokalne Streamlit | OK |
| Karty KPI z liczbami | OK (m.in. 6,7 mln t / 23,1 mld USD w 2023) |
| Filtry rok / region / gatunek / ceny | OK – przeliczają KPI, wykresy i wnioski |
| Scatter czytelny | OK – oś ±80%, opis pod wykresem |
| Pomoc KPI | OK – popover na każdej stronie |
| Brak zbędnego podglądu SQLite | usunięty (niepotrzebny na etapie wizualizacji) |
| Korelacja na stronie wartości | OK – Pearson (bez zależności od scipy) |

## 8. Problemy / do poprawy przed finałem (ćw. 5)

- opcjonalnie: lepsze tooltipy na mapie, drill-down z rankingu do „Wartość za kg”
- publikacja na Streamlit Community Cloud (opcjonalnie)
- prezentacja + raport końcowy (ćw. 5)

## 9. Jak uruchomić dashboard

```bash
.\.venv\Scripts\python.exe -m streamlit run dashboard/app.py
```

Adres: `http://localhost:8501`
