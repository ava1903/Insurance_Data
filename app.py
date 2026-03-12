import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

st.set_page_config(page_title="Insurance Bias Dashboard", layout="wide", page_icon="📊")

# ── Brand colours ──────────────────────────────────────────────
RED    = "#E8192C"
BLACK  = "#1A1A1A"
GREY   = "#F5F5F5"

st.markdown(f"""
<style>
  body, .stApp {{ background-color: white; }}
  h1, h2, h3 {{ color: {BLACK}; }}
  .metric-card {{
      background: {GREY}; border-left: 4px solid {RED};
      border-radius: 8px; padding: 16px; margin: 6px 0;
  }}
  .metric-card h4 {{ margin: 0; color: {BLACK}; font-size: 13px; }}
  .metric-card p  {{ margin: 4px 0 0; font-size: 22px; font-weight: 700; color: {RED}; }}
  .section-title {{
      background: {BLACK}; color: white;
      padding: 8px 16px; border-radius: 6px;
      font-weight: 700; margin: 20px 0 10px;
  }}
</style>
""", unsafe_allow_html=True)

# ── Load data ──────────────────────────────────────────────────
@st.cache_data
def load():
    df = pd.read_csv("Insurance.csv")
    df["SUM_ASSURED"]     = df["SUM_ASSURED"].astype(str).str.replace(",","").astype(float)
    df["PI_ANNUAL_INCOME"]= df["PI_ANNUAL_INCOME"].astype(str).str.replace(",","").astype(float)
    df["APPROVED"]        = df["POLICY_STATUS"].apply(lambda x: 1 if "Approved" in str(x) else 0)
    return df

df = load()

# ── Header ─────────────────────────────────────────────────────
st.markdown(f"<h1 style='color:{RED};'>📊 Insurance Policy — Bias Detection Dashboard</h1>", unsafe_allow_html=True)
st.markdown("Analysing approval patterns across gender, region, medical type, age and income.")
st.divider()

# ── Sidebar filters ────────────────────────────────────────────
st.sidebar.header("🔧 Filters")
gender  = st.sidebar.multiselect("Gender",       df["PI_GENDER"].unique(),      default=list(df["PI_GENDER"].unique()))
med     = st.sidebar.multiselect("Medical Type", df["MEDICAL_NONMED"].unique(), default=list(df["MEDICAL_NONMED"].unique()))
payment = st.sidebar.multiselect("Payment Mode", df["PAYMENT_MODE"].unique(),   default=list(df["PAYMENT_MODE"].unique()))

fdf = df[df["PI_GENDER"].isin(gender) & df["MEDICAL_NONMED"].isin(med) & df["PAYMENT_MODE"].isin(payment)]

# ── KPI row ────────────────────────────────────────────────────
total     = len(fdf)
approved  = fdf["APPROVED"].sum()
repudiate = total - approved
rate      = round(approved / total * 100, 1) if total else 0

c1, c2, c3, c4 = st.columns(4)
for col, label, val in zip(
    [c1, c2, c3, c4],
    ["Total Policies", "Approved", "Repudiated", "Approval Rate"],
    [total, approved, repudiate, f"{rate}%"]
):
    col.markdown(f"""
    <div class='metric-card'>
      <h4>{label}</h4><p>{val}</p>
    </div>""", unsafe_allow_html=True)

st.divider()

# ════════════════════════════════════════════════════════════════
# 1. GENDER BIAS
# ════════════════════════════════════════════════════════════════
st.markdown("<div class='section-title'>👤 1. Gender Bias</div>", unsafe_allow_html=True)

g1, g2 = st.columns(2)

gender_df = fdf.groupby("PI_GENDER")["APPROVED"].agg(["sum","count"]).reset_index()
gender_df.columns = ["Gender","Approved","Total"]
gender_df["Repudiated"]    = gender_df["Total"] - gender_df["Approved"]
gender_df["Approval Rate"] = (gender_df["Approved"] / gender_df["Total"] * 100).round(1)

