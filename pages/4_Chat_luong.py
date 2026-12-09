import streamlit as st
from db.database import query_df
from services import quality as Q
from ui import require_role, show_error

st.set_page_config(page_title="Chất lượng", layout="wide")
require_role("Nhân viên QC")
st.title("M5 Chất lượng")

tab1, tab2, tab3 = st.tabs(["Ghi phiếu kiểm tra", "Phân tích lỗi", "Cảnh báo"])

with tab1:
    st.subheader("Ghi phiếu kiểm tra")
    lsx_list = query_df(
        "SELECT ma_lsx FROM lenh_san_xuat WHERE trang_thai NOT IN ('Mới tạo','Đã lập lịch','Đã phát lệnh')"
    ).ma_lsx.tolist()
    if not lsx_list:
        st.info("Chưa có lệnh đang sản xuất")
    else:
        with st.form("form_qc"):
            m = st.selectbox("Lệnh", lsx_list)
            tram = st.selectbox("Trạm", ["T1","T2","T3","T4","T5"])
            so_mau = st.number_input("Số mẫu", min_value=1, value=10)
            so_dat = st.number_input("Số đạt", min_value=0, value=10)
            ma_loi_list = query_df("SELECT ma_loi, ten_loi FROM ma_loi").values.tolist()
            ma_loi_opt = {f"{r[0]} – {r[1]}": r[0] for r in ma_loi_list}
            loi_chon = st.selectbox("Mã lỗi (nếu có)", ["(không có)"] + list(ma_loi_opt.keys()))
            so_loi = st.number_input("Số lỗi", min_value=0, value=0)
            if st.form_submit_button("Lưu phiếu"):
                ma_loi = None if loi_chon == "(không có)" else ma_loi_opt[loi_chon]
                if show_error(Q.record_inspection, m, tram, so_mau, so_dat,
                              ma_loi, so_loi) is not None:
                    st.success("Đã ghi phiếu")

with tab2:
    st.subheader("Pareto lỗi")
    df_pareto = Q.pareto_defects()
    if df_pareto.empty:
        st.info("Chưa có dữ liệu lỗi")
    else:
        st.dataframe(df_pareto, use_container_width=True, hide_index=True)
        try:
            import plotly.graph_objects as go
            fig = go.Figure()
            fig.add_bar(x=df_pareto.ma_loi, y=df_pareto.so_luong, name="Số lỗi")
            fig.add_scatter(x=df_pareto.ma_loi, y=df_pareto.ty_le_tich_luy * 100,
                           name="Tích lũy %", yaxis="y2", mode="lines+markers")
            fig.add_hline(y=80, yref="y2", line_dash="dot", annotation_text="80%")
            fig.update_layout(yaxis2=dict(overlaying="y", side="right", range=[0, 110]))
            st.plotly_chart(fig, use_container_width=True)
        except ImportError:
            st.info("Cài plotly để xem biểu đồ: pip install plotly")

    st.subheader("Tỷ lệ lỗi theo trạm")
    st.dataframe(Q.defect_rate_by_station(), use_container_width=True, hide_index=True)

with tab3:
    st.subheader("Cảnh báo chất lượng (> 5%)")
    alerts = Q.quality_alerts()
    if alerts.empty:
        st.success("Không có trạm nào vượt ngưỡng 5%")
    else:
        st.warning(f"{len(alerts)} trạm vượt ngưỡng!")
        st.dataframe(alerts, use_container_width=True, hide_index=True)