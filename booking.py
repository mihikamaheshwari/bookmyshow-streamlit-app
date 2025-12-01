# FINAL BookMyShow App — Fully Working with Cancel Feature + Dark UI + Correct Seat Types

import streamlit as st
import mysql.connector
import hashlib
from datetime import date

# -----------------------------------------
# DB CONFIG
# -----------------------------------------
DB = {
    "host": "localhost",
    "user": "root",
    "password": "mihi0987",
    "database": "movie",
    "port": 3306
}

st.set_page_config(page_title="BookMyShow", layout="wide")

# -----------------------------------------
# DARK THEME STYLES
# -----------------------------------------
st.markdown("""
<style>
body { background: #0f0f0f; color: white; font-family: 'Segoe UI'; }
.card {
    background: #1a1a1a; padding: 18px; border-radius: 14px;
    box-shadow: 0 8px 22px rgba(255,255,255,0.08); margin-bottom: 15px;
}
.event-title { font-weight: 700; color: #a78bfa; font-size: 18px; }
.event-cat { color: #9ca3af; font-size: 13px; }
.small-text { color: #9ca3af; font-size: 13px; }
</style>
""", unsafe_allow_html=True)

# -----------------------------------------
# DB HELPERS
# -----------------------------------------
def get_conn():
    return mysql.connector.connect(**DB)

def fetch_all(q, p=None):
    conn = get_conn()
    cur = conn.cursor(dictionary=True)
    cur.execute(q, p or ())
    rows = cur.fetchall()
    conn.close()
    return rows

def fetch_one(q, p=None):
    conn = get_conn()
    cur = conn.cursor(dictionary=True)
    cur.execute(q, p or ())
    row = cur.fetchone()
    conn.close()
    return row

def execute(q, p=None):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(q, p or ())
    conn.commit()
    conn.close()

def next_id(table, col):
    row = fetch_one(f"SELECT COALESCE(MAX({col}),0)+1 AS id FROM {table}")
    return row["id"]

# -----------------------------------------
# AUTH HELPERS
# -----------------------------------------
def hash_pw(p):
    return hashlib.sha256(p.encode()).hexdigest()

def get_user(email):
    return fetch_one("SELECT * FROM users WHERE Email=%s", (email,))

# Prices
PRICES = {"VIP": 800, "Premium": 500, "Regular": 300}

