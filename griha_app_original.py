import streamlit as st
import pandas as pd
import sqlite3
import datetime
import plotly.express as px
import qrcode
from io import BytesIO
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import StandardScaler

st.set_page_config(page_title="Griha Jyoti AI", layout="wide")

# ================= DATABASE =================
conn = sqlite3.connect("griha_users.db", check_same_thread=False)
c = conn.cursor()

c.execute("""
CREATE TABLE IF NOT EXISTS users(
name TEXT,
phone TEXT,
age INTEGER,
date TEXT
)
""")

c.execute("""
CREATE TABLE IF NOT EXISTS payments(
name TEXT,
amount REAL,
date TEXT,
remaining REAL
)
""")

conn.commit()

# ================= USER REGISTRATION =================
if "user" not in st.session_state:

    st.title("🏠 Griha Jyoti AI")
    st.subheader("User Registration")

    name = st.text_input("Name")
    phone = st.text_input("Phone")
    age = st.number_input("Age",18,100)

    if st.button("Enter Platform"):

        if name and phone:
            now = datetime.datetime.now()

            c.execute(
            "INSERT INTO users VALUES(?,?,?,?)",
            (name,phone,age,now)
            )

            conn.commit()

            st.session_state["user"] = name

            st.success("Registration Successful")
            st.rerun()
        else:
            st.warning("Please fill all details")

    st.stop()

# ================= LOAD DATA =================
df = pd.read_csv("train copy.csv")

features = ['GrLivArea','BedroomAbvGr','FullBath','OverallQual','YearBuilt']

X = df[features].fillna(df[features].mean())
y = df['SalePrice']

scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)

model = RandomForestRegressor(n_estimators=100, random_state=42)
model.fit(X_scaled,y)

# ================= SIDEBAR =================
st.sidebar.title("Property Details")

area = st.sidebar.number_input("Living Area",100,10000,1500)
bed = st.sidebar.number_input("Bedrooms",1,10,3)
bath = st.sidebar.number_input("Bathrooms",1,5,2)
quality = st.sidebar.number_input("Build Quality (1-10)",1,10,7)
year = st.sidebar.number_input("Year Built",1900,2025,2015)

city = st.sidebar.selectbox(
"City",
["Delhi","Mumbai","Bangalore","Patna","Chandigarh"]
)

# ================= CITY FACTOR =================
city_factor = {
"Delhi":1.6,
"Mumbai":2.0,
"Bangalore":1.4,
"Patna":0.7,
"Chandigarh":1.2
}

# ================= PRICE =================
st.header("AI Property Price Prediction")

data = pd.DataFrame(
[[area,bed,bath,quality,year]],
columns=features
)

scaled = scaler.transform(data)
base_price = model.predict(scaled)[0]

price = base_price * city_factor[city]

st.success(f"Estimated Price: ₹{price:,.0f}")

# ================= GRAPH =================
fig = px.bar(
x=["Estimated Price"],
y=[price],
title="Property Price"
)

st.plotly_chart(fig)

# ================= NEGOTIATION =================
st.header("Negotiation System")

budget = st.number_input("Enter Your Budget (₹)",0)

if budget > 0:

    if budget >= price * 0.95:
        st.success("🎉 Deal Possible")

    elif budget >= price * 0.80:
        st.warning("⚠ Negotiation Possible")

    else:
        st.error("❌ Budget Too Low")

# ================= EMI =================
st.header("Loan & EMI Calculator")

banks = {
"SBI":8.4,
"HDFC":8.6,
"ICICI":8.7,
"Axis":8.8
}

bank = st.selectbox("Select Bank", list(banks.keys()))
interest = banks[bank]

years = st.number_input("Loan Duration (Years)",1,30,20)

P = price
r = interest/(12*100)
n = years*12

emi = (P*r*(1+r)**n)/((1+r)**n-1)

st.write("Monthly EMI:",f"₹{emi:,.0f}")
st.write("Yearly Payment:",f"₹{emi*12:,.0f}")

# ================= PAYMENT =================
st.header("UPI Payment")

upi_id = "7546002635@ybl"
st.write("UPI ID:",upi_id)

payment = st.number_input("Enter Payment Amount (₹)",0)

# 🔥 Dynamic QR based on amount
if payment > 0:

    upi_link = f"upi://pay?pa={upi_id}&pn=GrihaJyotiAI&am={payment}&cu=INR"

    qr = qrcode.make(upi_link)

    buf = BytesIO()
    qr.save(buf)

    st.image(buf.getvalue(),width=250)

    st.success(f"QR Generated for ₹{payment}")

else:
    st.info("Enter amount to generate QR")

# ================= CONFIRM PAYMENT =================
if st.button("Confirm Payment"):

    remaining = price - payment
    date = datetime.datetime.now()

    c.execute(
    "INSERT INTO payments VALUES(?,?,?,?)",
    (st.session_state["user"],payment,date,remaining)
    )

    conn.commit()

    st.success("Payment Successful")

    st.download_button(
    "Download Bill",
    data=f"""
PAYMENT RECEIPT

Customer : {st.session_state['user']}
Amount Paid : ₹{payment}
Date : {date}

Remaining Amount : ₹{remaining}

UPI : {upi_id}
""",
    file_name="receipt.txt"
    )

# ================= HISTORY =================
st.subheader("Your Payment History")

history = pd.read_sql_query(
"SELECT * FROM payments WHERE name=?",
conn,
params=(st.session_state["user"],)
)

st.dataframe(history)

# ================= ADMIN =================
st.sidebar.title("Admin Panel")

password = st.sidebar.text_input("Admin Password", type="password")

if password == "admin123":

    st.sidebar.success("Admin Access Granted")

    users = pd.read_sql_query("SELECT * FROM users",conn)

    st.header("Admin Dashboard")
    st.dataframe(users)