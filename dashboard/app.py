"""Dashboard Streamlit – hurtownia zielonej kawy (ćw. 4)."""
from contextlib import closing
from pathlib import Path
import sqlite3

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

DB = Path(__file__).resolve().parents[1] / "data" / "coffee.db"
REGION_PL = {"Americas": "Ameryki", "Africa": "Afryka", "Asia": "Azja", "Oceania": "Oceania"}
REGION_EN = {v: k for k, v in REGION_PL.items()}
SPECIES_PL = {"arabica": "arabika", "robusta": "robusta"}
SPECIES_EN = {"arabika": "arabica", "robusta": "robusta"}
COLORS = {
    "wolumen": "#6D4C41",
    "wartość": "#8D6E63",
    "arabika": "#1565C0",
    "robusta": "#EF6C00",
    "wzrost": "#2E7D32",
    "spadek": "#C62828",
}
# Top eksporterzy z najlepszą odpornością (K10) – zgodne z raportem cw2.
RECOMMENDED = ("Ethiopia", "Colombia", "Brazil")
EXCLUDE_USA = "United States of America"
MIN_EXPORT_T = 1000

st.set_page_config(page_title="Kawa – nowi dostawcy", page_icon="☕", layout="wide")


@st.cache_data
def query(sql, params=None):
    with closing(sqlite3.connect(f"file:{DB.as_posix()}?mode=ro", uri=True)) as con:
        return pd.read_sql(sql, con, params=params)


@st.cache_data
def load_year_kpi():
    return query("SELECT * FROM v_kpi_country_year")


@st.cache_data
def load_country_kpi():
    return query("SELECT * FROM v_kpi_country")


def fmt_num(x, kind="plain"):
    if pd.isna(x):
        return "—"
    if kind == "t":
        if abs(x) >= 1_000_000:
            return f"{x / 1_000_000:.1f} mln t"
        if abs(x) >= 1000:
            return f"{x / 1000:.0f} tys. t"
        return f"{x:.0f} t"
    if kind == "usd":
        if abs(x) >= 1e9:
            return f"{x / 1e9:.1f} mld USD"
        if abs(x) >= 1e6:
            return f"{x / 1e6:.1f} mln USD"
        if abs(x) >= 1000:
            return f"{x / 1000:.0f} tys. USD"
        return f"{x:.0f} USD"
    if kind == "pct":
        return f"{x:+.1f}%"
    if kind == "usdkg":
        return f"{x:.2f} USD/kg"
    if kind == "r":
        return f"{x:.2f}"
    return f"{x:.1f}"


KPI_HELP = [
    ("K1 Wolumen eksportu", "Ile ton zielonej kawy kraj wyeksportował w danym roku."),
    ("K2 Wartość eksportu", "Za ile dolarów sprzedano ten eksport (łącznie)."),
    ("K3 Wartość za kg", "Średnia cena: wartość eksportu podzielona przez ilość (USD za kilogram)."),
    ("K4 Zmiana wolumenu", "O ile procent zmieniła się ilość eksportu względem poprzedniego roku."),
    ("K5 Zmiana wartości", "O ile procent zmieniła się wartość eksportu względem poprzedniego roku."),
    ("K6 Wartość za kg (ceny stałe)", "To samo co K3, ale bez wpływu inflacji (przeliczone na dolary z 2023 r.)."),
    ("K7 Pogoda a plon", "Jak mocno temperatura lub opady idą w parze z plonem w kraju (−1 do 1)."),
    ("K8 Pogoda w normie", "W jakim procencie lat pogoda była bliska typowej dla tego kraju."),
    ("K9 Odchylenie od normy", "Jak mocno temperatura/opady odbiegały od normy kraju."),
    ("K10 Odporność eksportu", "Jak zachowuje się eksport, gdy zbiory spadną o ponad 10% — główne kryterium wyboru dostawcy."),
    ("M1 Efekt ilości / ceny", "Czy zmiana wartości eksportu wynikła głównie z większej ilości, czy z wyższej ceny."),
]


def page_header(title, caption=None):
    left, right = st.columns([5, 1])
    with left:
        st.title(title)
        if caption:
            st.caption(caption)
    with right:
        st.write("")
        with st.popover("❓ Co oznaczają KPI?", use_container_width=True):
            st.markdown("**Wskaźniki w prostych słowach**")
            for name, text in KPI_HELP:
                st.markdown(f"**{name}** — {text}")


