import streamlit as st
import pandas as pd
import plotly.express as px
import requests
from datetime import datetime

# ตั้งค่าหน้าแอป
st.set_page_config(page_title="Ultimate Bitkub Trader & Tax", layout="wide")

# --- Function: ดึงราคาจาก Bitkub ---
def get_bitkub_price(symbol="THB_BTC"):
    try:
        url = "https://api.bitkub.com/api/market/ticker"
        response = requests.get(url)
        data = response.json()
        return data[symbol]['last']
    except:
        return None

# --- Function: บันทึกข้อมูล ---
def save_trade(data):
    df = pd.DataFrame([data])
    try:
        history = pd.read_csv('trade_history_v2.csv')
        history = pd.concat([history, df], ignore_index=True)
    except FileNotFoundError:
        history = df
    history.to_csv('trade_history_v2.csv', index=False)

st.title("📊 Bitkub Dashboard: Profit, Risk & Tax")

# --- Sidebar: Live Price & Tax Setting ---
st.sidebar.header("⚙️ Settings")
symbol_choice = st.sidebar.selectbox("เลือกเหรียญเพื่อดูราคา", ["THB_BTC", "THB_ETH", "THB_KUB", "THB_XRP", "THB_DOGE"])
live_price = get_bitkub_price(symbol_choice)

tax_rate = st.sidebar.slider("ภาษีหัก ณ ที่จ่าย (%)", 0, 15, 15) / 100

if live_price:
    st.sidebar.success(f"ราคา {symbol_choice}: {live_price:,.2f} THB")
else:
    st.sidebar.error("ไม่สามารถดึงราคาได้")

# --- Main App Tabs ---
tab1, tab2 = st.tabs(["💰 เครื่องมือคำนวณกำไรและภาษี", "📜 ประวัติและการเติบโต"])

with tab1:
    col_in, col_res = st.columns([1.2, 2])
    
    with col_in:
        st.subheader("🛠️ ตั้งค่าการเทรด")
        entry_p = st.number_input("ราคาเข้าซื้อ (Entry)", value=float(live_price) if live_price else 0.0)
        amount = st.number_input("จำนวนเหรียญ (Amount)", value=1.0)
        exit_p = st.number_input("ราคาเป้าหมาย (Take Profit)", value=entry_p * 1.1)
        stop_p = st.number_input("จุดตัดขาดทุน (Stop Loss)", value=entry_p * 0.95)
        
        fee_pct = 0.25 / 100
        cost = entry_p * amount
        gross_profit = (exit_p - entry_p) * amount
        total_fee = (entry_p * amount * fee_pct) + (exit_p * amount * fee_pct)
        net_profit_before_tax = gross_profit - total_fee
        
        # คำนวณภาษี (คิดจากกำไรสุทธิที่เป็นบวกเท่านั้น)
        tax_amount = max(0, net_profit_before_tax * tax_rate)
        final_profit = net_profit_before_tax - tax_amount
        
        # Risk / Reward Ratio
        risk = entry_p - stop_p
        reward = exit_p - entry_p
        rr_ratio = reward / risk if risk > 0 else 0

    with col_res:
        st.subheader("📈 วิเคราะห์กำไรสุทธิ")
        
        # Metric Display
        c1, c2, c3 = st.columns(3)
        c1.metric("กำไรหลังภาษี", f"{final_profit:,.2f}", f"{((final_profit/cost)*100 if cost > 0 else 0):,.2f}%")
        c2.metric("ภาษีที่ต้องจ่าย", f"{tax_amount:,.2f}")
        c3.metric("R/R Ratio", f"{rr_ratio:.2f}")

        # กราฟแท่งเปรียบเทียบ Profit vs Tax vs Fee
        if cost > 0:
            comparison_df = pd.DataFrame({
                'Category': ['กำไรสุทธิ', 'ภาษี', 'ค่าธรรมเนียม'],
                'Amount': [max(0, final_profit), tax_amount, total_fee]
            })
            fig = px.bar(comparison_df, x='Category', y='Amount', color='Category', 
                         title="สรุปค่าใช้จ่ายและกำไร")
            st.plotly_chart(fig, use_container_width=True)

        if st.button("🚀 บันทึกประวัติการเทรดนี้"):
            save_trade({
                "Timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"),
                "Symbol": symbol_choice,
                "Entry": entry_p,
                "Exit": exit_p,
                "StopLoss": stop_p,
                "NetProfit": final_profit,
                "Tax": tax_amount
            })
            st.success("บันทึกเรียบร้อยแล้ว!")

with tab2:
    st.subheader("📜 ประวัติการเทรดย้อนหลัง")
    try:
        history = pd.read_csv('trade_history_v2.csv')
        
        # กราฟกำไรสะสม (Cumulative Profit)
        history['CumProfit'] = history['NetProfit'].cumsum()
        fig_line = px.area(history, x='Timestamp', y='CumProfit', title="พอร์ตการลงทุนสะสม (หลังหักภาษี)")
        st.plotly_chart(fig_line, use_container_width=True)
        
        st.dataframe(history.sort_values(by="Timestamp", ascending=False), use_container_width=True)
        
    except FileNotFoundError:
        st.warning("ยังไม่มีประวัติการบันทึก")
