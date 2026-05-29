"""
build_excel.py
Produces: data/cinema_complete.xlsx
  Sheets (colour-coded tabs):
    GREEN  – Raw Data : Movies | Halls | Screenings | Customers | Tickets | Concessions
    BLUE   – Analysis : Summary | Movie Revenue | Monthly Trend | Genre |
                        Hall Performance | Membership | Age & Gender |
                        Concessions | Payment Methods | Weekday | Top Customers
    RED    – Dashboard: 9 embedded charts
"""

import os, pandas as pd, numpy as np
from datetime import datetime
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

os.makedirs("data/charts", exist_ok=True)

# ── 1. LOAD ───────────────────────────────────────────────────────────────────
print("Loading data...")
xl          = pd.ExcelFile("data/cinema_data.xlsx")
movies      = xl.parse("Movies")
halls       = xl.parse("Halls")
screenings  = xl.parse("Screenings")
customers   = xl.parse("Customers")
tickets     = pd.read_csv("data/tickets.csv",     parse_dates=["purchase_date"])
concessions = pd.read_csv("data/concessions.csv", parse_dates=["purchase_date"])

confirmed   = tickets[tickets["status"] == "Confirmed"].copy()
confirmed["month"]   = confirmed["purchase_date"].dt.to_period("M").astype(str)
confirmed["weekday"] = confirmed["purchase_date"].dt.day_name()
concessions["month"] = concessions["purchase_date"].dt.to_period("M").astype(str)

# ── 2. ANALYSIS ───────────────────────────────────────────────────────────────
print("Analysing...")

t_rev = confirmed["price"].sum()
c_rev = concessions["total_price"].sum()

summary = pd.DataFrame({
    "Metric": ["Total Ticket Revenue","Total Concession Revenue","Total Revenue",
               "Tickets Sold","Tickets Cancelled","Cancellation Rate (%)",
               "Avg Ticket Price","Total Screenings","Total Customers"],
    "Value":  [f"${t_rev:,.2f}", f"${c_rev:,.2f}", f"${t_rev+c_rev:,.2f}",
               f"{len(confirmed):,}",
               f"{(tickets['status']=='Cancelled').sum():,}",
               f"{(tickets['status']=='Cancelled').mean()*100:.2f}%",
               f"${confirmed['price'].mean():.2f}",
               f"{len(screenings):,}", f"{len(customers):,}"]
})

# Movie Revenue
mov_t = confirmed.groupby("movie_id").agg(
    tickets_sold=("ticket_id","count"), ticket_rev=("price","sum"),
    avg_price=("price","mean")).reset_index()
conc_mov = (concessions[["ticket_id","total_price"]]
    .merge(confirmed[["ticket_id","movie_id"]], on="ticket_id")
    .groupby("movie_id")["total_price"].sum().reset_index()
    .rename(columns={"total_price":"conc_rev"}))
mov = (movies[["movie_id","title","genre","rating"]]
       .merge(mov_t, on="movie_id", how="left")
       .merge(conc_mov, on="movie_id", how="left").fillna(0))
mov["grand_total"]   = mov["ticket_rev"] + mov["conc_rev"]
mov["revenue_share"] = (mov["grand_total"]/mov["grand_total"].sum()*100).round(2)
mov = mov.sort_values("grand_total", ascending=False).drop(columns="movie_id")
mov.columns = ["Movie","Genre","Rating","Tickets Sold","Ticket Rev ($)",
               "Avg Price ($)","Concession Rev ($)","Grand Total ($)","Revenue Share (%)"]

# Monthly Trend
mt = confirmed.groupby("month").agg(
    ticket_rev=("price","sum"), tickets=("ticket_id","count")).reset_index()
mc = concessions.groupby("month")["total_price"].sum().reset_index().rename(
    columns={"total_price":"conc_rev"})
monthly = mt.merge(mc, on="month", how="outer").fillna(0).sort_values("month")
monthly["total_rev"] = monthly["ticket_rev"] + monthly["conc_rev"]
monthly.columns = ["Month","Ticket Revenue ($)","Tickets Sold",
                   "Concession Revenue ($)","Total Revenue ($)"]

# Genre
genre = (mov.groupby("Genre").agg(
    tickets=("Tickets Sold","sum"), revenue=("Grand Total ($)","sum"))
    .reset_index().sort_values("revenue", ascending=False))