def insights_box(title, bullets):
    """Ramka z automatycznymi wnioskami (reaguje na filtry)."""
    st.subheader(title)
    if not bullets:
        st.info("Za mało danych przy obecnym filtrze, żeby wyciągnąć wnioski.")
        return
    for b in bullets:
        st.markdown(f"- {b}")


def filter_label():
    bits = [f"rok {year}", f"ceny {prices}"]
    if regions:
        bits.append("region: " + ", ".join(regions))
    if species_sel:
        bits.append("gatunek: " + ", ".join(species_sel))
    return " · ".join(bits)


def top_resilient(ck, n=3):
    """Top N krajów wg K10 w bieżącym filtrze (min. 3 słabe lata, sensowny eksport)."""
    rank = ck.dropna(subset=["k10_export_resilience_pct"]).copy()
    rank = rank[(rank["weak_harvest_years"] >= 3) & (rank["mean_export_t"] >= MIN_EXPORT_T)]
    return rank.sort_values(["k10_export_resilience_pct", "mean_export_t"], ascending=[False, False]).head(n)


def kpi_cards(cards, per_row=3):
    for i in range(0, len(cards), per_row):
        chunk = cards[i : i + per_row]
        cols = st.columns(len(chunk))
        for column, (label, value, note) in zip(cols, chunk):
            column.metric(label, value, help=note)


def apply_filters(df, regions_pl, species_pl, drop_usa=True):
    out = df.copy()
    if drop_usa:
        out = out[out["country"] != EXCLUDE_USA]
    if regions_pl:
        regions = [REGION_EN[r] for r in regions_pl]
        out = out[out["region"].isin(regions)]
    if species_pl:
        species = [SPECIES_EN[s] for s in species_pl]
        out = out[out["species"].isin(species)]
    return out


def value_col(prices_mode):
    return "k2_export_value_usd_2023" if prices_mode.startswith("stałe") else "k2_export_value_usd"


def yoy_value_col(prices_mode):
    return (
        "k5_export_value_usd_2023_yoy_pct"
        if prices_mode.startswith("stałe")
        else "k5_export_value_yoy_pct"
    )


def unit_col(prices_mode):
    return "k6_usd_2023_per_kg" if prices_mode.startswith("stałe") else "k3_usd_per_kg"


def ref_col(prices_mode):
    return "reference_usd_2023_kg" if prices_mode.startswith("stałe") else "reference_usd_kg"


countries = query("SELECT iso3, country, region, species FROM dim_country ORDER BY country")
years = query("SELECT year FROM dim_year")["year"]
year_kpi = load_year_kpi()
country_kpi = load_country_kpi()

with st.sidebar:
    st.header("Filtry")
    year = st.slider("Rok", int(years.min()), int(years.max()), int(years.max()))
    regions = st.multiselect(
        "Region",
        [REGION_PL[r] for r in sorted(countries["region"].unique())],
        placeholder="wszystkie",
    )
    species_sel = st.multiselect("Gatunek", ["arabika", "robusta"], placeholder="wszystkie")
    country = st.selectbox(
        "Kraj (strona 3)",
        countries["country"],
        index=int(countries["country"].eq("Brazil").idxmax()),
    )
    prices = st.radio("Ceny", ["bieżące", "stałe z 2023 r."], horizontal=True)
    st.divider()
    st.markdown("**Rekomendacje**")
    st.caption("Top 3 wg K10 liczy się dynamicznie na stronie „Odporność dostaw” (wg filtrów).")
    st.caption("Bazowo w projekcie: " + ", ".join(RECOMMENDED) + ".")
    st.divider()
    st.caption("Kolorystyka")
    st.markdown(
        " ".join(
            f'<span style="background:{c};color:white;padding:2px 6px;border-radius:4px;'
            f'font-size:0.8em">{n}</span>'
            for n, c in COLORS.items()
        ),
        unsafe_allow_html=True,
    )
    st.caption(f"Źródła: FAOSTAT, Bank Światowy, ICO. Baza: {DB.name}")


