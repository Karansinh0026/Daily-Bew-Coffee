# app.py: "Where is my order?" tool for the Daily Brew support team.
# Run from part_c/:  streamlit run app.py
# Everything above main() is plain logic (SQLite queries, flags, reply templates) and is imported by
# test_app.py. main() is the Streamlit UI and only runs under `streamlit run`.
import csv, re, sqlite3
from datetime import datetime, time, timedelta

import streamlit as st

ORDERS_CSV = "data/orders.csv"
TICKETS_CSV = "data/tickets.csv"
OVERDUE_DAYS = 7

# ---------- database ----------
def build_db(orders_csv=ORDERS_CSV, tickets_csv=TICKETS_CSV):
    """Load both CSVs into an in-memory SQLite database with the indexes support searches need."""
    # check_same_thread=False: Streamlit reruns the script on different threads; we only read.
    db = sqlite3.connect(":memory:", check_same_thread=False)
    db.row_factory = sqlite3.Row
    db.executescript("""
        CREATE TABLE orders (
            order_id TEXT PRIMARY KEY,   -- PRIMARY KEY gives order_id its own unique index
            customer_phone TEXT, customer_name TEXT, created_at TEXT, status TEXT,
            courier TEXT, awb TEXT, pincode TEXT, items TEXT, total INTEGER);
        CREATE INDEX idx_orders_awb ON orders (awb);
        -- one index serves "all orders for this phone, newest first": find the phone, read backwards
        CREATE INDEX idx_orders_phone_created ON orders (customer_phone, created_at);
        CREATE TABLE tickets (
            ticket_id TEXT PRIMARY KEY, customer_phone TEXT, created_at TEXT,
            channel TEXT, message TEXT, status TEXT);
    """)
    # created_at is stored as ISO text (2026-11-20T10:12:00), which sorts in time order.
    with open(orders_csv, encoding="utf-8", newline="") as f:
        db.executemany("INSERT INTO orders VALUES (:order_id, :customer_phone, :customer_name, "
                       ":created_at, :status, :courier, :awb, :pincode, :items, :total)", csv.DictReader(f))
    with open(tickets_csv, encoding="utf-8", newline="") as f:
        db.executemany("INSERT INTO tickets VALUES (:ticket_id, :customer_phone, :created_at, "
                       ":channel, :message, :status)", csv.DictReader(f))
    return db

def data_snapshot(db):
    """Latest timestamp in the data: the default 'as of' time for the flags."""
    row = db.execute("SELECT MAX(ts) FROM (SELECT created_at AS ts FROM orders "
                     "UNION ALL SELECT created_at FROM tickets)").fetchone()
    return datetime.fromisoformat(row[0])

# ---------- 1. search ----------
def find_customer_phone(db, query):
    """Work out whether the query is a phone number, order ID or AWB.
    Returns (phone, matched_by), or (None, None) if nothing matches."""
    q = re.sub(r"[\s\-]", "", query).upper()  # ignore spaces and dashes; IDs are upper case
    if re.fullmatch(r"(\+?91)?[6-9]\d{9}", q):  # Indian mobile number, with or without +91
        return q[-10:], "phone"
    row = db.execute("SELECT customer_phone FROM orders WHERE order_id = ?", (q,)).fetchone()
    if row:
        return row["customer_phone"], "order ID"
    row = db.execute("SELECT customer_phone FROM orders WHERE awb = ?", (q,)).fetchone()
    if row:
        return row["customer_phone"], "AWB"
    return None, None

def customer_orders(db, phone):
    """All of a customer's orders, newest first (uses idx_orders_phone_created)."""
    return db.execute("SELECT * FROM orders WHERE customer_phone = ? ORDER BY created_at DESC",
                      (phone,)).fetchall()

def latest_order(db, phone):
    return db.execute("SELECT * FROM orders WHERE customer_phone = ? ORDER BY created_at DESC LIMIT 1",
                      (phone,)).fetchone()

