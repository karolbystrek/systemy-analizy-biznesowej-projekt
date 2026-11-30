"""Generate static charts for the cw4 working report."""
from pathlib import Path
import sqlite3

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent / "img"
OUT.mkdir(exist_ok=True)
con = sqlite3.connect(ROOT / "data" / "coffee.db")
year_kpi = pd.read_sql("SELECT * FROM v_kpi_country_year", con)
country_kpi = pd.read_sql("SELECT * FROM v_kpi_country", con)
year_kpi = year_kpi[year_kpi["country"] != "United States of America"]
RECOMMENDED = ("Ethiopia", "Colombia", "Brazil")
COLORS = {"arabica": "#1565C0", "robusta": "#EF6C00", "wolumen": "#6D4C41", "wartość": "#8D6E63"}

# 1. Top 10 2023
ydf = year_kpi[year_kpi["year"] == 2023]
top = ydf.nlargest(10, "k1_export_t").sort_values("k1_export_t")
fig = px.bar(
    top,
    x="k1_export_t",
    y="country",
    orientation="h",
    color="species",
    color_discrete_map=COLORS,
    title="Top 10 eksporterów zielonej kawy (2023)",
    labels={"k1_export_t": "Eksport [t]", "country": "", "species": "gatunek"},
)
fig.update_layout(height=420, margin=dict(l=10, r=10, t=50, b=10), showlegend=True)
fig.write_image(OUT / "01_ranking.png", scale=2)

# 2. Trend
trend = year_kpi.groupby("year", as_index=False).agg(k1=("k1_export_t", "sum"), k2=("k2_export_value_usd_2023", "sum"))
fig = make_subplots(specs=[[{"secondary_y": True}]])
fig.add_trace(go.Scatter(x=trend["year"], y=trend["k1"], name="K1 [t]", line=dict(color=COLORS["wolumen"])), secondary_y=False)
fig.add_trace(go.Scatter(x=trend["year"], y=trend["k2"], name="K2 stałe [USD]", line=dict(color=COLORS["wartość"], dash="dot")), secondary_y=True)
fig.update_layout(title="Trend wolumenu i wartości (ceny stałe 2023)", height=360, margin=dict(l=10, r=10, t=50, b=10))
fig.write_image(OUT / "02_trend.png", scale=2)

# 3. Scatter harvest vs export (oś ±80%, jak w dashboardzie)
AXIS = 80
big = set(
    country_kpi.loc[country_kpi["mean_export_t"] >= 1000, "iso3"]
)
pts = year_kpi.dropna(subset=["production_yoy_pct", "k4_export_t_yoy_pct"])
pts = pts[pts["iso3"].isin(big)]
pts = pts[pts["production_yoy_pct"].between(-AXIS, AXIS) & pts["k4_export_t_yoy_pct"].between(-AXIS, AXIS)]
fig = go.Figure()
fig.add_hline(y=0, line_color="#BDBDBD")
fig.add_vline(x=0, line_color="#BDBDBD")
fig.add_vline(x=-10, line_dash="dot", line_color="#EF9A9A")
fig.add_shape(type="rect", x0=-AXIS, x1=-10, y0=-AXIS, y1=0, fillcolor="rgba(198,40,40,0.06)", line_width=0, layer="below")
fig.add_shape(type="rect", x0=-AXIS, x1=-10, y0=0, y1=AXIS, fillcolor="rgba(46,125,50,0.06)", line_width=0, layer="below")
fig.add_trace(go.Scatter(x=pts["production_yoy_pct"], y=pts["k4_export_t_yoy_pct"], mode="markers",
                         marker=dict(size=6, color="#A1887F", opacity=0.45), name="kraj–rok",
                         text=pts["country"] + " " + pts["year"].astype(str)))
fig.update_layout(
    title="Zbiory a eksport (H1, oś ±80%)",
    xaxis_title="Zmiana zbiorów r/r [%]",
    yaxis_title="Zmiana eksportu r/r [%]",
    xaxis=dict(range=[-AXIS, AXIS]),
    yaxis=dict(range=[-AXIS, AXIS]),
    height=420,
    margin=dict(l=10, r=10, t=50, b=10),
)
fig.write_image(OUT / "03_scatter.png", scale=2)

# 4. K10 ranking highlight
rank = country_kpi[
    (country_kpi["country"] != "United States of America")
    & (country_kpi["mean_export_t"] >= 1000)
    & (country_kpi["weak_harvest_years"] >= 3)
].dropna(subset=["k10_export_resilience_pct"]).sort_values("k10_export_resilience_pct", ascending=False).head(12)
rank["kolor"] = rank["country"].apply(lambda c: "#2E7D32" if c in RECOMMENDED else "#6D4C41")
fig = px.bar(
    rank.sort_values("k10_export_resilience_pct"),
    x="k10_export_resilience_pct",
    y="country",
    orientation="h",
    title="K10 odporność eksportu (zielone = rekomendowane)",
    labels={"k10_export_resilience_pct": "K10 [%]", "country": ""},
)
fig.update_traces(marker_color=rank.sort_values("k10_export_resilience_pct")["kolor"])
fig.update_layout(height=420, margin=dict(l=10, r=10, t=50, b=10))
fig.write_image(OUT / "04_k10.png", scale=2)

# 5. Brazil unit value example
br = year_kpi[year_kpi["country"] == "Brazil"].sort_values("year")
fig = go.Figure()
fig.add_trace(go.Scatter(x=br["year"], y=br["k3_usd_per_kg"], name="K3 Brazylia", line=dict(color=COLORS["wolumen"])))
fig.add_trace(go.Scatter(x=br["year"], y=br["reference_usd_kg"], name="Cena arabiki", line=dict(color=COLORS["arabica"], dash="dash")))
fig.update_layout(title="Brazylia: wartość za kg vs cena światowa arabiki", yaxis_title="USD/kg",
                  height=360, margin=dict(l=10, r=10, t=50, b=10))
fig.write_image(OUT / "05_unit_value.png", scale=2)

print("charts:", sorted(p.name for p in OUT.glob("*.png")))
