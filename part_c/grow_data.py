# grow_data.py: grows data/orders.csv to ~1,000 rows and data/tickets.csv to ~80 rows.
# Run from part_c/:  python grow_data.py
# Fixed seed, so every run writes exactly the same files. The 4 orders and 2 tickets given in the
# assignment are kept exactly as they are.
import csv, random
from datetime import datetime, timedelta

random.seed(42)

ORDER_FIELDS = ["order_id", "customer_phone", "customer_name", "created_at", "status",
                "courier", "awb", "pincode", "items", "total"]
TICKET_FIELDS = ["ticket_id", "customer_phone", "created_at", "channel", "message", "status"]

GIVEN_ORDERS = [
    ["DB10231", "9876500011", "Asha R", "2026-11-20T10:12:00", "shipped", "Delhivery", "DL883201", "560034", "Cold Brew 6-pack x1", "540"],
    ["DB10232", "9876500022", "Rohit K", "2026-11-21T14:40:00", "delivered", "BlueDart", "BD772110", "400050", "Beans 250g x2", "798"],
    ["DB10233", "9876500011", "Asha R", "2026-11-25T09:05:00", "packed", "", "", "560034", "Instant Coffee x3", "747"],
    ["DB10234", "9876500033", "Meera S", "2026-11-18T18:22:00", "returned", "Delhivery", "DL883355", "110017", "Cold Brew 6-pack x1", "540"],
]
GIVEN_TICKETS = [
    ["T501", "9876500011", "2026-11-26T11:00:00", "whatsapp", "where is my order??", "open"],
    ["T502", "9876500033", "2026-11-26T12:30:00", "email", "I never got my coffee, refund please", "open"],
]

N_NEW_ORDERS = 996                       # 4 given + 996 = 1,000
START = datetime(2026, 8, 1)
SNAPSHOT = datetime(2026, 11, 26, 18, 0)  # "now" for this data: just after the given tickets
LAST_ORDER = datetime(2026, 11, 26, 10, 0)

PRICES = {"Cold Brew 6-pack": 540, "Beans 250g": 399, "Instant Coffee": 249}  # same as Part B's KB
COURIERS = {"Delhivery": "DL", "BlueDart": "BD", "Xpressbees": "XB", "DTDC": "DT"}
PINCODES = ["560034", "560076", "400050", "400076", "110017", "110092", "411001", "411045",
            "600040", "500081", "700091", "380015", "122002", "201301", "302017", "226010",
            "682024", "452010"]
FIRST_NAMES = ["Aarav", "Aditi", "Akash", "Ananya", "Arjun", "Bhavna", "Chirag", "Deepa", "Dev",
               "Divya", "Farhan", "Gaurav", "Harini", "Ishaan", "Isha", "Jaya", "Karan", "Kavya",
               "Kunal", "Lakshmi", "Manish", "Neha", "Nikhil", "Pooja", "Pranav", "Priya", "Rahul",
               "Riya", "Sachin", "Sana", "Shreya", "Siddharth", "Sneha", "Tanvi", "Varun", "Vikram",
               "Yash", "Zoya", "Aman", "Nisha", "Rohan", "Simran", "Tejas", "Meghna", "Imran", "Anjali"]

def random_time(start, end):
    return start + timedelta(seconds=random.randint(0, int((end - start).total_seconds())))

def iso(dt):
    return dt.replace(second=0).isoformat()  # the given rows have no seconds

# ---------- customers ----------
used_phones = {o[1] for o in GIVEN_ORDERS}
customers = [{"phone": "9876500011", "name": "Asha R", "pincode": "560034"},
             {"phone": "9876500022", "name": "Rohit K", "pincode": "400050"},
             {"phone": "9876500033", "name": "Meera S", "pincode": "110017"}]
while len(customers) < 350:
    phone = str(random.randint(6, 9)) + "".join(random.choices("0123456789", k=9))
    if phone not in used_phones:
        used_phones.add(phone)
        customers.append({"phone": phone, "pincode": random.choice(PINCODES),
                          "name": f"{random.choice(FIRST_NAMES)} {random.choice('ABCDGJKMNPRSTV')}"})
# A few loyal customers order much more often than the rest.
weights = [random.choice([1, 1, 1, 1, 2, 3, 5]) for _ in customers]

# ---------- orders ----------
def pick_status(age_days):
    # Older orders are mostly delivered; a few stay stuck in "shipped" (what the flag should catch).
    if age_days < 1:
        options = {"packed": 85, "shipped": 15}
    elif age_days < 2:
        options = {"packed": 35, "shipped": 65}
    elif age_days < 4:
        options = {"shipped": 85, "delivered": 15}
    elif age_days < 7:
        options = {"shipped": 45, "delivered": 55}
    elif age_days < 30:
        options = {"shipped": 6, "delivered": 89, "returned": 5}
    else:
        options = {"shipped": 1, "delivered": 95, "returned": 4}
    return random.choices(list(options), weights=list(options.values()))[0]

def pick_items():
    products = random.sample(list(PRICES), k=2 if random.random() < 0.15 else 1)
    lines, total = [], 0
    for p in products:
        qty = random.choices([1, 2, 3], weights=[70, 22, 8])[0]
        lines.append(f"{p} x{qty}")
        total += PRICES[p] * qty
    return ", ".join(lines), total

used_awbs = {o[6] for o in GIVEN_ORDERS if o[6]}
def new_awb(courier):
    while True:
        awb = COURIERS[courier] + str(random.randint(100000, 999999))
        if awb not in used_awbs:
            used_awbs.add(awb)
            return awb