genre["share_%"] = (genre["revenue"]/genre["revenue"].sum()*100).round(2)
genre.columns = ["Genre","Tickets Sold","Total Revenue ($)","Revenue Share (%)"]

# Hall Performance
ht = (confirmed
      .merge(screenings[["screening_id","hall_id"]], on="screening_id")
      .merge(halls[["hall_id","hall_name","capacity","hall_type"]], on="hall_id"))
hall = (ht.groupby(["hall_name","hall_type","capacity"])
        .agg(tickets=("ticket_id","count"), revenue=("price","sum"),
             screenings=("screening_id","nunique")).reset_index())
hall["occ_%"]       = (hall["tickets"]/(hall["screenings"]*hall["capacity"])*100).round(2)
hall["rev_per_scr"] = (hall["revenue"]/hall["screenings"]).round(2)
hall = hall.sort_values("revenue", ascending=False)
hall.columns = ["Hall","Type","Capacity","Tickets","Revenue ($)",
                "Screenings","Occupancy (%)","Rev/Screening ($)"]

# Membership
ct = confirmed.groupby("customer_id")["price"].sum().reset_index().rename(columns={"price":"ts"})
cc = concessions.groupby("customer_id")["total_price"].sum().reset_index().rename(columns={"total_price":"cs"})
cust = (customers.merge(ct, on="customer_id", how="left")
        .merge(cc, on="customer_id", how="left").fillna(0))
cust["total_spent"] = cust["ts"] + cust["cs"]
cust["tickets"]     = cust["customer_id"].map(
    confirmed.groupby("customer_id")["ticket_id"].count()).fillna(0)

mem = (cust.groupby("membership").agg(
    customers=("customer_id","count"), revenue=("total_spent","sum"),
    avg_spent=("total_spent","mean"), avg_tickets=("tickets","mean"))
    .reset_index().sort_values("revenue", ascending=False))
mem[["avg_spent","avg_tickets"]] = mem[["avg_spent","avg_tickets"]].round(2)
mem.columns = ["Membership","Customers","Revenue ($)","Avg Spent ($)","Avg Tickets"]

# Age & Gender
cust["age_group"] = pd.cut(cust["age"], bins=[0,17,25,35,50,100],
                            labels=["<18","18-25","26-35","36-50","50+"])
age = (cust.groupby("age_group", observed=True).agg(
    customers=("customer_id","count"), revenue=("total_spent","sum"),
    avg_tickets=("tickets","mean")).reset_index())
age["avg_tickets"] = age["avg_tickets"].round(1)
age.columns = ["Age Group","Customers","Revenue ($)","Avg Tickets"]

gender = (cust.groupby("gender").agg(
    customers=("customer_id","count"), revenue=("total_spent","sum"),
    avg_spent=("total_spent","mean")).reset_index())
gender["avg_spent"] = gender["avg_spent"].round(2)
gender.columns = ["Gender","Customers","Revenue ($)","Avg Spent ($)"]

# Concessions
conc_items = (concessions.groupby("item").agg(
    qty=("quantity","sum"), revenue=("total_price","sum"),
    txns=("concession_id","count")).reset_index().sort_values("revenue", ascending=False))
conc_items["avg_per_txn"] = (conc_items["revenue"]/conc_items["txns"]).round(2)
conc_items.columns = ["Item","Qty Sold","Revenue ($)","Transactions","Avg/Transaction ($)"]

# Payment Methods
pay = (confirmed.groupby("payment_method").agg(
    txns=("ticket_id","count"), revenue=("price","sum"))
    .reset_index().sort_values("revenue", ascending=False))
pay["share_%"] = (pay["revenue"]/pay["revenue"].sum()*100).round(2)
pay.columns = ["Payment Method","Transactions","Revenue ($)","Share (%)"]

# Weekday
DOW = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
wd = (confirmed.groupby("weekday").agg(
    tickets=("ticket_id","count"), revenue=("price","sum"))
    .reindex(DOW).reset_index())
wd.columns = ["Day","Tickets Sold","Revenue ($)"]

# Top 10 Customers
top10 = cust.nlargest(10,"total_spent")[
    ["name","membership","age","gender","tickets","total_spent"]].copy()
top10["total_spent"] = top10["total_spent"].round(2)
top10.columns = ["Name","Membership","Age","Gender","Tickets","Total Spent ($)"]

