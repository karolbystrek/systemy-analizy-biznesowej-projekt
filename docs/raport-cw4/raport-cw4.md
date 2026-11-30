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
| Przegląd rynku | Gdzie szukać dostawców? | K1–K6, mapa bąbelkowa, ranking top 10, trend 2000–2023 |
| Odporność dostaw | Które kraje trzymają eksport przy słabych zbiorach? | K10/K7–K9, scatter zbiory–eksport, ranking K10, 3 rekomendacje |
| Wartość za kg | Jak zmieniała się wartość za kg? | K3/K6 vs cena światowa, rozkład M1 (ilość vs cena) |

Filtry wspólne: rok, region, gatunek, kraj, ceny bieżące / stałe z 2023 r.

## 3. Wizualizacje (roli i interpretacja)

### 3.1 Ranking eksporterów (porównanie)

![Ranking top 10](img/01_ranking.png)

**Co widać:** Brazylia i Wietnam dominują wolumen; rynek jest skoncentrowany.  
**Dla hurtowni:** top 3 to duża skala, ale warto patrzeć też na średnich eksporterów z lepszą odpornością dostaw.

### 3.2 Trend wolumenu i wartości

![Trend](img/02_trend.png)

**Co widać:** wartość w cenach stałych rośnie szybciej niż ilość.  
**Wniosek:** zmiany K2 wynikają mocno z cen (i inflacji), nie tylko z wolumenu — stąd KPI K6 i przełącznik cen.

### 3.3 Zbiory a eksport (scatter)

![Scatter](img/03_scatter.png)

**Co widać:** przy spadku zbiorów > 10% eksport zwykle też spada (H1 potwierdzona w EDA).  
**Wniosek:** sam duży eksport nie wystarczy — potrzebny jest wskaźnik odporności K10.

### 3.4 Ranking K10

![K10](img/04_k10.png)

**Co widać:** wśród krajów z ≥ 3 słabymi latami i eksportem ≥ 1 tys. t/rok najlepszą odporność mają m.in. Nikaragua, Burundi, Etiopia; wśród dużych graczy wyróżniają się Etiopia, Kolumbia i Brazylia.  
**Rekomendacja:** do poszukiwań dostawców wybieramy trzech dużych eksporterów z najlepszym K10 (patrz rozdz. 5).

### 3.5 Wartość za kg vs cena światowa (przykład: Brazylia)

![Unit value](img/05_unit_value.png)

**Co widać:** K3 kraju podąża za ceną światową gatunku.  
**Wniosek:** dashboard pozwala sprawdzić, czy dany kraj sprzedaje drożej/taniej od rynku (negocjacje).

## 4. Pytania, na które odpowiada dashboard

1. Które kraje i regiony mają największy eksport w wybranym roku?
2. Jak zmieniały się wolumen i wartość w latach 2000–2023?
3. Które kraje utrzymują eksport mimo spadku zbiorów o ponad 10%?
4. Jak wygląda odporność (K10) względem wielkości eksportu?
5. Czy wartość za kg kraju podąża za ceną światową arabiki/robusy?
6. Czy zmiana wartości eksportu wynika głównie z ilości, czy z ceny (M1)?

## 5. Obserwacje, wnioski, rekomendacje

### Obserwacje

1. W 2023 r. łączny eksport w modelu to ok. **6,7 mln t** / **23 mld USD** (bez USA).
2. Rynek jest skoncentrowany; top eksporterzy to m.in. Brazylia, Wietnam, Kolumbia.
3. Przy słabych zbiorach eksport zwykle spada — mediana K10 w filtrze jest ujemna.
4. Etiopia ma dodatnie K10 (**+7,5%**); Kolumbia ≈ **−1%**, Brazylia ≈ **−3,8%** przy bardzo dużym wolumenie.

### Interpretacja biznesowa

Hurtownia kupująca z 1–2 krajów powinna mieć listę zapasowych dostawców o **wystarczającej skali** i **nie spadającym gwałtownie eksporcie** w latach słabych zbiorów. Pogoda krajowa (K7–K9) jest tylko tłem — nie decyduje o wyborze.

### Rekomendacja – 3 kraje

| Kraj | Gatunek | Śr. eksport | K10 | Uzasadnienie |
|---|---|---|---|---|
| **Ethiopia** | arabika | ~187 tys. t | **+7,5%** | Duży eksporter; w słabych latach eksport nawet rośnie |
| **Colombia** | arabika | ~597 tys. t | **−1,0%** | Bardzo duża skala; eksport prawie stabilny przy słabych zbiorach |
| **Brazil** | arabika | ~1,7 mln t | **−3,8%** | Największy eksporter; spadek łagodny vs Wietnam/Peru |

Kryterium: wśród dużych eksporterów (≥ 3 słabe lata, sensowny wolumen) najlepsza odporność K10 — zgodnie z celem SMART projektu.

## 6. Mini test UX (roboczy)

| Test | Wynik |
|---|---|
| Uruchomienie lokalne Streamlit | OK (`streamlit run dashboard/app.py`) |
| Karty KPI z liczbami | OK (m.in. 6,7 mln t / 23,1 mld USD w 2023) |
| Filtry rok / region / gatunek / ceny | OK – przeliczają KPI i wykresy |
| 3 strony nawigacji | OK |
| Zgodność rekomendacji z widokiem SQL `v_kpi_country` | OK |

## 7. Problemy / do poprawy przed finałem (ćw. 5)

- dopracować etykiety i tooltipy na mapie
- ewentualnie dodać drill-down z rankingu do strony „Wartość za kg”
- screeny całego UI Streamlit do prezentacji (poza wykresami w tym PDF)
- publikacja na Streamlit Community Cloud (opcjonalnie)
- skrócić storytelling na slajdach prezentacji

## 8. Jak uruchomić dashboard

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
streamlit run dashboard/app.py
```

Adres: `http://localhost:8501`