def market_overview():
    page_header(
        "Przegląd rynku zielonej kawy",
        f"Pytanie klienta 1: gdzie szukać dodatkowych dostawców? Rok {year}, ceny {prices}.",
    )

    filtered = apply_filters(year_kpi, regions, species_sel)
    ydf = filtered[filtered["year"] == year]
    vcol = value_col(prices)

    total_k1 = ydf["k1_export_t"].sum()
    total_k2 = ydf[vcol].sum()
    w = ydf["k1_export_t"].fillna(0)
    avg_k3 = (ydf["k3_usd_per_kg"] * w).sum() / w.sum() if w.sum() else float("nan")
    avg_k6 = (ydf["k6_usd_2023_per_kg"] * w).sum() / w.sum() if w.sum() else float("nan")
    # r/r na sumach filtrów
    prev = filtered[filtered["year"] == year - 1]
    k4 = 100 * (total_k1 / prev["k1_export_t"].sum() - 1) if not prev.empty and prev["k1_export_t"].sum() else float("nan")
    prev_v = prev[vcol].sum() if not prev.empty else float("nan")
    k5 = 100 * (total_k2 / prev_v - 1) if prev_v else float("nan")

    kpi_cards(
        [
            ("K1 Wolumen", fmt_num(total_k1, "t"), "suma eksportu w filtrze, t"),
            ("K2 Wartość", fmt_num(total_k2, "usd"), f"suma wartości, ceny {prices}"),
            ("K3 USD/kg", fmt_num(avg_k3, "usdkg"), "średnia ważona wolumenem"),
            ("K4 Wolumen r/r", fmt_num(k4, "pct"), "zmiana sumy K1 vs rok wcześniej"),
            ("K5 Wartość r/r", fmt_num(k5, "pct"), "zmiana sumy K2 vs rok wcześniej"),
            ("K6 USD/kg realnie", fmt_num(avg_k6, "usdkg"), "średnia ważona, USD z 2023 r."),
        ]
    )

    map_df = ydf.dropna(subset=["k1_export_t"]).copy()
    map_df["gatunek"] = map_df["species"].map(SPECIES_PL).fillna("brak")
    map_df["eksport_tys_t"] = map_df["k1_export_t"] / 1000

    left, right = st.columns([2, 1])
    with left:
        if map_df.empty:
            st.info("Brak danych dla wybranych filtrów.")
        else:
            fig = px.scatter_geo(
                map_df,
                locations="iso3",
                size="k1_export_t",
                color="gatunek",
                hover_name="country",
                hover_data={
                    "k1_export_t": ":.0f",
                    "k2_export_value_usd": ":.0f",
                    "k3_usd_per_kg": ":.2f",
                    "iso3": False,
                    "gatunek": True,
                },
                color_discrete_map={"arabika": COLORS["arabika"], "robusta": COLORS["robusta"], "brak": "#9E9E9E"},
                size_max=48,
                projection="natural earth",
                title=f"Eksport zielonej kawy {year} (wielkość = K1)",
            )
            fig.update_layout(margin=dict(l=0, r=0, t=40, b=0), height=420, legend_title_text="Gatunek")
            st.plotly_chart(fig, use_container_width=True)
            st.caption("Co widać: koncentracja rynku w Ameryce Łacińskiej i Azji. Hurtownia powinna szukać dostawców poza top 3, ale z sensownym wolumenem.")

    with right:
        top = ydf.nlargest(10, "k1_export_t")[["country", "k1_export_t", "species"]].copy()
        if top.empty:
            st.info("Brak rankingu.")
        else:
            top["udział_%"] = 100 * top["k1_export_t"] / total_k1 if total_k1 else 0
            top = top.sort_values("k1_export_t")
            fig = px.bar(
                top,
                x="k1_export_t",
                y="country",
                orientation="h",
                color="species",
                color_discrete_map={"arabica": COLORS["arabika"], "robusta": COLORS["robusta"]},
                title="Top 10 eksporterów",
                labels={"k1_export_t": "Eksport [t]", "country": "", "species": "gatunek"},
            )
            fig.update_layout(margin=dict(l=0, r=10, t=40, b=0), height=420, showlegend=False)
            st.plotly_chart(fig, use_container_width=True)

    # Trend 2000–2023
    trend = (
        filtered.groupby("year", as_index=False)
        .agg(k1=("k1_export_t", "sum"), k2=(vcol, "sum"))
        .sort_values("year")
    )
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(
        go.Scatter(x=trend["year"], y=trend["k1"], name="K1 wolumen [t]", line=dict(color=COLORS["wolumen"])),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(x=trend["year"], y=trend["k2"], name="K2 wartość [USD]", line=dict(color=COLORS["wartość"], dash="dot")),
        secondary_y=True,
    )
    fig.add_vline(x=year, line_dash="dash", line_color="#BDBDBD")
    fig.update_layout(title="Trend 2000–2023", height=280, margin=dict(l=0, r=0, t=40, b=0), legend=dict(orientation="h"))
    fig.update_yaxes(title_text="t", secondary_y=False)
    fig.update_yaxes(title_text="USD", secondary_y=True)
    st.plotly_chart(fig, use_container_width=True)
    st.caption("Filtr roku zaznaczony pionową linią.")

    bullets = []
    if ydf.empty or not total_k1:
        insights_box(f"Wnioski ({filter_label()})", [])
    else:
        top3 = ydf.nlargest(3, "k1_export_t")
        share3 = 100 * top3["k1_export_t"].sum() / total_k1
        names = ", ".join(top3["country"].tolist())
        bullets.append(
            f"**Koncentracja:** 3 największe kraje ({names}) dają **{share3:.0f}%** eksportu w filtrze."
        )
        if pd.notna(k4) and pd.notna(k5):
            if k4 < 0 and k5 < 0:
                bullets.append(
                    f"**Rok {year}:** wolumen **{fmt_num(k4, 'pct')}** i wartość **{fmt_num(k5, 'pct')}** "
                    f"względem {year - 1} — rynek w filtrze się kurczy."
                )
            elif k4 < 0 <= k5:
                bullets.append(
                    f"**Rok {year}:** mniej towaru (**{fmt_num(k4, 'pct')}**), ale wyższa wartość (**{fmt_num(k5, 'pct')}**) "
                    "— ceny rekompensują spadek ilości."
                )
            elif k5 < 0 <= k4:
                bullets.append(
                    f"**Rok {year}:** więcej towaru (**{fmt_num(k4, 'pct')}**), ale niższa wartość (**{fmt_num(k5, 'pct')}**) "
                    "— ceny ciągną wynik w dół."
                )
            else:
                bullets.append(
                    f"**Rok {year}:** wolumen **{fmt_num(k4, 'pct')}** i wartość **{fmt_num(k5, 'pct')}** "
                    f"względem {year - 1}."
                )
        if len(trend) >= 2:
            k1_0, k1_1 = trend["k1"].iloc[0], trend["k1"].iloc[-1]
            k2_0, k2_1 = trend["k2"].iloc[0], trend["k2"].iloc[-1]
            if k1_0 and k2_0:
                g1 = 100 * (k1_1 / k1_0 - 1)
                g2 = 100 * (k2_1 / k2_0 - 1)
                bullets.append(
                    f"**Trend {int(trend['year'].iloc[0])}–{int(trend['year'].iloc[-1])}:** ilość **{fmt_num(g1, 'pct')}**, "
                    f"wartość **{fmt_num(g2, 'pct')}** — "
                    + ("wartość rośnie wyraźnie szybciej niż ilość (ceny / inflacja)." if g2 > g1 + 5
                       else "ilość i wartość rosną podobnym tempem." if abs(g2 - g1) <= 5
                       else "ilość rośnie szybciej niż wartość.")
                )
        mid = ydf[(ydf["k1_export_t"] >= MIN_EXPORT_T) & (~ydf["country"].isin(top3["country"]))]
        mid = mid.nlargest(3, "k1_export_t")
        if not mid.empty:
            bullets.append(
                "**Średni eksporterzy do rozważenia (poza top 3):** "
                + ", ".join(f"{r.country} ({fmt_num(r.k1_export_t, 't')})" for r in mid.itertuples())
                + "."
            )
        insights_box(f"Automatyczne wnioski ({filter_label()})", bullets)