# ---------- 3. flags ----------
def overdue_cutoff(as_of):
    return (as_of - timedelta(days=OVERDUE_DAYS)).isoformat(timespec="seconds")

def is_overdue(order, as_of):
    """Shipped more than 7 days ago and still not delivered.
    There is no shipped_at column, so created_at stands in for the ship date. An order ships after
    it is created, so this can flag an order a day or two early, but it never misses one."""
    return order["status"] == "shipped" and order["created_at"] < overdue_cutoff(as_of)

def overdue_orders(db, as_of):
    return db.execute("SELECT * FROM orders WHERE status = 'shipped' AND created_at < ? "
                      "ORDER BY created_at", (overdue_cutoff(as_of),)).fetchall()

def open_ticket_counts(db):
    """{phone: number of open tickets} for every customer with at least one open ticket."""
    rows = db.execute("SELECT customer_phone, COUNT(*) AS n FROM tickets WHERE status = 'open' "
                      "GROUP BY customer_phone").fetchall()
    return {r["customer_phone"]: r["n"] for r in rows}

def repeat_open_ticket_customers(db):
    """Customers with more than 1 open ticket, most open tickets first."""
    return sorted(((phone, n) for phone, n in open_ticket_counts(db).items() if n > 1),
                  key=lambda pair: -pair[1])

# ---------- 2. open tickets + suggested replies ----------
def open_tickets(db):
    return db.execute("SELECT * FROM tickets WHERE status = 'open' ORDER BY created_at").fetchall()

def suggested_reply(order, as_of):
    """Template reply based on the latest order's status. No LLM. Never promises a refund or a
    delivery date: support checks those with the courier or finance first."""
    if order is None:
        return ("Hi! Thanks for reaching out. We couldn't find an order linked to this phone number. "
                "Could you share your order ID (it starts with DB) so we can check?")
    name = order["customer_name"].split()[0]
    oid, courier, awb = order["order_id"], order["courier"], order["awb"]
    if order["status"] == "packed":
        return (f"Hi {name}, thanks for reaching out! Your order {oid} ({order['items']}) is packed "
                "and will be handed to the courier soon. We'll share the tracking number as soon as it ships.")
    if order["status"] == "shipped":
        reply = (f"Hi {name}, your order {oid} has been shipped with {courier}. Your tracking number "
                 f"(AWB) is {awb}, and you can track it on the {courier} website.")
        if is_overdue(order, as_of):
            reply += (" We're sorry it's taking longer than usual. We're checking with the courier "
                      "and will update you.")
        return reply
    if order["status"] == "delivered":
        return (f"Hi {name}, our records show your order {oid} was delivered by {courier} (AWB {awb}). "
                "If you haven't received it, or something was wrong with it, please reply here and "
                "we'll look into it with the courier.")
    if order["status"] == "returned":
        return (f"Hi {name}, your order {oid} was returned to us by the courier. Could you please "
                "confirm your delivery address and a good time to reach you? Our team will check the "
                "details and get back to you on the next steps.")
    return f"Hi {name}, thanks for reaching out about order {oid}. We're checking and will get back to you."

# ---------- UI ----------
@st.cache_resource
def get_db():
    return build_db()  # built once per app start

def order_table(orders, as_of):
    return [{"Flag": "⚠️ shipped >7 days" if is_overdue(o, as_of) else "",
             "Order": o["order_id"], "Created": o["created_at"].replace("T", " "),
             "Status": o["status"], "Courier": o["courier"], "AWB": o["awb"],
             "Items": o["items"], "Total (₹)": o["total"], "Pincode": o["pincode"]} for o in orders]

