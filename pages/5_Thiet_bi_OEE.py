import streamlit as st
from services.equipment import downtime_summary, production_window, oee_all
from ui import require_role

st.set_page_config(page_title="Thiết bị & OEE", layout="wide")
require_role("Quản đốc")
st.title("M5 Thiết bị & OEE")

tu, den = production_window()
if tu is None:
    st.info("Chưa có dữ liệu sản xuất.")
    st.stop()

tab1, tab2 = st.tabs(["OEE theo trạm", "Phân tích dừng máy"])

with tab1:
    st.subheader(f"OEE từ {tu[:16]} đến {den[:16]}")
    df_oee = oee_all(tu, den)
    st.dataframe(df_oee, use_container_width=True, hide_index=True)

with tab2:
    st.subheader("Tổng phút dừng theo trạm & nguyên nhân")
    df_dt = downtime_summary()
    if df_dt.empty:
        st.info("Không có dữ liệu dừng máy.")
    else:
        st.dataframe(df_dt, use_container_width=True, hide_index=True)
