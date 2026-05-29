"""
generate_data.py
Generates realistic sample data for the Cinema Management System.
Small lookup tables  → cinema_data.xlsx  (Movies, Halls, Screenings, Customers)
Large transaction tables → data/tickets.csv, data/concessions.csv
"""

import os, random
import numpy as np
import pandas as pd
from datetime import datetime, timedelta

random.seed(42)
np.random.seed(42)
os.makedirs("data", exist_ok=True)

# ── 1. MOVIES ─────────────────────────────────────────────────────────────────
movies = [
    (1,  "Galactic Odyssey",    "Sci-Fi",    148, "PG-13", "2024-01-12", 14.00),
    (2,  "The Last Kingdom",    "Action",    132, "PG-13", "2024-02-03", 13.50),
    (3,  "Whispers in the Dark","Horror",    105, "R",     "2024-02-14", 12.00),
    (4,  "Love in Paris",       "Romance",   118, "PG",    "2024-03-01", 11.50),
    (5,  "Laugh Out Loud",      "Comedy",     95, "PG",    "2024-03-22", 11.00),
    (6,  "Iron Fist Rising",    "Action",    140, "PG-13", "2024-04-05", 14.50),
    (7,  "Ocean's Depth",       "Thriller",  122, "R",     "2024-04-19", 13.00),
    (8,  "Animated Dreams",     "Animation",  98, "G",     "2024-05-10", 10.50),
    (9,  "The Forgotten War",   "Drama",     155, "R",     "2024-06-07", 13.00),
    (10, "Neon Nights",         "Thriller",  110, "R",     "2024-07-04", 12.50),
    (11, "Super Pets Adventure","Animation",  88, "G",     "2024-07-19", 10.00),
    (12, "Quantum Break",       "Sci-Fi",    135, "PG-13", "2024-08-09", 14.00),
]
movies_df = pd.DataFrame(movies, columns=[
    "movie_id","title","genre","duration_min","rating","release_date","ticket_price"])

# ── 2. HALLS ──────────────────────────────────────────────────────────────────
halls = [
    (1,"Hall A",200,"Standard"),
    (2,"Hall B",150,"Standard"),
    (3,"Hall C",100,"VIP"),
    (4,"Hall D",250,"IMAX"),
    (5,"Hall E", 80,"VIP"),
]
halls_df = pd.DataFrame(halls, columns=["hall_id","hall_name","capacity","hall_type"])

# ── 3. SCREENINGS ─────────────────────────────────────────────────────────────
show_times = ["10:00","12:30","15:00","17:30","20:00","22:30"]
rows, sid = [], 1
d = datetime(2024,1,1)
while d <= datetime(2024,12,31):
    n = random.randint(3,5)
    for movie, time in zip(random.sample(movies, n), random.sample(show_times, n)):
        hall = random.choice(halls)
        rows.append((sid, movie[0], hall[0], d.strftime("%Y-%m-%d"), time, hall[2]))
        sid += 1
    d += timedelta(days=1)
screenings_df = pd.DataFrame(rows, columns=[
    "screening_id","movie_id","hall_id","date","show_time","available_seats"])

# ── 4. CUSTOMERS ──────────────────────────────────────────────────────────────
fn = ["Ahmed","Sara","Mohamed","Fatima","Omar","Layla","Youssef","Nour",
      "Khaled","Rania","Hassan","Dina","Tarek","Mona","Amr","Heba",
      "Karim","Aya","Mahmoud","Yasmin","Ali","Salma","Mostafa","Nadia"]
ln = ["Hassan","Ali","Mohamed","Ibrahim","Khalil","Mansour","Farouk",
      "Samir","Nasser","Aziz","Rashid","Hamdi","Sayed","Lotfy","Gamal"]
memberships = ["None","Silver","Gold","Platinum"]
genders     = ["Male","Female"]

cust_rows = []
for cid in range(1, 501):
    reg = datetime(2024,1,1) + timedelta(days=random.randint(0,364))
    cust_rows.append((
        cid,
        f"{random.choice(fn)} {random.choice(ln)}",
        f"customer{cid}@email.com",
        f"01{random.randint(0,2)}{random.randint(10000000,99999999)}",
        random.randint(15,65),
        random.choice(genders),
        random.choice(memberships),
        reg.strftime("%Y-%m-%d"),
    ))