def main():
    st.set_page_config(page_title="Where is my order? | Daily Brew", layout="wide")
    db = get_db()
    snapshot = data_snapshot(db)

    st.sidebar.header("Settings")
    day = st.sidebar.date_input("Flags as of (end of day)", value=snapshot.date())
    as_of = datetime.combine(day, time(23, 59, 59))
    st.sidebar.caption(f"Data snapshot: {snapshot:%d %b %Y %H:%M}. 'Shipped >7 days' is measured "
                       "from created_at, because the data has no shipped_at column.")
    open_counts = open_ticket_counts(db)

    st.title("☕ Where is my order?")
    tab_search, tab_tickets, tab_flags = st.tabs(["🔎 Search", "📨 Open tickets", "🚩 Flags"])

    with tab_search:
        query = st.text_input("Phone number, order ID or AWB", placeholder="e.g. 9876500011, DB10231, DL883201")
        if query.strip():
            phone, matched_by = find_customer_phone(db, query)
            orders = customer_orders(db, phone) if phone else []
            if not orders:
                st.warning(f"No orders found for '{query}'.")
            else:
                st.subheader(f"{orders[0]['customer_name']} · {phone}")
                st.caption(f"Matched by {matched_by} · {len(orders)} orders, newest first")
                if open_counts.get(phone, 0) > 1:
                    st.error(f"⚠️ This customer has {open_counts[phone]} open tickets.")
                st.dataframe(order_table(orders, as_of), hide_index=True)

    with tab_tickets:
        tickets = open_tickets(db)
        st.caption(f"{len(tickets)} open tickets, oldest first. Edit the suggested reply before sending.")
        for t in tickets:
            order = latest_order(db, t["customer_phone"])
            name = order["customer_name"] if order else "Unknown customer"
            badges = []
            if open_counts.get(t["customer_phone"], 0) > 1:
                badges.append(f"⚠️ {open_counts[t['customer_phone']]} open tickets")
            if order and is_overdue(order, as_of):
                badges.append("⚠️ shipped >7 days")
            label = f"{t['ticket_id']} · {name} · {t['channel']} · {t['created_at'].replace('T', ' ')}"
            with st.expander(label + ("  " + "  ".join(badges) if badges else "")):
                st.markdown(f"**Customer says:** \"{t['message']}\"")
                if order:
                    st.markdown(f"**Latest order:** {order['order_id']} · **{order['status']}** · "
                                f"{order['created_at'].replace('T', ' ')} · {order['items']} · ₹{order['total']}"
                                + (f" · {order['courier']} {order['awb']}" if order["awb"] else ""))
                else:
                    st.markdown(f"**Latest order:** none found for {t['customer_phone']}")
                reply = st.text_area("Suggested reply (editable)", value=suggested_reply(order, as_of),
                                     key=f"reply_{t['ticket_id']}", height=110)
                if st.button("Send", key=f"send_{t['ticket_id']}"):
                    st.success(f"Demo only, nothing was sent. This text would go to the customer on "
                               f"{t['channel']}:\n\n{reply}")

    with tab_flags:
        overdue = overdue_orders(db, as_of)
        st.subheader(f"Shipped more than {OVERDUE_DAYS} days ago, still not delivered ({len(overdue)})")
        st.caption(f"As of {as_of:%d %b %Y %H:%M}, using created_at as the ship date (no shipped_at column).")
        st.dataframe([{"Order": o["order_id"], "Customer": o["customer_name"], "Phone": o["customer_phone"],
                       "Created": o["created_at"].replace("T", " "),
                       "Days since created": (as_of - datetime.fromisoformat(o["created_at"])).days,
                       "Courier": o["courier"], "AWB": o["awb"]} for o in overdue],
                     hide_index=True)
        repeat = repeat_open_ticket_customers(db)
        st.subheader(f"Customers with more than 1 open ticket ({len(repeat)})")
        rows = []
        for phone, n in repeat:
            o = latest_order(db, phone)
            rows.append({"Customer": o["customer_name"] if o else "Unknown", "Phone": phone, "Open tickets": n,
                         "Latest order": o["order_id"] if o else "", "Status": o["status"] if o else ""})
        st.dataframe(rows, hide_index=True)

if __name__ == "__main__":
    main()
