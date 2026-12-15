import streamlit as st
from services.kpi import kpi_summary, export_erp_report
from services.equipment import production_window, oee_all
from ui import require_role
import tempfile, os

st.set_page_config(page_title="Dashboard KPI", layout="wide")
require_role("Quản đốc")
st.title("M6 Dashboard & KPI")

kpi = kpi_summary()

# ── Hàng KPI tổng quan ───────────────────────────────────────────────────────
c1, c2, c3, c4, c5 = st.columns(5)
by_status = kpi["lenh_theo_trang_thai"]
tong_lenh = sum(by_status.values())
c1.metric("Tổng lệnh SX", tong_lenh)
c2.metric("Thành phẩm đạt", kpi["thanh_pham_dat"])
ty_loi = kpi["ty_le_loi"]
c3.metric("Tỷ lệ lỗi", f"{ty_loi*100:.1f}%" if ty_loi is not None else "—")
dung_han = kpi["ty_le_dung_han"]
c4.metric("Tỷ lệ đúng hạn", f"{dung_han*100:.1f}%" if dung_han is not None else "—")
lt = kpi["lead_time_tb_phut"]
c5.metric("Lead time TB (phút)", f"{lt:.0f}" if lt is not None else "—")

st.divider()

# ── Lệnh theo trạng thái ─────────────────────────────────────────────────────
col_a, col_b = st.columns(2)
with col_a:
    st.subheader("Lệnh theo trạng thái")
    for tt, n in by_status.items():
        st.write(f"- **{tt}**: {n}")

# ── OEE tổng hợp ─────────────────────────────────────────────────────────────
with col_b:
    tu, den = production_window()
    if tu:
        st.subheader("OEE các trạm")
        st.dataframe(oee_all(tu, den), use_container_width=True, hide_index=True)

st.divider()

# ── Xuất ERP ─────────────────────────────────────────────────────────────────
st.subheader("Xuất báo cáo ERP")
if st.button("📥 Tạo file CSV"):
    with tempfile.NamedTemporaryFile(suffix=".csv", delete=False) as f:
        path = f.name
    export_erp_report(path)
    with open(path, "rb") as f:
        st.download_button(
            label="Tải xuống CSV",
            data=f.read(),
            file_name="erp_report.csv",
            mime="text/csv",
        )
    os.unlink(path)