customers_df = pd.DataFrame(cust_rows, columns=[
    "customer_id","name","email","phone","age","gender","membership","registration_date"])

# ── 5. TICKETS (CSV) ──────────────────────────────────────────────────────────
print("Generating tickets...")
mem_disc = {"None":0.0,"Silver":0.05,"Gold":0.10,"Platinum":0.15}
price_map = dict(zip(movies_df.movie_id, movies_df.ticket_price))
hall_cap  = dict(zip(halls_df.hall_id, halls_df.capacity))
cust_mem  = dict(zip(customers_df.customer_id, customers_df.membership))

ticket_rows = []
tid = 1
for _, scr in screenings_df.iterrows():
    cap   = hall_cap[scr.hall_id]
    base  = 0.65 if datetime.strptime(scr.date, "%Y-%m-%d").weekday() >= 4 else 0.40
    occ   = min(1.0, max(0.05, np.random.normal(base, 0.15)))
    n     = int(cap * occ)
    custs = random.choices(range(1,501), k=n)
    base_p = price_map[scr.movie_id]
    for cid in custs:
        disc  = mem_disc[cust_mem[cid]]
        stype = random.choices(["Standard","Premium","VIP"], weights=[70,20,10])[0]
        mult  = {"Standard":1.0,"Premium":1.3,"VIP":1.6}[stype]
        price = round(base_p * mult * (1-disc), 2)
        status = random.choices(["Confirmed","Cancelled"], weights=[95,5])[0]
        pay    = random.choices(["Cash","Credit Card","Debit Card","Mobile Pay"],
                                weights=[20,40,25,15])[0]
        ticket_rows.append((tid, scr.screening_id, scr.movie_id, cid,
                            scr.date, stype, price, pay, status))
        tid += 1

tickets_df = pd.DataFrame(ticket_rows, columns=[
    "ticket_id","screening_id","movie_id","customer_id",
    "purchase_date","seat_type","price","payment_method","status"])
tickets_df.to_csv("data/tickets.csv", index=False)
print(f"  Tickets: {len(tickets_df):,}")

# ── 6. CONCESSIONS (CSV) ──────────────────────────────────────────────────────
print("Generating concessions...")
items = [
    ("Large Popcorn",5.50),("Medium Popcorn",4.00),("Small Popcorn",2.50),
    ("Soft Drink L",4.00),("Soft Drink M",3.00),("Hot Dog",6.00),
    ("Nachos",5.00),("Candy Box",3.50),("Water Bottle",2.00),("Coffee",4.50),
]
confirmed_ids = tickets_df[tickets_df.status=="Confirmed"][
    ["ticket_id","customer_id","purchase_date"]].sample(frac=0.60, random_state=42)

conc_rows = []
cid2 = 1
for _, row in confirmed_ids.iterrows():
    for _ in range(random.randint(1,3)):
        item, unit = random.choice(items)
        qty = random.randint(1,2)
        conc_rows.append((cid2, row.ticket_id, row.customer_id,
                          row.purchase_date, item, qty, unit, round(qty*unit,2)))
        cid2 += 1

concessions_df = pd.DataFrame(conc_rows, columns=[
    "concession_id","ticket_id","customer_id","purchase_date",
    "item","quantity","unit_price","total_price"])
concessions_df.to_csv("data/concessions.csv", index=False)
print(f"  Concessions: {len(concessions_df):,}")

# ── 7. LOOKUP TABLES → EXCEL ──────────────────────────────────────────────────
print("Writing Excel lookup tables...")
with pd.ExcelWriter("data/cinema_data.xlsx", engine="xlsxwriter") as writer:
    wb = writer.book
    hdr = wb.add_format({"bold":True,"bg_color":"#1F3864","font_color":"white",
                          "border":1,"align":"center"})
    for name, df in [("Movies",movies_df),("Halls",halls_df),
                     ("Screenings",screenings_df),("Customers",customers_df)]:
        df.to_excel(writer, sheet_name=name, index=False)
        ws = writer.sheets[name]
        for c, col in enumerate(df.columns):
            ws.write(0, c, col, hdr)
            ws.set_column(c, c, max(len(col)+4, 14))

print("\nDone!")
print(f"  data/cinema_data.xlsx  — Movies, Halls, Screenings, Customers")
print(f"  data/tickets.csv       — {len(tickets_df):,} rows")
print(f"  data/concessions.csv   — {len(concessions_df):,} rows")
