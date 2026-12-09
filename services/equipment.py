from db.database import execute, query_df
from services.common import to_dt, now_str


def record_downtime(ma_tb, bat_dau, ket_thuc, ma_nguyen_nhan, ma_lsx=None, ghi_chu=None):
    if to_dt(ket_thuc) <= to_dt(bat_dau):
        raise ValueError("Thời điểm kết thúc dừng máy phải sau thời điểm bắt đầu")
    return execute(
        """INSERT INTO dung_may
           (ma_tb, ma_lsx, thoi_diem_bat_dau, thoi_diem_ket_thuc, ma_nguyen_nhan, ghi_chu)
           VALUES (?,?,?,?,?,?)""",
        (ma_tb, ma_lsx, bat_dau, ket_thuc, ma_nguyen_nhan, ghi_chu)
    )


def calc_oee(ma_tram, tu_ngay, den_ngay):
    from datetime import datetime

    start_dt = datetime.fromisoformat(tu_ngay)
    end_dt = datetime.fromisoformat(den_ngay)
    total_phut = (end_dt - start_dt).total_seconds() / 60

    # Availability
    tb_rows = query_df("SELECT ma_tb FROM thiet_bi WHERE ma_tram=?", (ma_tram,))
    if tb_rows.empty:
        downtime = 0.0
    else:
        ma_tbs = tuple(tb_rows["ma_tb"].tolist())
        ph = ",".join("?" * len(ma_tbs))
        rows = query_df(
            f"""SELECT thoi_diem_bat_dau, thoi_diem_ket_thuc FROM dung_may
                WHERE ma_tb IN ({ph}) AND thoi_diem_bat_dau>=? AND thoi_diem_bat_dau<?""",
            (*ma_tbs, tu_ngay, den_ngay)
        )
        if rows.empty:
            downtime = 0.0
        else:
            def mins(r):
                end = r.thoi_diem_ket_thuc or now_str()
                return (datetime.fromisoformat(str(end)) -
                        datetime.fromisoformat(str(r.thoi_diem_bat_dau))).total_seconds() / 60
            downtime = rows.apply(mins, axis=1).sum()

    operating_time = max(0.0, total_phut - downtime)
    A = operating_time / total_phut if total_phut > 0 else 0.0

    # Production
    prod = query_df(
        """SELECT COALESCE(SUM(so_luong_dat),0) ok, COALESCE(SUM(so_luong_loi),0) loi
           FROM nhat_ky_cong_doan
           WHERE ma_tram=? AND thoi_diem_bat_dau>=? AND thoi_diem_bat_dau<?""",
        (ma_tram, tu_ngay, den_ngay)
    )
    ok = float(prod["ok"].iloc[0])
    loi = float(prod["loi"].iloc[0])
    total_output = ok + loi

    # Performance: cycle_time × output / operating_time
    ct_row = query_df(
        "SELECT AVG(thoi_gian_chuan_phut) ct FROM quy_trinh WHERE ma_tram=?",
        (ma_tram,)
    )
    ct = float(ct_row["ct"].iloc[0] or 0)
    P = min((ct * total_output) / operating_time, 1.0) if operating_time > 0 and ct > 0 else 1.0

    # Quality
    Q = ok / total_output if total_output > 0 else 1.0

    return {
        "A": round(A, 4),
        "P": round(P, 4),
        "Q": round(Q, 4),
        "OEE": round(A * P * Q, 4),
    }


oee = calc_oee