import streamlit as st
from db.database import query_df
from services import execution as E
from services import planning as P
from ui import require_role, show_error

st.set_page_config(page_title="Thực thi & WIP", layout="wide")
require_role("Công nhân vận hành")
st.title("M3 Thực thi & WIP")

tab1, tab2, tab3 = st.tabs(["WIP", "Báo cáo công đoạn", "Truy xuất"])

with tab1:
    st.subheader("Bán thành phẩm đang trên dây chuyền")
    st.dataframe(E.wip_status(), use_container_width=True, hide_index=True)
    if st.button("🔄 Làm mới"):
        st.rerun()

with tab2:
    st.subheader("Báo cáo thủ công")
    lsx_list = query_df(
        "SELECT ma_lsx FROM lenh_san_xuat WHERE trang_thai IN (?,?)",
        (P.DA_PHAT_LENH, P.DANG_SX)
    ).ma_lsx.tolist()
    if not lsx_list:
        st.info("Không có lệnh đang sản xuất")
    else:
        m = st.selectbox("Lệnh sản xuất", lsx_list)
        tram = E.next_station(m)
        st.write(f"Trạm tiếp theo: **{tram}**")
        col1, col2 = st.columns(2)
        if col1.button("Bắt đầu công đoạn") and tram:
            show_error(E.start_operation, m, tram)
            st.rerun()
        log = query_df(
            "SELECT id FROM nhat_ky_cong_doan WHERE ma_lsx = ? AND ma_tram = ?"
            " AND thoi_diem_ket_thuc IS NULL",
            (m, tram or "")
        )
        if not log.empty:
            so_dat = st.number_input("Số đạt", min_value=0, value=0)
            so_loi = st.number_input("Số lỗi", min_value=0, value=0)
            if col2.button("Kết thúc công đoạn"):
                show_error(E.finish_operation, int(log.id.iloc[0]), so_dat, so_loi)
                st.rerun()

with tab3:
    st.subheader("Truy xuất nguồn gốc")
    t1, t2 = st.tabs(["Truy xuất xuôi (theo lệnh)", "Truy xuất ngược (theo lô)"])
    with t1:
        all_lsx = query_df("SELECT ma_lsx FROM lenh_san_xuat ORDER BY ma_lsx").ma_lsx.tolist()
        if all_lsx:
            m2 = st.selectbox("Lệnh sản xuất", all_lsx, key="trace_lsx")
            result = E.trace_order(m2)
            for key, df in result.items():
                st.write(f"**{key}**")
                st.dataframe(df, use_container_width=True, hide_index=True)
    with t2:
        lots = query_df("SELECT ma_lo FROM lo_vat_tu ORDER BY ma_lo").ma_lo.tolist()
        if lots:
            lo = st.selectbox("Mã lô vật tư", lots)
            st.dataframe(E.trace_lot(lo), use_container_width=True, hide_index=True)