new_orders = []
for _ in range(N_NEW_ORDERS):
    c = random.choices(customers, weights=weights)[0]
    created = random_time(START, LAST_ORDER)
    status = pick_status((SNAPSHOT - created).total_seconds() / 86400)
    courier = "" if status == "packed" else random.choices(list(COURIERS), weights=[45, 25, 20, 10])[0]
    items, total = pick_items()
    new_orders.append({"customer_phone": c["phone"], "customer_name": c["name"], "created_at": iso(created),
                       "status": status, "courier": courier, "awb": new_awb(courier) if courier else "",
                       "pincode": c["pincode"], "items": items, "total": total})

# Order IDs follow time: orders before the given ones count down from DB10230, later ones
# count up from DB10235. (The given four are slightly out of time order among themselves.)
new_orders.sort(key=lambda o: o["created_at"])
earliest_given = min(o[3] for o in GIVEN_ORDERS)
older = [o for o in new_orders if o["created_at"] < earliest_given]
newer = [o for o in new_orders if o["created_at"] >= earliest_given]
for i, o in enumerate(older):
    o["order_id"] = f"DB{10231 - len(older) + i:05d}"  # zero-padded: DB09305, not DB9305
for i, o in enumerate(newer):
    o["order_id"] = f"DB{10235 + i:05d}"

orders = [dict(zip(ORDER_FIELDS, row)) for row in GIVEN_ORDERS] + new_orders
orders.sort(key=lambda o: o["order_id"])

# ---------- tickets ----------
MESSAGES = {
    "packed": ["when will my order ship?", "Can I change my delivery address?",
               "order placed 2 days ago, still not shipped", "please ship fast, need it for a party"],
    "shipped": ["where is my order?", "order kab aayega?", "tracking not updating since days",
                "My order is not delivered yet", "It's been more than a week!!", "courier says out of stock?? where is my parcel"],
    "delivered": ["it says delivered but I didn't receive anything", "one bottle was leaking",
                  "received wrong item, I ordered beans", "delivered to the wrong address"],
    "returned": ["why was my order returned?", "I want my refund", "nobody called me before returning the order"],
}
FOLLOW_UPS = ["any update??", "hello? still waiting", "this is the 3rd time I'm asking",
              "please reply, no one is responding", "koi update?"]
CHANNELS = ["whatsapp", "email", "instagram", "website chat"]
CHANNEL_WEIGHTS = [50, 25, 10, 15]

latest = {}
for o in orders:
    if o["customer_phone"] not in latest or o["created_at"] > latest[o["customer_phone"]]["created_at"]:
        latest[o["customer_phone"]] = o
# Customers whose latest order is still moving or went wrong write in more often.
STATUS_WEIGHT = {"packed": 2, "shipped": 6, "returned": 5, "delivered": 1}
ticket_start = datetime(2026, 11, 12)

new_tickets = []
phones = [p for p in latest if p not in ("9876500011", "9876500033")]  # given customers already have tickets
for phone in random.choices(phones, weights=[STATUS_WEIGHT[latest[p]["status"]] for p in phones], k=56):
    order = latest[phone]
    after = max(ticket_start, datetime.fromisoformat(order["created_at"]))
    created = random_time(after, SNAPSHOT)
    recent = (SNAPSHOT - created).days < 4
    new_tickets.append({"customer_phone": phone, "created_at": iso(created),
                        "channel": random.choices(CHANNELS, weights=CHANNEL_WEIGHTS)[0],
                        "message": random.choice(MESSAGES[order["status"]]),
                        "status": "open" if recent or random.random() < 0.3 else "closed"})

# Repeat open tickets: follow-ups from customers who already have an open ticket
# (including the given customer Asha R, so a given row shows up in the flag too).
open_now = [t for t in new_tickets if t["status"] == "open"]
for t in random.sample(open_now, k=8) + [{"customer_phone": "9876500011", "created_at": GIVEN_TICKETS[0][2]}]:
    for _ in range(random.choice([1, 1, 2])):
        created = random_time(datetime.fromisoformat(t["created_at"]), SNAPSHOT)
        new_tickets.append({"customer_phone": t["customer_phone"], "created_at": iso(created),
                            "channel": random.choices(CHANNELS, weights=CHANNEL_WEIGHTS)[0],
                            "message": random.choice(FOLLOW_UPS), "status": "open"})

# Edge case: a message from a number that has no orders.
new_tickets.append({"customer_phone": "9123456780", "created_at": iso(random_time(ticket_start, SNAPSHOT)),
                    "channel": "whatsapp", "message": "hi where is my order", "status": "open"})

# Ticket IDs follow time the same way: before the given tickets count down from T500, later count up from T503.
new_tickets.sort(key=lambda t: t["created_at"])
earliest_given_t = min(t[2] for t in GIVEN_TICKETS)
older_t = [t for t in new_tickets if t["created_at"] < earliest_given_t]
newer_t = [t for t in new_tickets if t["created_at"] >= earliest_given_t]
for i, t in enumerate(older_t):
    t["ticket_id"] = f"T{501 - len(older_t) + i}"
for i, t in enumerate(newer_t):
    t["ticket_id"] = f"T{503 + i}"

tickets = [dict(zip(TICKET_FIELDS, row)) for row in GIVEN_TICKETS] + new_tickets
tickets.sort(key=lambda t: int(t["ticket_id"][1:]))

# ---------- write ----------
for path, fields, rows in [("data/orders.csv", ORDER_FIELDS, orders), ("data/tickets.csv", TICKET_FIELDS, tickets)]:
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {path}: {len(rows)} rows")