def supply_resilience():
    page_header(
        "Odporność dostaw",
        "Pytanie klienta 2: które kraje utrzymywały eksport mimo słabszych zbiorów "
        "(spadek zbiorów o ponad 10% r/r)?",
    )

    lag = st.radio("Zmiana eksportu", ["w tym samym roku", "rok później"], horizontal=True, key="lag")
    ck = apply_filters(country_kpi, regions, species_sel)
    ck = ck[ck["mean_export_t"] >= MIN_EXPORT_T]

    k10_med = ck["k10_export_resilience_pct"].median()
    weak_med = ck["weak_harvest_years"].median()
    k8_med = ck["k8_weather_in_norm_pct"].median()
    k9_med = ck["k9_temperature_anomaly_rms_c"].median()
    k7_med = ck["k7_yield_temperature_r"].median()

    kpi_cards(
        [
            ("K10 (mediana)", fmt_num(k10_med, "pct"), "mediana odporności w filtrze"),
            ("Słabsze lata", fmt_num(weak_med, "plain"), "mediana liczby lat ze spadkiem zbiorów > 10%"),
            ("K8 Pogoda w normie", fmt_num(k8_med, "plain") + "%" if pd.notna(k8_med) else "—", "% lat w normie kraju"),
            ("K9 ΔT RMS", fmt_num(k9_med, "plain") + " °C" if pd.notna(k9_med) else "—", "odchylenie temperatury od normy"),
            ("K7 T–plon", fmt_num(k7_med, "r"), "mediana korelacji temperatura–plon"),
        ]
    )

    ydf = apply_filters(year_kpi, regions, species_sel)
    ydf = ydf[ydf["country"] != EXCLUDE_USA]
    # Bez bardzo małych eksporterów — przy eksporcie bliskim zeru % r/r skacze w tysiące i psuje skalę.
    big = country_kpi.loc[country_kpi["mean_export_t"] >= MIN_EXPORT_T, "iso3"]
    ydf = ydf[ydf["iso3"].isin(big)]
    pts = ydf.dropna(subset=["production_yoy_pct"]).copy()
    if lag == "rok później":
        # K4 z roku t+1 przy spadku zbiorów w roku t
        shift = ydf[["iso3", "year", "k4_export_t_yoy_pct"]].copy()
        shift["year"] = shift["year"] - 1
        shift = shift.rename(columns={"k4_export_t_yoy_pct": "k4_plot"})
        pts = pts.merge(shift, on=["iso3", "year"], how="left")
    else:
        pts["k4_plot"] = pts["k4_export_t_yoy_pct"]
    pts = pts.dropna(subset=["k4_plot"])
    pts["wybrany"] = pts["country"].eq(country)
    # Oś ±80%: typowe wahania; skrajne % (np. odbicie z prawie zera) chowamy z wykresu.
    AXIS = 80
    visible = pts[
        pts["production_yoy_pct"].between(-AXIS, AXIS) & pts["k4_plot"].between(-AXIS, AXIS)
    ]
    n_hidden = len(pts) - len(visible)

    left, right = st.columns([1, 1])
    with left:
        if visible.empty:
            st.info("Brak punktów do wykresu w zakresie ±80%.")
        else:
            fig = go.Figure()
            fig.add_hline(y=0, line_color="#BDBDBD")
            fig.add_vline(x=0, line_color="#BDBDBD")
            fig.add_vline(x=-10, line_dash="dot", line_color="#EF9A9A")
            # ćwiartki: słabe zbiory + spadek eksportu (interesujące dla hurtowni)
            fig.add_shape(
                type="rect", x0=-AXIS, x1=-10, y0=-AXIS, y1=0,
                fillcolor="rgba(198,40,40,0.06)", line_width=0, layer="below",
            )
            fig.add_shape(
                type="rect", x0=-AXIS, x1=-10, y0=0, y1=AXIS,
                fillcolor="rgba(46,125,50,0.06)", line_width=0, layer="below",
            )
            other = visible[~visible["wybrany"]]
            fig.add_trace(
                go.Scatter(
                    x=other["production_yoy_pct"],
                    y=other["k4_plot"],
                    mode="markers",
                    name="inne kraje",
                    marker=dict(size=7, color="#A1887F", opacity=0.45),
                    text=other["country"] + " " + other["year"].astype(str),
                    hovertemplate="%{text}<br>zbiory %{x:.1f}%<br>eksport %{y:.1f}%<extra></extra>",
                )
            )
            sel = visible[visible["wybrany"]]
            if not sel.empty:
                fig.add_trace(
                    go.Scatter(
                        x=sel["production_yoy_pct"],
                        y=sel["k4_plot"],
                        mode="markers",
                        name=country,
                        marker=dict(size=11, color=COLORS["wolumen"], line=dict(width=1, color="white")),
                        text=sel["year"].astype(str),
                        hovertemplate=f"{country} %{{text}}<br>zbiory %{{x:.1f}}%<br>eksport %{{y:.1f}}%<extra></extra>",
                    )
                )
            fig.update_layout(
                title="Zbiory a eksport (punkt = kraj–rok)",
                xaxis_title="Zmiana zbiorów r/r [%]",
                yaxis_title="Zmiana eksportu r/r [%]",
                xaxis=dict(range=[-AXIS, AXIS], zeroline=False),
                yaxis=dict(range=[-AXIS, AXIS], zeroline=False, scaleanchor="x", scaleratio=1),
                height=480,
                margin=dict(l=0, r=0, t=40, b=0),
            )
            st.plotly_chart(fig, use_container_width=True)
            st.markdown(
                f"""
**Jak czytać ten wykres**

- Każda kropka = **jeden kraj w jednym roku**.
- **W lewo** od 0 = zbiory spadły; **w prawo** = zbiory wzrosły.
- **W dół** od 0 = eksport spadł; **w górę** = eksport wzrósł.
- Czerwona linia przy **−10%** = próg „słabszych zbiorów”.
- **Czerwone tło** (lewo-dół): słabe zbiory **i** spadek eksportu — dostawca zawodny w trudnym roku.
- **Zielone tło** (lewo-góra): słabe zbiory, a eksport **utrzymany lub wyższy** — to szukamy (odporność, K10).
- Oś ograniczona do **±80%**, żeby było widać typowe lata
  {f"(ukryto {n_hidden} skrajnych punktów z ogromnym % — zwykle mała baza rok wcześniej)." if n_hidden else "."}
"""
            )

    picks = top_resilient(ck, 3)
    pick_names = set(picks["country"])

    with right:
        rank = ck.dropna(subset=["k10_export_resilience_pct"]).copy()
        rank = rank[rank["weak_harvest_years"] >= 3].sort_values("k10_export_resilience_pct", ascending=False)
        rank["rekomendowany"] = rank["country"].isin(pick_names)
        show = rank.head(20).copy()
        show["Gatunek"] = show["species"].map(SPECIES_PL)
        show["Śr. eksport [t]"] = show["mean_export_t"].round(0)
        show["K10 [%]"] = show["k10_export_resilience_pct"].round(1)
        show["Słabe lata"] = show["weak_harvest_years"].astype(int)
        show["K8 [%]"] = show["k8_weather_in_norm_pct"].round(0)
        show["K9 °C"] = show["k9_temperature_anomaly_rms_c"].round(2)
        show["K7 r"] = show["k7_yield_temperature_r"].round(2)
        show["Rec."] = show["rekomendowany"]
        show = show[["country", "Gatunek", "Śr. eksport [t]", "K10 [%]", "Słabe lata", "K8 [%]", "K9 °C", "K7 r", "Rec."]]
        show = show.rename(columns={"country": "Kraj"})
        st.markdown("**Ranking dostawców** (K10, min. 3 słabe lata, eksport ≥ 1 tys. t/rok)")
        st.caption("Kolumna Rec. = kraj w top 3 odporności przy **obecnym filtrze**.")
        st.dataframe(show, hide_index=True, height=440, width="stretch")

    st.subheader(f"3 rekomendowane kraje (filtr: {filter_label()})")
    if picks.empty:
        st.info("Przy tym filtrze nie ma krajów z ≥ 3 słabymi latami i eksportem ≥ 1 tys. t/rok.")
    else:
        cols = st.columns(len(picks))
        for col, row in zip(cols, picks.itertuples()):
            with col:
                st.markdown(f"**{row.country}** ({SPECIES_PL.get(row.species, '?')})")
                st.write(
                    f"K10: **{fmt_num(row.k10_export_resilience_pct, 'pct')}** · "
                    f"śr. eksport: {fmt_num(row.mean_export_t, 't')} · "
                    f"słabe lata: {int(row.weak_harvest_years)}"
                )
        bullets = [
            "Kryterium: najlepsze **K10** w filtrze, przy ≥ 3 latach słabych zbiorów i średnim eksporcie ≥ 1 tys. t/rok.",
            f"Mediana K10 w filtrze: **{fmt_num(k10_med, 'pct')}** — "
            + ("wybrane kraje są wyraźnie odporniejsze niż typowy kraj w filtrze."
               if picks["k10_export_resilience_pct"].iloc[0] > (k10_med if pd.notna(k10_med) else -999)
               else "różnice w filtrze są niewielkie."),
        ]
        if set(picks["country"]) != set(RECOMMENDED):
            bullets.append(
                f"Na całym rynku (bez wąskiego filtra) w raporcie wskazywaliśmy: "
                + ", ".join(RECOMMENDED) + "."
            )
        insights_box("Dlaczego właśnie te kraje", bullets)