# ── 3. CHARTS ─────────────────────────────────────────────────────────────────
print("Building charts...")
C = ["#1F3864","#2E75B6","#9DC3E6","#FFD700","#70AD47","#ED7D31","#C00000","#7030A0","#00B0F0","#FF69B4"]
DARK,MID,LIGHT,GOLD,GREEN,ORANGE,RED = C[0],C[1],C[2],C[3],C[4],C[5],C[6]
plt.rcParams.update({"font.family":"DejaVu Sans","axes.spines.top":False,
    "axes.spines.right":False,"axes.titlesize":11,"axes.titleweight":"bold",
    "axes.titlecolor":DARK,"axes.labelcolor":DARK,"xtick.color":DARK,"ytick.color":DARK})

def savechart(fig, name):
    p = f"data/charts/{name}.png"
    fig.savefig(p, dpi=90, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig); return p

paths = {}

# 1 Monthly trend
fig,ax = plt.subplots(figsize=(7,4)); fig.patch.set_facecolor("#F0F4FA")
tv=[mt["ticket_rev"].get(i,0) for i in range(len(monthly))]
cv=[mc["conc_rev"].get(i,0) if "conc_rev" in mc.columns else 0 for i in range(len(monthly))]
months_lbl = monthly["Month"].tolist()
tv2 = monthly["Ticket Revenue ($)"].tolist()
cv2 = monthly["Concession Revenue ($)"].tolist()
tot2= monthly["Total Revenue ($)"].tolist()
x   = range(len(months_lbl))
ax.fill_between(x,tv2,alpha=0.2,color=MID); ax.fill_between(x,cv2,alpha=0.2,color=GREEN)
ax.plot(tv2,color=MID,lw=2,marker="o",ms=4,label="Tickets")
ax.plot(cv2,color=GREEN,lw=2,marker="s",ms=4,label="Concessions")
ax.plot(tot2,color=DARK,lw=2,marker="^",ms=4,label="Total",ls="--")
ax.set_xticks(list(x)); ax.set_xticklabels([m[-5:] for m in months_lbl],rotation=45,fontsize=7)
ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v,_:f"${v/1000:.0f}K"))
ax.set_title("Monthly Revenue Trend"); ax.legend(fontsize=8); ax.set_facecolor("#F8FAFF")
paths["monthly"] = savechart(fig,"monthly")

# 2 Top movies
fig,ax = plt.subplots(figsize=(7,4)); fig.patch.set_facecolor("#F0F4FA")
mr = mov.sort_values("Grand Total ($)").tail(8)
bars = ax.barh(mr["Movie"],mr["Grand Total ($)"],color=C[:len(mr)],edgecolor="white")
for b in bars:
    ax.text(b.get_width()+200,b.get_y()+b.get_height()/2,
            f"${b.get_width()/1000:.1f}K",va="center",fontsize=8,color=DARK)
ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v,_:f"${v/1000:.0f}K"))
ax.set_title("Top Movies by Revenue"); ax.set_facecolor("#F8FAFF")
paths["movies"] = savechart(fig,"movies")

# 3 Genre pie
fig,ax = plt.subplots(figsize=(6,5)); fig.patch.set_facecolor("#F0F4FA")
wedges,_,auto = ax.pie(genre["Total Revenue ($)"],labels=genre["Genre"],autopct="%1.1f%%",
    colors=C[:len(genre)],startangle=140,pctdistance=0.82,
    wedgeprops={"edgecolor":"white","linewidth":1.5})
for a in auto: a.set_fontsize(8)
ax.set_title("Revenue by Genre")
paths["genre"] = savechart(fig,"genre")

# 4 Weekday
fig,ax = plt.subplots(figsize=(7,4)); fig.patch.set_facecolor("#F0F4FA")
bc=[RED if d in ["Friday","Saturday","Sunday"] else MID for d in DOW]
bars4=ax.bar(DOW,wd["Tickets Sold"].fillna(0),color=bc,edgecolor="white",width=0.6)
for b in bars4:
    ax.text(b.get_x()+b.get_width()/2,b.get_height()+30,
            f"{int(b.get_height()):,}",ha="center",fontsize=8,color=DARK)