with g1:
    fig = px.bar(gender_df, x="Gender", y=["Approved","Repudiated"],
                 barmode="group", title="Approval vs Repudiation by Gender",
                 color_discrete_sequence=[RED, BLACK])
    fig.update_layout(plot_bgcolor="white", paper_bgcolor="white")
    st.plotly_chart(fig, use_container_width=True)

with g2:
    fig2 = px.bar(gender_df, x="Gender", y="Approval Rate",
                  title="Approval Rate % by Gender",
                  color="Gender", color_discrete_sequence=[RED, BLACK],
                  text="Approval Rate")
    fig2.update_traces(texttemplate="%{text}%", textposition="outside")
    fig2.update_layout(plot_bgcolor="white", paper_bgcolor="white", showlegend=False)
    st.plotly_chart(fig2, use_container_width=True)

m_rate = gender_df[gender_df["Gender"]=="M"]["Approval Rate"].values
f_rate = gender_df[gender_df["Gender"]=="F"]["Approval Rate"].values
if len(m_rate) and len(f_rate):
    diff = abs(round(m_rate[0] - f_rate[0], 1))
    color = "🔴" if diff > 5 else "🟡" if diff > 2 else "🟢"
    st.info(f"{color} Approval rate difference between Male and Female: **{diff}%**  — {'Potential gender bias detected' if diff > 5 else 'Mild difference' if diff > 2 else 'No significant bias'}")

st.divider()

# ════════════════════════════════════════════════════════════════
# 2. ZONE / REGION BIAS
# ════════════════════════════════════════════════════════════════
st.markdown("<div class='section-title'>🗺️ 2. Zone / Region Bias</div>", unsafe_allow_html=True)

zone_df = fdf.groupby("ZONE")["APPROVED"].agg(["sum","count"]).reset_index()
zone_df.columns = ["Zone","Approved","Total"]
zone_df["Approval Rate"] = (zone_df["Approved"] / zone_df["Total"] * 100).round(1)
zone_df = zone_df[zone_df["Total"] >= 10].sort_values("Approval Rate", ascending=True)

fig3 = px.bar(zone_df, x="Approval Rate", y="Zone", orientation="h",
              title="Approval Rate % by Zone (min 10 policies)",
              color="Approval Rate", color_continuous_scale=["black", RED],
              text="Approval Rate")
fig3.update_traces(texttemplate="%{text}%", textposition="outside")
fig3.update_layout(plot_bgcolor="white", paper_bgcolor="white", height=550)
st.plotly_chart(fig3, use_container_width=True)

max_zone = zone_df.iloc[-1]
min_zone = zone_df.iloc[0]
spread   = round(max_zone["Approval Rate"] - min_zone["Approval Rate"], 1)
color    = "🔴" if spread > 20 else "🟡" if spread > 10 else "🟢"
st.info(f"{color} Highest approval zone: **{max_zone['Zone']}** ({max_zone['Approval Rate']}%) | Lowest: **{min_zone['Zone']}** ({min_zone['Approval Rate']}%) | Spread: **{spread}%**")

st.divider()

# ════════════════════════════════════════════════════════════════
# 3. MEDICAL vs NON-MEDICAL BIAS
# ════════════════════════════════════════════════════════════════
st.markdown("<div class='section-title'>🏥 3. Medical vs Non-Medical Bias</div>", unsafe_allow_html=True)

m1, m2 = st.columns(2)

med_df = fdf.groupby("MEDICAL_NONMED")["APPROVED"].agg(["sum","count"]).reset_index()
med_df.columns = ["Type","Approved","Total"]
med_df["Repudiated"]    = med_df["Total"] - med_df["Approved"]
med_df["Approval Rate"] = (med_df["Approved"] / med_df["Total"] * 100).round(1)

with m1:
    fig4 = px.pie(med_df, names="Type", values="Total",
                  title="Policy Count: Medical vs Non-Medical",
                  color_discrete_sequence=[RED, BLACK])
    fig4.update_layout(paper_bgcolor="white")
    st.plotly_chart(fig4, use_container_width=True)