def unit_value():
    row_meta = countries.loc[countries["country"].eq(country)].iloc[0]
    species = row_meta["species"]
    page_header(
        f"Wartość za kg – {country}",
        f"Pytanie klienta 3: jak zmieniała się wartość eksportu za kilogram? "
        f"Gatunek: {SPECIES_PL.get(species, 'brak danych')}, ceny {prices}.",
    )

    cdf = year_kpi[year_kpi["country"] == country].sort_values("year")
    yrow = cdf[cdf["year"] == year]
    ucol = unit_col(prices)
    rcol = ref_col(prices)
    ycol = yoy_value_col(prices)

    if yrow.empty:
        st.warning("Brak danych dla wybranego kraju/roku.")
        return
    r = yrow.iloc[0]
    ratio = 100 * r[ucol] / r[rcol] if pd.notna(r[ucol]) and pd.notna(r[rcol]) and r[rcol] else float("nan")

    kpi_cards(
        [
            ("K3 USD/kg", fmt_num(r["k3_usd_per_kg"], "usdkg"), "wartość za kg, ceny bieżące"),
            ("K6 USD/kg realnie", fmt_num(r["k6_usd_2023_per_kg"], "usdkg"), "USD z 2023 r."),
            ("Cena światowa", fmt_num(r[rcol], "usdkg"), f"Pink Sheet, {prices}"),
            ("K3 / cena", fmt_num(ratio, "plain") + "%" if pd.notna(ratio) else "—", "udział ceny krajowej w światowej"),
            ("K5 Wartość r/r", fmt_num(r[ycol], "pct"), f"zmiana wartości, ceny {prices}"),
        ]
    )

    weak_years = set(cdf.loc[cdf["production_yoy_pct"] < -10, "year"])
    fig = go.Figure()
    for yr in weak_years:
        fig.add_vrect(x0=yr - 0.5, x1=yr + 0.5, fillcolor="#FFECB3", opacity=0.35, line_width=0)
    fig.add_trace(
        go.Scatter(
            x=cdf["year"],
            y=cdf[ucol],
            name="Wartość za kg (kraj)",
            line=dict(color=COLORS["wolumen"], width=2.5),
        )
    )
    sp_color = COLORS.get(species, COLORS["arabika"]) if species else COLORS["arabika"]
    fig.add_trace(
        go.Scatter(
            x=cdf["year"],
            y=cdf[rcol],
            name="Cena światowa gatunku",
            line=dict(color=sp_color, width=2, dash="dash"),
        )
    )
    fig.update_layout(
        title="Wartość za kg na tle ceny światowej",
        yaxis_title="USD/kg",
        height=340,
        margin=dict(l=0, r=0, t=40, b=0),
        legend=dict(orientation="h"),
    )
    st.plotly_chart(fig, use_container_width=True)
    st.caption("Żółte pasy = lata ze spadkiem zbiorów > 10%. Wartość za kg zwykle podąża za ceną światową.")

    m1 = cdf.dropna(subset=["value_change_volume_effect_usd", "value_change_price_effect_usd"]).copy()
    if m1.empty:
        st.info("Brak danych M1 (potrzebne dwa kolejne lata).")
    else:
        fig = go.Figure()
        fig.add_trace(
            go.Bar(
                x=m1["year"],
                y=m1["value_change_volume_effect_usd"],
                name="Efekt ilości",
                marker_color=[COLORS["wzrost"] if v >= 0 else COLORS["spadek"] for v in m1["value_change_volume_effect_usd"]],
                opacity=0.85,
            )
        )
        fig.add_trace(
            go.Bar(
                x=m1["year"],
                y=m1["value_change_price_effect_usd"],
                name="Efekt ceny",
                marker_color=[COLORS["wzrost"] if v >= 0 else COLORS["spadek"] for v in m1["value_change_price_effect_usd"]],
                opacity=0.55,
            )
        )
        delta = m1["value_change_volume_effect_usd"] + m1["value_change_price_effect_usd"]
        fig.add_trace(
            go.Scatter(
                x=m1["year"],
                y=delta,
                name="Zmiana K2",
                mode="markers+lines",
                marker=dict(color="#212121", size=7),
                line=dict(color="#212121", width=1),
            )
        )
        fig.update_layout(
            barmode="relative",
            title="Skąd zmiana wartości eksportu (M1)",
            yaxis_title="USD",
            height=320,
            margin=dict(l=0, r=0, t=40, b=0),
            legend=dict(orientation="h"),
        )
        st.plotly_chart(fig, use_container_width=True)
        st.caption("Słupki: efekt ilości i efekt ceny (sumują się do zmiany K2). Zielony = wzrost, czerwony = spadek.")

    bullets = []
    if pd.notna(ratio):
        if ratio >= 110:
            bullets.append(
                f"W **{year}** kraj sprzedaje **drożej** niż cena światowa gatunku "
                f"({fmt_num(ratio, 'plain')}% ceny) — segment premium / niszowy."
            )
        elif ratio <= 80:
            bullets.append(
                f"W **{year}** kraj sprzedaje **taniej** niż cena światowa "
                f"({fmt_num(ratio, 'plain')}% ceny) — warto sprawdzić jakość danych lub pozycję negocjacyjną."
            )
        else:
            bullets.append(
                f"W **{year}** wartość za kg jest **blisko** ceny światowej ({fmt_num(ratio, 'plain')}% ceny)."
            )
    pair = cdf.dropna(subset=[ucol, rcol])
    if len(pair) >= 5:
        corr = pair[ucol].corr(pair[rcol])  # Pearson — bez scipy
        if pd.notna(corr):
            bullets.append(
                f"W latach 2000–2023 wartość za kg **{'mocno' if corr >= 0.8 else 'umiarkowanie' if corr >= 0.5 else 'słabo'}** "
                f"podąża za ceną światową (korelacja **{corr:.2f}**)."
            )
    if not m1.empty:
        vol = m1["value_change_volume_effect_usd"].abs().sum()
        pri = m1["value_change_price_effect_usd"].abs().sum()
        if vol + pri > 0:
            share_p = 100 * pri / (vol + pri)
            bullets.append(
                f"Zmiany wartości eksportu wynikają głównie z **{'ceny' if share_p >= 55 else 'ilości' if share_p <= 45 else 'ceny i ilości po równo'}** "
                f"(udział efektu ceny w |M1|: **{share_p:.0f}%**)."
            )
        y_m1 = m1[m1["year"] == year]
        if not y_m1.empty:
            vv = y_m1["value_change_volume_effect_usd"].iloc[0]
            pp = y_m1["value_change_price_effect_usd"].iloc[0]
            bullets.append(
                f"W **{year}**: efekt ilości **{fmt_num(vv, 'usd')}**, efekt ceny **{fmt_num(pp, 'usd')}**."
            )
    n_weak = int((cdf["production_yoy_pct"] < -10).sum())
    bullets.append(
        f"Lata ze spadkiem zbiorów > 10%: **{n_weak}** "
        f"(zaznaczone żółtym na wykresie) — sprawdź, czy wtedy spada też eksport (strona Odporność)."
    )
    insights_box(f"Automatyczne wnioski — {country} ({filter_label()})", bullets)


st.navigation(
    [
        st.Page(market_overview, title="Przegląd rynku", icon="🌍", url_path="przeglad", default=True),
        st.Page(supply_resilience, title="Odporność dostaw", icon="🛡️", url_path="odpornosc"),
        st.Page(unit_value, title="Wartość za kg", icon="💲", url_path="wartosc"),
    ]
).run()