ax.set_xticks(range(len(DOW))); ax.set_xticklabels([d[:3] for d in DOW])
ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v,_:f"{v/1000:.0f}K"))
ax.set_title("Tickets by Day of Week"); ax.set_facecolor("#F8FAFF")
ax.legend(handles=[mpatches.Patch(color=RED,label="Weekend"),
                   mpatches.Patch(color=MID,label="Weekday")],fontsize=8)
paths["weekday"] = savechart(fig,"weekday")

# 5 Seat type donut
fig,ax = plt.subplots(figsize=(6,5)); fig.patch.set_facecolor("#F0F4FA")
st = confirmed.groupby("seat_type")["ticket_id"].count()
ax.pie(st.values,labels=st.index,autopct="%1.1f%%",colors=[MID,GOLD,DARK],
       startangle=90,pctdistance=0.75,wedgeprops={"edgecolor":"white","linewidth":2,"width":0.6})
ax.set_title("Seat Type Distribution")
paths["seat"] = savechart(fig,"seat")

# 6 Hall occupancy
fig,ax = plt.subplots(figsize=(7,4)); fig.patch.set_facecolor("#F0F4FA")
bc6=[GREEN if v>=60 else ORANGE if v>=40 else RED for v in hall["Occupancy (%)"]]
bars6=ax.bar(hall["Hall"],hall["Occupancy (%)"],color=bc6,edgecolor="white",width=0.5)
for b in bars6:
    ax.text(b.get_x()+b.get_width()/2,b.get_height()+0.5,
            f"{b.get_height():.1f}%",ha="center",fontsize=9,color=DARK)
ax.axhline(60,color=GREEN,ls="--",lw=1.2,alpha=0.7,label="60% target")
ax.set_ylim(0,100); ax.set_title("Hall Occupancy (%)"); ax.set_facecolor("#F8FAFF")
ax.legend(fontsize=8)
paths["hall"] = savechart(fig,"hall")

# 7 Membership revenue
fig,ax = plt.subplots(figsize=(7,4)); fig.patch.set_facecolor("#F0F4FA")
mr2 = mem.copy(); mr2["Membership"] = mr2["Membership"].astype(str)
bars7=ax.bar(mr2["Membership"],mr2["Revenue ($)"],
             color=[GOLD,MID,GREEN,LIGHT][:len(mr2)],edgecolor="white",width=0.5)
for b in bars7:
    ax.text(b.get_x()+b.get_width()/2,b.get_height()+200,
            f"${b.get_height()/1000:.1f}K",ha="center",fontsize=9,color=DARK)
ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v,_:f"${v/1000:.0f}K"))
ax.set_title("Revenue by Membership Tier"); ax.set_facecolor("#F8FAFF")
paths["membership"] = savechart(fig,"membership")

# 8 Concession items
fig,ax = plt.subplots(figsize=(7,4)); fig.patch.set_facecolor("#F0F4FA")
ci = conc_items.sort_values("Revenue ($)")
bars8=ax.barh(ci["Item"],ci["Revenue ($)"],color=C[:len(ci)],edgecolor="white")
for b in bars8:
    ax.text(b.get_width()+100,b.get_y()+b.get_height()/2,
            f"${b.get_width()/1000:.1f}K",va="center",fontsize=8,color=DARK)
ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v,_:f"${v/1000:.0f}K"))
ax.set_title("Concession Revenue by Item"); ax.set_facecolor("#F8FAFF")
paths["concessions"] = savechart(fig,"concessions")

# 9 Payment methods
fig,ax = plt.subplots(figsize=(6,5)); fig.patch.set_facecolor("#F0F4FA")
wedges9,_,auto9 = ax.pie(pay["Transactions"],labels=pay["Payment Method"],autopct="%1.1f%%",
    colors=C[:len(pay)],startangle=120,pctdistance=0.80,
    wedgeprops={"edgecolor":"white","linewidth":1.5})
for a in auto9: a.set_fontsize(8)
ax.set_title("Payment Method Distribution")
paths["payment"] = savechart(fig,"payment")

print(f"  {len(paths)} charts saved to data/charts/")

# ── 4. WRITE EXCEL ────────────────────────────────────────────────────────────
print("Writing cinema_complete.xlsx ...")
out = "data/cinema_complete.xlsx"

MONEY_COLS = {"Revenue ($)","Ticket Rev ($)","Concession Rev ($)","Grand Total ($)",
              "Avg Price ($)","Avg Spent ($)","Total Revenue ($)","Ticket Revenue ($)",
              "Concession Revenue ($)","Rev/Screening ($)","Avg/Transaction ($)",
              "Total Spent ($)","price","total_price","unit_price"}