with m2:
    fig5 = px.bar(med_df, x="Type", y="Approval Rate",
                  title="Approval Rate % by Medical Type",
                  color="Type", color_discrete_sequence=[RED, BLACK],
                  text="Approval Rate")
    fig5.update_traces(texttemplate="%{text}%", textposition="outside")
    fig5.update_layout(plot_bgcolor="white", paper_bgcolor="white", showlegend=False)
    st.plotly_chart(fig5, use_container_width=True)

if len(med_df) == 2:
    rates = med_df["Approval Rate"].values
    diff  = abs(round(rates[0] - rates[1], 1))
    color = "🔴" if diff > 10 else "🟡" if diff > 5 else "🟢"
    st.info(f"{color} Approval rate difference between Medical and Non-Medical: **{diff}%** — {'Significant bias detected' if diff > 10 else 'Mild difference' if diff > 5 else 'No significant bias'}")

st.divider()

# ════════════════════════════════════════════════════════════════
# 4. AGE & INCOME BIAS
# ════════════════════════════════════════════════════════════════
st.markdown("<div class='section-title'>📈 4. Age & Income Bias</div>", unsafe_allow_html=True)

a1, a2 = st.columns(2)

# Age bins
fdf2 = fdf.copy()
fdf2["Age Group"] = pd.cut(fdf2["PI_AGE"], bins=[0,30,40,50,60,70,80,100],
                            labels=["<30","30-40","40-50","50-60","60-70","70-80","80+"])
age_df = fdf2.groupby("Age Group", observed=True)["APPROVED"].agg(["sum","count"]).reset_index()
age_df.columns = ["Age Group","Approved","Total"]
age_df["Approval Rate"] = (age_df["Approved"] / age_df["Total"] * 100).round(1)

with a1:
    fig6 = px.bar(age_df, x="Age Group", y="Approval Rate",
                  title="Approval Rate % by Age Group",
                  color="Approval Rate", color_continuous_scale=["black", RED],
                  text="Approval Rate")
    fig6.update_traces(texttemplate="%{text}%", textposition="outside")
    fig6.update_layout(plot_bgcolor="white", paper_bgcolor="white")
    st.plotly_chart(fig6, use_container_width=True)

# Income bins
fdf2["Income Group"] = pd.cut(fdf2["PI_ANNUAL_INCOME"],
                               bins=[0, 100000, 300000, 500000, 1000000, float("inf")],
                               labels=["<1L","1L-3L","3L-5L","5L-10L","10L+"])
inc_df = fdf2.groupby("Income Group", observed=True)["APPROVED"].agg(["sum","count"]).reset_index()
inc_df.columns = ["Income Group","Approved","Total"]
inc_df["Approval Rate"] = (inc_df["Approved"] / inc_df["Total"] * 100).round(1)

with a2:
    fig7 = px.bar(inc_df, x="Income Group", y="Approval Rate",
                  title="Approval Rate % by Annual Income Group",
                  color="Approval Rate", color_continuous_scale=["black", RED],
                  text="Approval Rate")
    fig7.update_traces(texttemplate="%{text}%", textposition="outside")
    fig7.update_layout(plot_bgcolor="white", paper_bgcolor="white")
    st.plotly_chart(fig7, use_container_width=True)

# Scatter
st.markdown("#### Age vs Income — Approval Pattern")
fig8 = px.scatter(fdf, x="PI_AGE", y="PI_ANNUAL_INCOME", color="POLICY_STATUS",
                  color_discrete_map={"Approved Death Claim": RED, "Repudiate Death": BLACK},
                  title="Age vs Annual Income coloured by Policy Status",
                  labels={"PI_AGE":"Age","PI_ANNUAL_INCOME":"Annual Income (₹)"},
                  opacity=0.6)
fig8.update_layout(plot_bgcolor="white", paper_bgcolor="white")
st.plotly_chart(fig8, use_container_width=True)

st.divider()
st.caption("Dashboard built for Insurance Bias Analysis | Data: Insurance.csv")
