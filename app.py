"""
app.py  –  Cinema Management System  |  Streamlit Dashboard
Run:  streamlit run app.py
"""

import streamlit as st
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Cinema Management System",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Palette ───────────────────────────────────────────────────────────────────
C = ["#1F3864","#2E75B6","#9DC3E6","#FFD700","#70AD47","#ED7D31","#C00000","#7030A0","#00B0F0","#FF69B4"]
DARK,MID,LIGHT,GOLD,GREEN,ORANGE,RED = C[0],C[1],C[2],C[3],C[4],C[5],C[6]

plt.rcParams.update({
    "font.family":"DejaVu Sans","axes.spines.top":False,"axes.spines.right":False,
    "axes.titlesize":11,"axes.titleweight":"bold","axes.titlecolor":DARK,
    "axes.labelcolor":DARK,"xtick.color":DARK,"ytick.color":DARK,
})

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
[data-testid="stAppViewContainer"] { background: #F0F4FA; }
[data-testid="stSidebar"]          { background: #1F3864; }
[data-testid="stSidebar"] * { color: white !important; }
.kpi-card {
    background: linear-gradient(135deg,#1F3864,#2E75B6);
    border-radius: 12px; padding: 18px 20px; text-align: center;
    box-shadow: 0 4px 12px rgba(0,0,0,0.15); margin-bottom: 8px;
}
.kpi-label { font-size:13px; color:#9DC3E6; font-weight:600; margin-bottom:4px; }
.kpi-value { font-size:26px; color:#FFD700; font-weight:800; }
.section-title {
    font-size:18px; font-weight:700; color:#1F3864;
    border-left:5px solid #2E75B6; padding-left:10px; margin:20px 0 10px;
}
</style>
""", unsafe_allow_html=True)

# ── Load data ─────────────────────────────────────────────────────────────────
@st.cache_data
def load_data():
    xl          = pd.ExcelFile("data/cinema_data.xlsx")
    movies      = xl.parse("Movies")
    halls       = xl.parse("Halls")
    screenings  = xl.parse("Screenings")
    customers   = xl.parse("Customers")
    tickets     = pd.read_csv("data/tickets.csv",     parse_dates=["purchase_date"])
    concessions = pd.read_csv("data/concessions.csv", parse_dates=["purchase_date"])
    return movies, halls, screenings, customers, tickets, concessions

movies, halls, screenings, customers, tickets, concessions = load_data()

confirmed_all = tickets[tickets["status"] == "Confirmed"].copy()
confirmed_all["month"]   = confirmed_all["purchase_date"].dt.to_period("M").astype(str)
confirmed_all["weekday"] = confirmed_all["purchase_date"].dt.day_name()
concessions["month"]     = concessions["purchase_date"].dt.to_period("M").astype(str)

# ── Sidebar filters ───────────────────────────────────────────────────────────
st.sidebar.image("https://img.icons8.com/fluency/96/cinema.png", width=80)
st.sidebar.title("🎬 Cinema Dashboard")
st.sidebar.markdown("---")

all_genres = sorted(movies["genre"].dropna().unique())
sel_genres = st.sidebar.multiselect("Genre", all_genres, default=all_genres)

all_months = sorted(confirmed_all["month"].dropna().unique())
sel_months = st.sidebar.multiselect("Month", all_months, default=all_months)

all_halls = sorted(halls["hall_name"].dropna().unique())
sel_halls = st.sidebar.multiselect("Hall", all_halls, default=all_halls)

all_mem = sorted(customers["membership"].dropna().unique())
sel_mem = st.sidebar.multiselect("Membership", all_mem, default=all_mem)

st.sidebar.markdown("---")
st.sidebar.caption("Cinema Management System · 2024")

# ── Apply filters ─────────────────────────────────────────────────────────────
filtered_movies = movies[movies["genre"].isin(sel_genres)]["movie_id"].tolist()
filtered_halls  = halls[halls["hall_name"].isin(sel_halls)]["hall_id"].tolist()
filtered_custs  = customers[customers["membership"].isin(sel_mem)]["customer_id"].tolist()

confirmed = confirmed_all[
    confirmed_all["movie_id"].isin(filtered_movies) &
    confirmed_all["month"].isin(sel_months) &
    confirmed_all["screening_id"].isin(
        screenings[screenings["hall_id"].isin(filtered_halls)]["screening_id"])
].copy()

conc = concessions[concessions["ticket_id"].isin(confirmed["ticket_id"])].copy()

# ── Header ────────────────────────────────────────────────────────────────────
st.markdown("""
<div style='background:linear-gradient(90deg,#1F3864,#2E75B6);
     padding:24px 30px;border-radius:14px;margin-bottom:20px;'>
  <h1 style='color:white;margin:0;font-size:32px;'>🎬 Cinema Management System</h1>
  <p style='color:#9DC3E6;margin:4px 0 0;font-size:15px;'>Annual Data Analysis Dashboard · 2024</p>
</div>
""", unsafe_allow_html=True)

# ── KPI Cards ─────────────────────────────────────────────────────────────────
t_rev = confirmed["price"].sum()
c_rev = conc["total_price"].sum()
kpis = [
    ("Total Revenue",    f"${t_rev+c_rev:,.0f}"),
    ("Ticket Revenue",   f"${t_rev:,.0f}"),
    ("Concession Rev",   f"${c_rev:,.0f}"),
    ("Tickets Sold",     f"{len(confirmed):,}"),
    ("Avg Ticket Price", f"${confirmed['price'].mean():.2f}" if len(confirmed) else "$0"),
    ("Screenings",       f"{len(screenings):,}"),
]
cols = st.columns(6)
for col, (label, value) in zip(cols, kpis):
    col.markdown(f"""
    <div class='kpi-card'>
      <div class='kpi-label'>{label}</div>
      <div class='kpi-value'>{value}</div>
    </div>""", unsafe_allow_html=True)

# ── Helper: matplotlib figure → st ───────────────────────────────────────────
def show(fig):
    st.pyplot(fig, use_container_width=True)
    plt.close(fig)

def mfig(w=7, h=4):
    fig, ax = plt.subplots(figsize=(w,h))
    fig.patch.set_facecolor("#F8FAFF")
    ax.set_facecolor("#F8FAFF")
    return fig, ax

# ══════════════════════════════════════════════════════════════════════════════
# ROW 1 – Revenue Trend  |  Top Movies
# ══════════════════════════════════════════════════════════════════════════════
st.markdown("<div class='section-title'>Revenue Analysis</div>", unsafe_allow_html=True)
r1c1, r1c2 = st.columns(2)

with r1c1:
    fig, ax = mfig(7,4)
    mt2 = confirmed.groupby("month")["price"].sum()
    mc2 = conc.groupby("month")["total_price"].sum()
    months = sorted(set(mt2.index)|set(mc2.index))
    tv=[mt2.get(m,0) for m in months]; cv=[mc2.get(m,0) for m in months]
    tot=[t+c for t,c in zip(tv,cv)]; x=range(len(months))
    ax.fill_between(x,tv,alpha=0.2,color=MID); ax.fill_between(x,cv,alpha=0.2,color=GREEN)
    ax.plot(tv,color=MID,lw=2,marker="o",ms=4,label="Tickets")
    ax.plot(cv,color=GREEN,lw=2,marker="s",ms=4,label="Concessions")
    ax.plot(tot,color=DARK,lw=2,marker="^",ms=4,label="Total",ls="--")
    ax.set_xticks(list(x)); ax.set_xticklabels([m[-5:] for m in months],rotation=45,fontsize=7)
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v,_:f"${v/1000:.0f}K"))
    ax.set_title("Monthly Revenue Trend"); ax.legend(fontsize=8)
    show(fig)

with r1c2:
    fig, ax = mfig(7,4)
    conc_mov = (conc[["ticket_id","total_price"]]
        .merge(confirmed[["ticket_id","movie_id"]], on="ticket_id")
        .groupby("movie_id")["total_price"].sum().reset_index()
        .rename(columns={"total_price":"conc_rev"}))
    mov_t = confirmed.groupby("movie_id").agg(ticket_rev=("price","sum")).reset_index()
    mr = (movies[["movie_id","title"]].merge(mov_t,on="movie_id",how="left")
          .merge(conc_mov,on="movie_id",how="left").fillna(0))
    mr["total"] = mr["ticket_rev"]+mr["conc_rev"]
    mr = mr.sort_values("total").tail(8)
    bars=ax.barh(mr["title"],mr["total"],color=C[:len(mr)],edgecolor="white")
    for b in bars:
        ax.text(b.get_width()+200,b.get_y()+b.get_height()/2,
                f"${b.get_width()/1000:.1f}K",va="center",fontsize=8,color=DARK)
    ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v,_:f"${v/1000:.0f}K"))
    ax.set_title("Top Movies by Revenue")
    show(fig)

# ══════════════════════════════════════════════════════════════════════════════
# ROW 2 – Genre Pie  |  Weekday  |  Seat Type
# ══════════════════════════════════════════════════════════════════════════════
st.markdown("<div class='section-title'>Audience & Booking Patterns</div>", unsafe_allow_html=True)
r2c1, r2c2, r2c3 = st.columns(3)

with r2c1:
    fig, ax = mfig(5,4)
    gr = (confirmed.merge(movies[["movie_id","genre"]],on="movie_id")
          .groupby("genre")["price"].sum().sort_values(ascending=False))
    if len(gr):
        wedges,_,auto=ax.pie(gr.values,labels=gr.index,autopct="%1.1f%%",
            colors=C[:len(gr)],startangle=140,pctdistance=0.82,
            wedgeprops={"edgecolor":"white","linewidth":1.5})
        for a in auto: a.set_fontsize(8)
    ax.set_title("Revenue by Genre")
    show(fig)

with r2c2:
    fig, ax = mfig(5,4)
    DOW=["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
    wkd=confirmed.groupby("weekday")["ticket_id"].count().reindex(DOW).fillna(0)
    bc=[RED if d in ["Friday","Saturday","Sunday"] else MID for d in DOW]
    bars4=ax.bar(DOW,wkd.values,color=bc,edgecolor="white",width=0.6)
    for b in bars4:
        ax.text(b.get_x()+b.get_width()/2,b.get_height()+10,
                f"{int(b.get_height()):,}",ha="center",fontsize=7,color=DARK)
    ax.set_xticks(range(7)); ax.set_xticklabels([d[:3] for d in DOW],fontsize=8)
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v,_:f"{v/1000:.0f}K"))
    ax.set_title("Tickets by Day of Week")
    ax.legend(handles=[mpatches.Patch(color=RED,label="Weekend"),
                       mpatches.Patch(color=MID,label="Weekday")],fontsize=8)
    show(fig)

with r2c3:
    fig, ax = mfig(5,4)
    st2=confirmed.groupby("seat_type")["ticket_id"].count()
    if len(st2):
        ax.pie(st2.values,labels=st2.index,autopct="%1.1f%%",
               colors=[MID,GOLD,DARK],startangle=90,pctdistance=0.75,
               wedgeprops={"edgecolor":"white","linewidth":2,"width":0.6})
    ax.set_title("Seat Type Distribution")
    show(fig)

# ══════════════════════════════════════════════════════════════════════════════
# ROW 3 – Hall Occupancy  |  Membership Revenue  |  Payment Methods
# ══════════════════════════════════════════════════════════════════════════════
st.markdown("<div class='section-title'>Operations & Customer Insights</div>", unsafe_allow_html=True)
r3c1, r3c2, r3c3 = st.columns(3)

with r3c1:
    fig, ax = mfig(5,4)
    ht = (confirmed
          .merge(screenings[["screening_id","hall_id"]], on="screening_id")
          .merge(halls[["hall_id","hall_name","capacity"]], on="hall_id"))
    if len(ht):
        ho=(ht.groupby(["hall_name","capacity"])
            .agg(tickets=("ticket_id","count"),scr=("screening_id","nunique")).reset_index())
        ho["occ"]=(ho["tickets"]/(ho["scr"]*ho["capacity"])*100).round(1)
        bc6=[GREEN if v>=60 else ORANGE if v>=40 else RED for v in ho["occ"]]
        bars6=ax.bar(ho["hall_name"],ho["occ"],color=bc6,edgecolor="white",width=0.5)
        for b in bars6:
            ax.text(b.get_x()+b.get_width()/2,b.get_height()+0.5,
                    f"{b.get_height():.1f}%",ha="center",fontsize=9,color=DARK)
        ax.axhline(60,color=GREEN,ls="--",lw=1.2,alpha=0.7,label="60% target")
        ax.set_ylim(0,100); ax.legend(fontsize=8)
    ax.set_title("Hall Occupancy (%)")
    show(fig)

with r3c2:
    fig, ax = mfig(5,4)
    ct=confirmed.groupby("customer_id")["price"].sum().reset_index().rename(columns={"price":"ts"})
    cc=concessions.groupby("customer_id")["total_price"].sum().reset_index().rename(columns={"total_price":"cs"})
    cm=(customers.merge(ct,on="customer_id",how="left")
        .merge(cc,on="customer_id",how="left").fillna(0))
    cm["total"]=cm["ts"]+cm["cs"]
    mr2=cm.groupby("membership")["total"].sum().sort_values(ascending=False)
    mr2.index=mr2.index.astype(str)
    if len(mr2):
        bars7=ax.bar(mr2.index,mr2.values,color=[GOLD,MID,GREEN,LIGHT][:len(mr2)],
                     edgecolor="white",width=0.5)
        for b in bars7:
            ax.text(b.get_x()+b.get_width()/2,b.get_height()+200,
                    f"${b.get_height()/1000:.1f}K",ha="center",fontsize=9,color=DARK)
        ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v,_:f"${v/1000:.0f}K"))
    ax.set_title("Revenue by Membership Tier")
    show(fig)

with r3c3:
    fig, ax = mfig(5,4)
    pm=confirmed.groupby("payment_method")["ticket_id"].count()
    if len(pm):
        wedges9,_,auto9=ax.pie(pm.values,labels=pm.index,autopct="%1.1f%%",
            colors=C[:len(pm)],startangle=120,pctdistance=0.80,
            wedgeprops={"edgecolor":"white","linewidth":1.5})
        for a in auto9: a.set_fontsize(8)
    ax.set_title("Payment Method Distribution")
    show(fig)

# ══════════════════════════════════════════════════════════════════════════════
# ROW 4 – Concessions  |  Age Group
# ══════════════════════════════════════════════════════════════════════════════
st.markdown("<div class='section-title'>Concessions & Demographics</div>", unsafe_allow_html=True)
r4c1, r4c2 = st.columns(2)

with r4c1:
    fig, ax = mfig(7,4)
    ci=conc.groupby("item")["total_price"].sum().sort_values()
    if len(ci):
        bars8=ax.barh(ci.index,ci.values,color=C[:len(ci)],edgecolor="white")
        for b in bars8:
            ax.text(b.get_width()+100,b.get_y()+b.get_height()/2,
                    f"${b.get_width()/1000:.1f}K",va="center",fontsize=8,color=DARK)
        ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v,_:f"${v/1000:.0f}K"))
    ax.set_title("Concession Revenue by Item")
    show(fig)

with r4c2:
    fig, ax = mfig(7,4)
    cm2=(customers.merge(
        confirmed.groupby("customer_id")["price"].sum().reset_index().rename(columns={"price":"ts"}),
        on="customer_id",how="left")
        .merge(conc.groupby("customer_id")["total_price"].sum().reset_index().rename(columns={"total_price":"cs"}),
               on="customer_id",how="left").fillna(0))
    cm2["total"]=cm2["ts"]+cm2["cs"]
    cm2["age_group"]=pd.cut(cm2["age"],bins=[0,17,25,35,50,100],
                             labels=["<18","18-25","26-35","36-50","50+"])
    ag=cm2.groupby("age_group",observed=True)["total"].sum()
    if len(ag):
        bars_ag=ax.bar(ag.index.astype(str),ag.values,color=C[:len(ag)],edgecolor="white",width=0.6)
        for b in bars_ag:
            ax.text(b.get_x()+b.get_width()/2,b.get_height()+200,
                    f"${b.get_height()/1000:.1f}K",ha="center",fontsize=9,color=DARK)
        ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v,_:f"${v/1000:.0f}K"))
    ax.set_title("Revenue by Age Group")
    show(fig)

# ══════════════════════════════════════════════════════════════════════════════
# DATA TABLES (expandable)
# ══════════════════════════════════════════════════════════════════════════════
st.markdown("<div class='section-title'>Raw Data Explorer</div>", unsafe_allow_html=True)

tab1,tab2,tab3,tab4,tab5,tab6 = st.tabs(
    ["🎬 Movies","🏛️ Halls","📅 Screenings","👥 Customers","🎟️ Tickets","🍿 Concessions"])

with tab1: st.dataframe(movies, use_container_width=True)
with tab2: st.dataframe(halls,  use_container_width=True)
with tab3: st.dataframe(screenings.head(500), use_container_width=True)
with tab4: st.dataframe(customers, use_container_width=True)
with tab5: st.dataframe(confirmed.head(1000), use_container_width=True)
with tab6: st.dataframe(conc.head(1000), use_container_width=True)

# ══════════════════════════════════════════════════════════════════════════════
# TOP CUSTOMERS TABLE
# ══════════════════════════════════════════════════════════════════════════════
st.markdown("<div class='section-title'>Top 10 Customers by Spend</div>", unsafe_allow_html=True)
ct2=confirmed.groupby("customer_id")["price"].sum().reset_index().rename(columns={"price":"ts"})
cc2=conc.groupby("customer_id")["total_price"].sum().reset_index().rename(columns={"total_price":"cs"})
top=(customers.merge(ct2,on="customer_id",how="left")
     .merge(cc2,on="customer_id",how="left").fillna(0))
top["Total Spent ($)"]=( top["ts"]+top["cs"]).round(2)
top["Tickets"]=top["customer_id"].map(
    confirmed.groupby("customer_id")["ticket_id"].count()).fillna(0).astype(int)
top10=top.nlargest(10,"Total Spent ($)")[
    ["name","membership","age","gender","Tickets","Total Spent ($)"]].copy()
top10.columns=["Name","Membership","Age","Gender","Tickets","Total Spent ($)"]
st.dataframe(top10.reset_index(drop=True), use_container_width=True)

# ── Footer ────────────────────────────────────────────────────────────────────
st.markdown("---")
st.markdown(
    "<p style='text-align:center;color:#888;font-size:13px;'>"
    "Cinema Management System · 2024 · Built with Python & Streamlit</p>",
    unsafe_allow_html=True)