PCT_COLS   = {"Revenue Share (%)","Share (%)","Occupancy (%)"}
INT_COLS   = {"Tickets Sold","Tickets","Customers","Transactions","Qty Sold",
              "Screenings","Capacity","Age","ticket_id","screening_id","movie_id",
              "hall_id","customer_id","concession_id","quantity","duration_min"}

with pd.ExcelWriter(out, engine="xlsxwriter") as writer:
    wb = writer.book

    hdr   = wb.add_format({"bold":True,"bg_color":"#1F3864","font_color":"white",
                            "border":1,"align":"center","valign":"vcenter","font_size":10})
    raw_h = wb.add_format({"bold":True,"bg_color":"#375623","font_color":"white",
                            "border":1,"align":"center","valign":"vcenter","font_size":10})
    alt   = wb.add_format({"border":1,"bg_color":"#D9E1F2"})
    cell  = wb.add_format({"border":1})
    mon   = wb.add_format({"num_format":"$#,##0.00","border":1})
    pct   = wb.add_format({"num_format":"0.00%","border":1})
    inum  = wb.add_format({"num_format":"#,##0","border":1})
    titl  = wb.add_format({"bold":True,"font_size":20,"font_color":"#1F3864"})
    sub   = wb.add_format({"bold":True,"font_size":11,"font_color":"#2E75B6"})
    kpi_l = wb.add_format({"bold":True,"font_size":11,"bg_color":"#1F3864",
                            "font_color":"white","border":1})
    kpi_v = wb.add_format({"bold":True,"font_size":11,"bg_color":"#2E75B6",
                            "font_color":"white","border":1,"align":"right"})

    def write_df(ws, df, r0=1, c0=0, header_fmt=None):
        hf = header_fmt or hdr
        for c, col in enumerate(df.columns):
            ws.write(r0, c0+c, col, hf)
            ws.set_column(c0+c, c0+c, max(len(str(col))+4, 14))
        for r, row in enumerate(df.itertuples(index=False), r0+1):
            fmt = alt if r % 2 == 0 else cell
            for c, val in enumerate(row):
                cn = df.columns[c]
                try:
                    if cn in MONEY_COLS:
                        ws.write_number(r, c0+c, float(val), mon)
                    elif cn in PCT_COLS:
                        ws.write_number(r, c0+c, float(val)/100, pct)
                    elif cn in INT_COLS:
                        ws.write_number(r, c0+c, int(float(val)), inum)
                    else:
                        ws.write(r, c0+c, val, fmt)
                except:
                    ws.write(r, c0+c, str(val), fmt)

    # ── RAW DATA (green tabs) ─────────────────────────────────────────────────
    # Tickets & Concessions are large — write a 5000-row sample to keep Excel fast.
    tickets_sample     = tickets.sample(n=min(5000,len(tickets)), random_state=42).sort_values("purchase_date")
    concessions_sample = concessions.sample(n=min(5000,len(concessions)), random_state=42).sort_values("purchase_date")

    for name, df in [("Movies",movies),("Halls",halls),("Screenings",screenings),
                     ("Customers",customers),
                     ("Tickets (sample)",tickets_sample),
                     ("Concessions (sample)",concessions_sample)]:
        print(f"  Sheet: {name} ({len(df):,} rows)")
        df.to_excel(writer, sheet_name=name, index=False)
        ws = writer.sheets[name]
        ws.set_tab_color("#375623")
        for c, col in enumerate(df.columns):
            ws.write(0, c, col, raw_h)
            ws.set_column(c, c, max(len(str(col))+4, 14))
        ws.autofilter(0, 0, len(df), len(df.columns)-1)
        ws.freeze_panes(1, 0)

    # ── SUMMARY (blue tab) ────────────────────────────────────────────────────
    ws0 = wb.add_worksheet("Summary")
    writer.sheets["Summary"] = ws0
    ws0.set_tab_color("#2E75B6")
    ws0.set_column("A:A", 32); ws0.set_column("B:B", 24)
    ws0.write("A1", "CINEMA MANAGEMENT SYSTEM", titl)
    ws0.write("A2", "Annual Report 2024", sub)
    ws0.write("A3", f"Generated: {datetime.now():%Y-%m-%d %H:%M}", cell)
    ws0.write("A5", "KEY PERFORMANCE INDICATORS", sub)
    for i, row in enumerate(summary.itertuples(index=False), 6):
        ws0.write(i, 0, row[0], kpi_l)
        ws0.write(i, 1, row[1], kpi_v)

    # ── ANALYSIS SHEETS (blue tabs) ───────────────────────────────────────────
    for name, df in [("Movie Revenue",mov),("Monthly Trend",monthly),
                     ("Genre Analysis",genre),("Hall Performance",hall),
                     ("Membership",mem),("Concessions Anal",conc_items),
                     ("Payment Methods",pay),("Weekday Analysis",wd),
                     ("Top Customers",top10)]:
        print(f"  Sheet: {name}")
        df.to_excel(writer, sheet_name=name, index=False)
        ws = writer.sheets[name]
        ws.set_tab_color("#2E75B6")
        ws.freeze_panes(1, 0)
        write_df(ws, df)

    # Age & Gender combined
    ws_ag = wb.add_worksheet("Age & Gender")
    writer.sheets["Age & Gender"] = ws_ag
    ws_ag.set_tab_color("#2E75B6")
    ws_ag.write("A1", "Age Group Breakdown", sub)
    write_df(ws_ag, age, r0=2)
    ws_ag.write(2+len(age)+2, 0, "Gender Breakdown", sub)
    write_df(ws_ag, gender, r0=2+len(age)+3)

    # ── DASHBOARD (red tab) ───────────────────────────────────────────────────
    print("  Sheet: Dashboard (inserting charts...)")
    ws_d = wb.add_worksheet("Dashboard")
    writer.sheets["Dashboard"] = ws_d
    ws_d.set_tab_color("#C00000")
    ws_d.hide_gridlines(2)

    banner = wb.add_format({"bold":True,"font_size":22,"font_color":"white",
                             "bg_color":"#1F3864","align":"center","valign":"vcenter"})
    kpi_box_l = wb.add_format({"bold":True,"font_size":9,"bg_color":"#2E75B6",
                                "font_color":"white","border":2,"align":"center"})
    kpi_box_v = wb.add_format({"bold":True,"font_size":14,"bg_color":"#1F3864",
                                "font_color":"#FFD700","border":2,"align":"center","valign":"vcenter"})

    ws_d.set_row(0, 42)
    ws_d.merge_range("A1:R1", "CINEMA MANAGEMENT SYSTEM — 2024 DASHBOARD", banner)

    # KPI row
    ws_d.set_row(1, 18); ws_d.set_row(2, 30)
    kpis = [("Total Revenue",    f"${t_rev+c_rev:,.0f}"),
            ("Tickets Sold",     f"{len(confirmed):,}"),
            ("Avg Ticket Price", f"${confirmed['price'].mean():.2f}"),
            ("Concession Rev",   f"${c_rev:,.0f}"),
            ("Total Screenings", f"{len(screenings):,}"),
            ("Total Customers",  f"{len(customers):,}")]
    for i,(label,value) in enumerate(kpis):
        c0 = i*3
        ws_d.merge_range(1,c0,1,c0+2, label, kpi_box_l)
        ws_d.merge_range(2,c0,2,c0+2, value, kpi_box_v)

    # Charts: 3 per row, row 4 onward
    chart_order = ["monthly","movies","genre","weekday","seat","hall",
                   "membership","concessions","payment"]
    ROW_START = 3; CHART_ROWS = 20; CHART_COLS = 8

    for i, key in enumerate(chart_order):
        row = ROW_START + (i//3)*CHART_ROWS
        col = (i%3)*CHART_COLS
        ws_d.insert_image(row, col, paths[key],
                          {"x_scale":0.70,"y_scale":0.70,"x_offset":4,"y_offset":4})

print(f"\nDone!  →  {out}")
print("\nSheets:")
print("  GREEN  (Raw Data)  : Movies | Halls | Screenings | Customers | Tickets | Concessions")
print("  BLUE   (Analysis)  : Summary | Movie Revenue | Monthly Trend | Genre Analysis |")
print("                       Hall Performance | Membership | Age & Gender |")
print("                       Concessions Anal | Payment Methods | Weekday Analysis | Top Customers")
print("  RED    (Dashboard) : 9 charts in a single sheet")