# -----------------------------------------
# SESSION DEFAULTS
# -----------------------------------------
defaults = {
    "user": None,
    "page": "login",
    "selected_event": None,
    "selected_show": None,
    "selected_seats": []
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

# -----------------------------------------
# HEADER
# -----------------------------------------
def top_header():
    st.markdown("## 🎟 BookMyShow — Events & Movies")
    if st.session_state.user:
        st.markdown(
            f"<div class='small-text'>Logged in as <b>{st.session_state.user['Name']}</b></div>",
            unsafe_allow_html=True
        )
    st.markdown("---")

# -----------------------------------------
# SIDEBAR
# -----------------------------------------
def menu():
    st.sidebar.title("Menu")

    if st.sidebar.button("🏠 Dashboard"):
        st.session_state.page = "dashboard"; st.rerun()
    if st.sidebar.button("🎭 Events"):
        st.session_state.page = "events"; st.rerun()
    if st.sidebar.button("🎟 Book Tickets"):
        st.session_state.page = "book"; st.rerun()
    if st.sidebar.button("📄 My Bookings"):
        st.session_state.page = "mybook"; st.rerun()
    if st.sidebar.button("💳 Payments"):
        st.session_state.page = "payments"; st.rerun()

    if st.sidebar.button("🚪 Logout"):
        st.session_state.user = None
        st.session_state.page = "login"
        st.rerun()

# -----------------------------------------
# LOGIN PAGE
# -----------------------------------------
def page_login():
    st.markdown("<div class='card'>", unsafe_allow_html=True)
    st.markdown("### 🔐 Login")

    email = st.text_input("Email")
    pw = st.text_input("Password", type="password")

    if st.button("Login"):
        u = get_user(email)
        if not u:
            st.error("User does not exist.")
        elif u["Password"] != hash_pw(pw):
            st.error("Incorrect password.")
        else:
            st.success("Login successful!")
            st.session_state.user = u
            st.session_state.page = "dashboard"
            st.rerun()

    if st.button("Create New Account"):
        st.session_state.page = "register"; st.rerun()

    st.markdown("</div>", unsafe_allow_html=True)

# -----------------------------------------
# REGISTER PAGE
# -----------------------------------------
def page_register():
    st.markdown("<div class='card'>", unsafe_allow_html=True)
    st.markdown("### 🆕 Register")

    name = st.text_input("Name")
    email = st.text_input("Email")
    phone = st.text_input("Phone")
    dob = st.date_input("DOB", value=date(2000, 1, 1))
    pw = st.text_input("Password", type="password")
    pw2 = st.text_input("Confirm Password", type="password")

    if st.button("Create Account"):
        if pw != pw2:
            st.error("Passwords do not match.")
        elif get_user(email):
            st.error("Email already registered.")
        else:
            uid = next_id("users", "UserID")
            execute(
                "INSERT INTO users VALUES (%s,%s,%s,%s,%s,%s)",
                (uid, name, email, phone, dob, hash_pw(pw))
            )
            st.success("Account created! Login now.")
            st.session_state.page = "login"; st.rerun()

    if st.button("Back to Login"):
        st.session_state.page = "login"; st.rerun()

    st.markdown("</div>", unsafe_allow_html=True)

# -----------------------------------------
# DASHBOARD
# -----------------------------------------
def page_dashboard():
    st.markdown("### 🎉 Dashboard")

    uid = st.session_state.user["UserID"]

    total_b = fetch_one("SELECT COUNT(*) AS c FROM bookings WHERE UserID=%s", (uid,))["c"]
    total_p = fetch_one("""
        SELECT COALESCE(SUM(Amount),0) AS t 
        FROM payments p 
        JOIN bookings b ON p.BookingID=b.BookingID
        WHERE b.UserID=%s AND p.Status='Success'
    """, (uid,))["t"]

    pending = fetch_one("""
        SELECT COUNT(*) AS c 
        FROM payments p 
        JOIN bookings b ON p.BookingID=b.BookingID
        WHERE b.UserID=%s AND p.Status='Pending'
    """, (uid,))["c"]

    a, b, c = st.columns(3)
    a.metric("Total Bookings", total_b)
    b.metric("Total Paid", f"₹{total_p}")
    c.metric("Pending Payments", pending)

    st.markdown("### Popular Events")
    events = fetch_all("SELECT * FROM events ORDER BY RAND() LIMIT 9")

    cols = st.columns(3)
    for i, ev in enumerate(events):
        with cols[i % 3]:
            st.markdown("<div class='card'>", unsafe_allow_html=True)
            st.markdown(f"<div class='event-title'>{ev['Title']}</div>", unsafe_allow_html=True)
            st.markdown(f"<div class='event-cat'>{ev['Category']}</div>", unsafe_allow_html=True)
            if st.button("Book", key=f"dash{ev['EventID']}"):
                st.session_state.selected_event = ev["EventID"]
                st.session_state.page = "book"; st.rerun()
            st.markdown("</div>", unsafe_allow_html=True)

# -----------------------------------------
# EVENTS PAGE
# -----------------------------------------
def page_events():
    st.markdown("### 🎭 All Events")

    rows = fetch_all("""
        SELECT e.EventID, e.Title, e.Category,
               v.VenueID, v.Name AS Venue, v.City,
               h.ShowDate, h.ShowTime
        FROM events e
        JOIN held_at h ON e.EventID=h.EventID
        JOIN venues v ON v.VenueID=h.VenueID
        ORDER BY h.ShowDate
    """)

    cols = st.columns(3)
    for i, ev in enumerate(rows):
        with cols[i % 3]:
            st.markdown("<div class='card'>", unsafe_allow_html=True)
            st.markdown(f"<div class='event-title'>{ev['Title']}</div>", unsafe_allow_html=True)
            st.markdown(f"<div class='event-cat'>{ev['Venue']} | {ev['City']}</div>",
                        unsafe_allow_html=True)
            st.markdown(
                f"<div class='small-text'>📅 {ev['ShowDate']} — {ev['ShowTime']}</div>",
                unsafe_allow_html=True,
            )
            if st.button("🎫 Book", key=f"evbtn{ev['EventID']}{i}"):
                st.session_state.selected_event = ev["EventID"]
                st.session_state.selected_show = ev["VenueID"]
                st.session_state.page = "book"; st.rerun()
            st.markdown("</div>", unsafe_allow_html=True)

# -----------------------------------------
# AUTO SEAT GENERATION (VIP, Premium, Regular)
# -----------------------------------------
def ensure_seats_for_venue(venue_id):

    existing = fetch_all("SELECT SeatID FROM seats WHERE VenueID=%s", (venue_id,))
    if existing:
        return  

    conn = get_conn()
    cur = conn.cursor()

    cur.execute("SELECT COALESCE(MAX(SeatID),0)+1 FROM seats")
    sid = cur.fetchone()[0]

    seat_layout = {
        "A": ("VIP", 15),
        "B": ("VIP", 15),
        "C": ("Premium", 18),
        "D": ("Premium", 18),
        "E": ("Regular", 20),
        "F": ("Regular", 20),
    }

    for row, (stype, count) in seat_layout.items():
        for num in range(1, count + 1):
            sn = f"{row}{num}"
            cur.execute(
                "INSERT INTO seats (SeatID, VenueID, SeatNumber, SeatType, Status) "
                "VALUES (%s,%s,%s,%s,'Available')",
                (sid, venue_id, sn, stype)
            )
            sid += 1

    conn.commit()
    conn.close()

# -----------------------------------------
# BOOKING PAGE
# -----------------------------------------
def page_book():

    if not st.session_state.selected_event:
        st.info("Select an event first.")
        return

    eid = st.session_state.selected_event
    ev = fetch_one("SELECT * FROM events WHERE EventID=%s", (eid,))
    st.markdown(f"### 🎟 Book Tickets — {ev['Title']}")

    shows = fetch_all("""
        SELECT h.VenueID, v.Name AS Venue, ShowDate, ShowTime
        FROM held_at h
        JOIN venues v ON v.VenueID=h.VenueID
        WHERE h.EventID=%s
    """, (eid,))

    labels = [f"{s['Venue']} | {s['ShowDate']} | {s['ShowTime']}" for s in shows]
    sel = st.selectbox("Select Show", labels)
    chosen = shows[labels.index(sel)]
    vid = chosen["VenueID"]

    st.session_state.selected_show = vid

    ensure_seats_for_venue(vid)
    seats = fetch_all("SELECT * FROM seats WHERE VenueID=%s ORDER BY SeatNumber", (vid,))

    st.markdown("### 💺 Select Seats")

    for rowletter in ["A", "B", "C", "D", "E", "F"]:
        row_seats = [s for s in seats if s["SeatNumber"].startswith(rowletter)]
        if not row_seats:
            continue

        st.write(f"**Row {rowletter}** ({row_seats[0]['SeatType']})")

        cols = st.columns(len(row_seats))
        for i, seat in enumerate(row_seats):
            sid = seat["SeatID"]
            status = seat["Status"]

            with cols[i]:
                if status == "Booked":
                    st.button(f"❌ {seat['SeatNumber']}", key=f"bk{sid}", disabled=True)
                elif sid in st.session_state.selected_seats:
                    if st.button(f"✅ {seat['SeatNumber']}", key=f"sel{sid}"):
                        st.session_state.selected_seats.remove(sid)
                        st.rerun()
                else:
                    if st.button(f"⭕ {seat['SeatNumber']}", key=f"av{sid}"):
                        st.session_state.selected_seats.append(sid)
                        st.rerun()

        st.write("---")

    if not st.session_state.selected_seats:
        st.info("Select seats to continue.")
        return

    selected_details = [s for s in seats if s["SeatID"] in st.session_state.selected_seats]
    total = sum(PRICES[s["SeatType"]] for s in selected_details)

    st.success("Selected: " + ", ".join([s["SeatNumber"] for s in selected_details]))
    st.markdown(f"### 💰 Total Amount: ₹{total}")

    col1, col2 = st.columns(2)

    # CASH PAYMENT
    with col1:
        if st.button("💰 Pay Cash at Venue"):
            try:
                conn = get_conn()
                cur = conn.cursor()

                for sid in st.session_state.selected_seats:
                    cur.execute(
                        "INSERT INTO bookings (UserID,EventID,SeatID,BookingDate,Status) "
                        "VALUES (%s,%s,%s,CURDATE(),'Confirmed')",
                        (st.session_state.user["UserID"], eid, sid)
                    )
                    cur.execute("SELECT LAST_INSERT_ID()")
                    bid = cur.fetchone()[0]

                    seat = next(s for s in seats if s["SeatID"] == sid)
                    amt = PRICES[seat["SeatType"]]

                    pid = next_id("payments", "PaymentID")
                    cur.execute(
                        "INSERT INTO payments VALUES (%s,%s,'Cash',%s,'Pending',NOW())",
                        (pid, bid, amt)
                    )

                conn.commit()
                conn.close()

                st.success("Booking Confirmed! Pay at venue.")
                st.session_state.selected_seats = []
                st.session_state.page = "mybook"; st.rerun()

            except Exception as e:
                st.error(f"Booking failed: {e}")

    # UPI PAYMENT
    with col2:
        if st.button("📱 Pay UPI"):
            try:
                conn = get_conn()
                cur = conn.cursor()

                for sid in st.session_state.selected_seats:

                    cur.execute(
                        "INSERT INTO bookings (UserID,EventID,SeatID,BookingDate,Status) "
                        "VALUES (%s,%s,%s,CURDATE(),'Confirmed')",
                        (st.session_state.user["UserID"], eid, sid)
                    )
                    cur.execute("SELECT LAST_INSERT_ID()")
                    bid = cur.fetchone()[0]

                    seat = next(s for s in seats if s["SeatID"] == sid)
                    amt = PRICES[seat["SeatType"]]

                    pid = next_id("payments", "PaymentID")
                    cur.execute(
                        "INSERT INTO payments VALUES (%s,%s,'UPI',%s,'Success',NOW())",
                        (pid, bid, amt)
                    )

                conn.commit()
                conn.close()

                st.success("Payment Successful!")
                st.session_state.selected_seats = []
                st.session_state.page = "mybook"; st.rerun()

            except Exception as e:
                st.error(f"UPI failed: {e}")

# -----------------------------------------
# PAYMENTS PAGE
# -----------------------------------------
def page_payments():
    st.markdown("## 💳 Payments History")

    uid = st.session_state.user["UserID"]

    rows = fetch_all("""
        SELECT b.BookingID, e.Title, s.SeatNumber, p.Amount, p.Mode,
               p.Status, p.Timestamp
        FROM bookings b
        JOIN payments p ON b.BookingID=p.BookingID
        JOIN seats s ON b.SeatID=s.SeatID
        JOIN events e ON b.EventID=e.EventID
        WHERE b.UserID=%s
        ORDER BY p.Timestamp DESC
    """, (uid,))

    for r in rows:
        st.markdown("<div class='card'>", unsafe_allow_html=True)
        st.markdown(f"### 🎟 {r['Title']} — {r['SeatNumber']}")
        st.write(f"Amount: ₹{r['Amount']}")
        st.write(f"Mode: {r['Mode']}")
        st.write(f"Status: {r['Status']}")
        st.write(f"At: {r['Timestamp']}")
        st.markdown("</div>", unsafe_allow_html=True)

# -----------------------------------------
# MY BOOKINGS WITH CANCEL FEATURE
# -----------------------------------------
def page_mybook():
    st.markdown("## 📄 My Bookings")

    uid = st.session_state.user["UserID"]

    rows = fetch_all("""
        SELECT b.BookingID, e.Title, s.SeatNumber, s.SeatType,
               b.BookingDate, b.Status AS BookingStatus,
               p.Amount, p.Mode, p.Status AS PayStatus
        FROM bookings b
        JOIN seats s ON b.SeatID=s.SeatID
        JOIN events e ON b.EventID=e.EventID
        JOIN payments p ON b.BookingID=p.BookingID
        WHERE b.UserID=%s
        ORDER BY b.BookingID DESC
    """, (uid,))

    for r in rows:
        st.markdown("<div class='card'>", unsafe_allow_html=True)

        st.markdown(f"### 🎫 {r['Title']} — Seat {r['SeatNumber']}")
        st.write(f"Seat Type: {r['SeatType']}")
        st.write(f"Booking Date: {r['BookingDate']}")
        st.write(f"Amount: ₹{r['Amount']}")
        st.write(f"Payment: {r['Mode']} ({r['PayStatus']})")
        st.write(f"Booking Status: {r['BookingStatus']}")

        if r["BookingStatus"] != "Cancelled":
            if st.button(f"❌ Cancel Booking {r['BookingID']}", key=f"c{r['BookingID']}"):
                try:
                    execute(f"CALL CancelBooking({r['BookingID']})")
                    st.success("Booking cancelled successfully.")
                    st.rerun()
                except Exception as e:
                    st.error(f"Cancel failed: {e}")
        else:
            st.warning("Already cancelled.")

        st.markdown("</div>", unsafe_allow_html=True)

# -----------------------------------------
# ROUTER
# -----------------------------------------
def router():
    top_header()

    if not st.session_state.user:
        if st.session_state.page == "register":
            page_register()
        else:
            page_login()
        return

    menu()

    if st.session_state.page == "dashboard":
        page_dashboard()
    elif st.session_state.page == "events":
        page_events()
    elif st.session_state.page == "book":
        page_book()
    elif st.session_state.page == "payments":
        page_payments()
    elif st.session_state.page == "mybook":
        page_mybook()
    else:
        st.write("Page not found.")

router()
