import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from datetime import datetime, timedelta
import re

# -----------------------------------------------------------------------------
# CẤU HÌNH TRANG & MÀU THƯƠNG HIỆU
# -----------------------------------------------------------------------------
st.set_page_config(layout="wide", page_title="AS Mart Dashboard 2026")

RED = "#E11D2E"
RED_DARK = "#A8121F"
RED_LIGHT = "#F4A6AE"
BLUE = "#1659C9"
BLUE_DARK = "#0E3D8F"
BLUE_LIGHT = "#9BB8EE"

st.markdown(f"""
    <style>
    .block-container {{ padding-top: 1rem; padding-bottom: 0.5rem; padding-left: 1.2rem; padding-right: 1.2rem; max-width: 100%; }}
    h1 {{ font-size: 30px !important; margin-bottom: 0.4rem !important; }}
    .group-title {{ font-size: 22px !important; font-weight: 800 !important; margin: 0.3rem 0 0.6rem 0 !important; }}
    .chart-section-title {{ font-size: 22px !important; font-weight: 800 !important; margin: 0.8rem 0 0.5rem 0 !important; }}

    /* Khung 3D mặc định cho mọi container border=True */
    div[data-testid="stVerticalBlockBorderWrapper"] {{
        background-color: #FFFFFF;
        border-radius: 16px;
        box-shadow: 0 6px 14px rgba(0,0,0,0.18), 0 1px 0 rgba(0,0,0,0.05);
        padding: 10px 14px;
        border: 1px solid #E5E7EB;
    }}

    .metric-frame-red {{
        border: 3px solid {RED};
        border-radius: 18px;
        padding: 4px 14px;
        margin-bottom: 14px;
        box-shadow: 5px 5px 12px rgba(225,29,46,0.25);
        background: #FFF5F5;
    }}
    .metric-frame-blue {{
        border: 3px solid {BLUE};
        border-radius: 18px;
        padding: 4px 14px;
        margin-bottom: 14px;
        box-shadow: 5px 5px 12px rgba(22,89,201,0.25);
        background: #F2F6FF;
    }}

    .value-box {{
        border-radius: 12px;
        padding: 14px 12px;
        text-align: left;
        color: white;
        box-shadow: 3px 3px 8px rgba(0,0,0,0.25), inset 0 1px 0 rgba(255,255,255,0.25);
        height: 100%;
    }}
    .value-box-red {{ background: linear-gradient(150deg, #FF5C6C 0%, {RED_DARK} 100%); }}
    .value-box-blue {{ background: linear-gradient(150deg, #4D85E8 0%, {BLUE_DARK} 100%); }}

    .vb-label {{ font-size: 25px; font-weight: 600; opacity: 0.9; margin-bottom: 4px; }}
    .vb-value {{ font-size: 35px; font-weight: 800; line-height: 1.1; }}
    .vb-sub {{ font-size: 23px; font-weight: 600; opacity: 0.95; margin-top: 4px; }}

    .chart-caption {{ font-size: 25px; font-weight: 700; text-align:center; padding: 6px; border-radius: 10px; margin-top: 4px; }}
    </style>
""", unsafe_allow_html=True)

st.title("📊 DASHBOARD CHỈ SỐ VẬN HÀNH HOẠT ĐỘNG KINH DOANH AS MART 2026")

TARGET_NAM_NGHI_SON = 47983027878
TARGET_NAM_THO_XUAN = 27777687431

DATA_URL = "https://docs.google.com/spreadsheets/d/1q6td_vOGsbKCzwybxTt-uFtCbDgP8dsLPFVOLDCkEOI/export?format=csv&gid=1640830565"
TARGET_URL = "https://docs.google.com/spreadsheets/d/1q6td_vOGsbKCzwybxTt-uFtCbDgP8dsLPFVOLDCkEOI/export?format=csv&gid=158281274"

DATA_COLUMN_MAP = {
    'ngày': 'ngay_duong',
    'ns_dt_n-1': 'dt_ns_ly', 'ns_dt_n': 'dt_ns',
    'bill_ns_n-1': 'bill_ns_ly', 'bill_ns_n': 'bill_ns',
    'kvc_ns_n-1': 'kvc_ns_ly', 'kvc_ns_n': 'kvc_ns',
    'tx_dt_n-1': 'dt_tx_ly', 'tx_dt_n': 'dt_tx',
    'bill_tx_n-1': 'bill_tx_ly', 'bill_tx_n': 'bill_tx',
    'kvc_tx_n-1': 'kvc_tx_ly', 'kvc_tx_n': 'kvc_tx',
}

TARGET_COLUMN_RULES = [
    ('thang', ['tháng']),
    ('t_dt_ns', ['doanh thu', 'nghi sơn']),
    ('t_bill_ns', ['bill', 'nghi sơn']),
    ('t_dt_tx', ['doanh thu', 'thọ xuân']),
    ('t_bill_tx', ['bill', 'thọ xuân']),
]


def normalize_header(col):
    return str(col).strip().lower().replace(' ', '')


def map_columns_unique(columns, rules):
    col_dict, assigned_keys = {}, set()
    for idx, col in enumerate(columns):
        col_lower = str(col).strip().lower()
        for key, keywords in rules:
            if key in assigned_keys:
                continue
            if all(kw in col_lower for kw in keywords):
                col_dict[idx] = key
                assigned_keys.add(key)
                break
    return col_dict


def to_number_series(s):
    s = s.astype(str).str.strip()
    s = s.replace({'nan': None, '': None, 'None': None})
    s = s.str.replace('.', '', regex=False).str.replace(',', '.', regex=False)
    return pd.to_numeric(s, errors='coerce')


@st.cache_data
def load_data():
    df_d = pd.read_csv(DATA_URL, dtype=str)

    col_dict = {}
    for idx, col in enumerate(df_d.columns):
        key = DATA_COLUMN_MAP.get(normalize_header(col))
        if key:
            col_dict[idx] = key
    new_columns = list(df_d.columns)
    for idx, name in col_dict.items():
        new_columns[idx] = name
    df_d.columns = new_columns
    df_d = df_d.loc[:, ~df_d.columns.duplicated()]

    keep_cols = ['ngay_duong', 'dt_ns', 'dt_ns_ly', 'bill_ns', 'bill_ns_ly', 'kvc_ns', 'kvc_ns_ly',
                 'dt_tx', 'dt_tx_ly', 'bill_tx', 'bill_tx_ly', 'kvc_tx', 'kvc_tx_ly']
    missing_cols = [c for c in keep_cols if c not in df_d.columns]
    if missing_cols:
        raise ValueError(f"Không tìm thấy các cột sau trong sheet DATA: {missing_cols}. "
                          f"Tên cột hiện có: {list(df_d.columns)}")
    df_d = df_d[keep_cols]

    df_d = df_d[df_d['ngay_duong'].notna()]
    df_d = df_d[~df_d['ngay_duong'].astype(str).str.contains('Tổng|tong', case=False, na=False)]
    df_d['ngay_duong'] = pd.to_datetime(df_d['ngay_duong'], format='%d/%m/%Y', dayfirst=True, errors='coerce')
    df_d = df_d[df_d['ngay_duong'].notna()]

    num_cols = [c for c in keep_cols if c != 'ngay_duong']
    for col in num_cols:
        df_d[col] = to_number_series(df_d[col])
    df_d[num_cols] = df_d[num_cols].fillna(0)

    df_t = pd.read_csv(TARGET_URL, dtype=str)
    t_col_dict = map_columns_unique(df_t.columns, TARGET_COLUMN_RULES)
    t_new_cols = list(df_t.columns)
    for idx, name in t_col_dict.items():
        t_new_cols[idx] = name
    df_t.columns = t_new_cols
    df_t = df_t.loc[:, ~df_t.columns.duplicated()]

    target_keep_cols = ['thang', 't_dt_ns', 't_bill_ns', 't_dt_tx', 't_bill_tx']
    missing_t_cols = [c for c in target_keep_cols if c not in df_t.columns]
    if missing_t_cols:
        raise ValueError(f"Không tìm thấy các cột sau trong sheet TARGET: {missing_t_cols}. "
                          f"Tên cột hiện có: {list(df_t.columns)}")
    df_t = df_t[target_keep_cols]
    df_t = df_t[df_t['thang'].notna()]
    df_t = df_t[~df_t['thang'].astype(str).str.contains('Tổng|tong', case=False, na=False)]

    def parse_target_month(val):
        val_str = str(val).strip()
        try:
            return pd.to_datetime(val_str, format='%d/%m/%Y', dayfirst=True)
        except Exception:
            pass
        match = re.search(r'tháng\s*(\d+)(?:-(\d+))?', val_str, re.IGNORECASE)
        if match:
            m = int(match.group(1))
            y = int(match.group(2)) if match.group(2) else 2026
            if m in [1, 2] and not match.group(2):
                y = 2027
            return datetime(y, m, 1)
        return pd.NaT

    df_t['thang'] = df_t['thang'].apply(parse_target_month)
    df_t = df_t[df_t['thang'].notna()]
    for col in df_t.columns:
        if col != 'thang':
            df_t[col] = to_number_series(df_t[col])
    df_t = df_t.fillna(0)

    return df_d, df_t


def value_box(label, value, sub_text, color):
    cls = "value-box-red" if color == "red" else "value-box-blue"
    st.markdown(f"""
        <div class='value-box {cls}'>
            <div class='vb-label'>{label}</div>
            <div class='vb-value'>{value}</div>
            <div class='vb-sub'>{sub_text}</div>
        </div>
    """, unsafe_allow_html=True)


def metric_row(frame_color, label_ns, val_ns, sub_ns, label_tx, val_tx, sub_tx, v_ns_for_donut, v_tx_for_donut):
    frame_cls = "metric-frame-red" if frame_color == "red" else "metric-frame-blue"
    st.markdown(f"<div class='{frame_cls}'>", unsafe_allow_html=True)
    c1, c2, c3 = st.columns([1.1, 1.1, 0.9])
    with c1:
        value_box(label_ns, val_ns, sub_ns, "red")
    with c2:
        value_box(label_tx, val_tx, sub_tx, "blue")
    with c3:
        fig = go.Figure(data=[go.Pie(
            labels=['NS', 'TX'], values=[v_ns_for_donut, v_tx_for_donut], hole=.5,
            marker=dict(colors=[RED, BLUE]), textinfo='percent', textfont=dict(size=15, color='white')
        )])
        fig.update_layout(height=130, margin=dict(l=0, r=0, t=0, b=0), showlegend=False)
        st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})
    st.markdown("</div>", unsafe_allow_html=True)


try:
    df_data, df_target = load_data()

    st.sidebar.header("🎛️ BỘ LỌC BÁO CÁO")
    available_dates = sorted(df_data['ngay_duong'].dropna().unique(), reverse=True)
    if len(available_dates) == 0:
        st.warning("⚠️ Không có dữ liệu ngày hợp lệ trong sheet DATA.")
        st.stop()

    yesterday = pd.Timestamp(datetime.now().date() - timedelta(days=1))
    valid_dates = [d for d in available_dates if pd.Timestamp(d) <= yesterday]
    default_date = valid_dates[0] if valid_dates else available_dates[0]
    default_idx = list(available_dates).index(default_date)

    selected_date = st.sidebar.selectbox(
        "Chọn ngày xem báo cáo:", available_dates, index=default_idx,
        format_func=lambda x: pd.to_datetime(x).strftime('%d/%m/%Y')
    )
    selected_date = pd.to_datetime(selected_date)
    curr_year, curr_month = selected_date.year, selected_date.month
    start_of_month = datetime(curr_year, curr_month, 1)
    fiscal_year_start = datetime(curr_year, 3, 1) if curr_month >= 3 else datetime(curr_year - 1, 3, 1)

    df_today = df_data[df_data['ngay_duong'] == selected_date]
    df_mtd = df_data[(df_data['ngay_duong'] >= start_of_month) & (df_data['ngay_duong'] <= selected_date)]
    df_ytd = df_data[(df_data['ngay_duong'] >= fiscal_year_start) & (df_data['ngay_duong'] <= selected_date)]

    def s(df, col):
        return df[col].sum()

    target_month_row = df_target[df_target['thang'].dt.month == curr_month]
    t_as_ns = target_month_row['t_dt_ns'].sum() if not target_month_row.empty else 0
    t_bill_ns = target_month_row['t_bill_ns'].sum() if not target_month_row.empty else 0
    t_as_tx = target_month_row['t_dt_tx'].sum() if not target_month_row.empty else 0
    t_bill_tx = target_month_row['t_bill_tx'].sum() if not target_month_row.empty else 0

    pct = lambda a, b: (a / b * 100) if b > 0 else 0

    ytd_as_ns, ytd_as_tx = s(df_ytd, 'dt_ns'), s(df_ytd, 'dt_tx')
    ytd_kvc_ns, ytd_kvc_tx = s(df_ytd, 'kvc_ns'), s(df_ytd, 'kvc_tx')
    pct_ann_ns, pct_ann_tx = pct(ytd_as_ns, TARGET_NAM_NGHI_SON), pct(ytd_as_tx, TARGET_NAM_THO_XUAN)

    # -----------------------------------------------------------------------------
    # HÀNG 1: 2 NHÓM (NGÀY | LŨY KẾ THÁNG) — mỗi nhóm 3 khung riêng: Doanh số / Bill / KVC
    # -----------------------------------------------------------------------------
    colA, colB = st.columns(2, gap="medium")

    with colA:
        st.markdown(f"<div class='group-title'>📅 Ngày {selected_date.strftime('%d/%m/%Y')}</div>", unsafe_allow_html=True)
        metric_row("red", "Doanh số Nghi Sơn", f"{s(df_today,'dt_ns'):,.0f} đ", f"CK 2025: {s(df_today,'dt_ns_ly'):,.0f} đ",
                   "Doanh số Thọ Xuân", f"{s(df_today,'dt_tx'):,.0f} đ", f"CK 2025: {s(df_today,'dt_tx_ly'):,.0f} đ",
                   s(df_today, 'dt_ns'), s(df_today, 'dt_tx'))
        metric_row("red", "Số bill Nghi Sơn", f"{s(df_today,'bill_ns'):,.0f} bill", f"CK 2025: {s(df_today,'bill_ns_ly'):,.0f} bill",
                   "Số bill Thọ Xuân", f"{s(df_today,'bill_tx'):,.0f} bill", f"CK 2025: {s(df_today,'bill_tx_ly'):,.0f} bill",
                   s(df_today, 'bill_ns'), s(df_today, 'bill_tx'))
        metric_row("red", "KVC Nghi Sơn", f"{s(df_today,'kvc_ns'):,.0f} đ", f"CK 2025: {s(df_today,'kvc_ns_ly'):,.0f} đ",
                   "KVC Thọ Xuân", f"{s(df_today,'kvc_tx'):,.0f} đ", f"CK 2025: {s(df_today,'kvc_tx_ly'):,.0f} đ",
                   s(df_today, 'kvc_ns'), s(df_today, 'kvc_tx'))

    with colB:
        st.markdown(f"<div class='group-title'>📈 Lũy kế từ 01/{curr_month:02d}</div>", unsafe_allow_html=True)
        metric_row("blue", "Doanh số Nghi Sơn", f"{s(df_mtd,'dt_ns'):,.0f} đ", f"Đạt {pct(s(df_mtd,'dt_ns'), t_as_ns):.1f}% target",
                   "Doanh số Thọ Xuân", f"{s(df_mtd,'dt_tx'):,.0f} đ", f"Đạt {pct(s(df_mtd,'dt_tx'), t_as_tx):.1f}% target",
                   s(df_mtd, 'dt_ns'), s(df_mtd, 'dt_tx'))
        metric_row("blue", "Số bill Nghi Sơn", f"{s(df_mtd,'bill_ns'):,.0f} bill", f"Đạt {pct(s(df_mtd,'bill_ns'), t_bill_ns):.1f}% target",
                   "Số bill Thọ Xuân", f"{s(df_mtd,'bill_tx'):,.0f} bill", f"Đạt {pct(s(df_mtd,'bill_tx'), t_bill_tx):.1f}% target",
                   s(df_mtd, 'bill_ns'), s(df_mtd, 'bill_tx'))
        metric_row("blue", "KVC Nghi Sơn", f"{s(df_mtd,'kvc_ns'):,.0f} đ", f"CK 2025: {s(df_mtd,'kvc_ns_ly'):,.0f} đ",
                   "KVC Thọ Xuân", f"{s(df_mtd,'kvc_tx'):,.0f} đ", f"CK 2025: {s(df_mtd,'kvc_tx_ly'):,.0f} đ",
                   s(df_mtd, 'kvc_ns'), s(df_mtd, 'kvc_tx'))

    # -----------------------------------------------------------------------------
    # HÀNG 2: 3 BIỂU ĐỒ NĂM TÀI CHÍNH — NS | TX | KVC
    # -----------------------------------------------------------------------------
    st.markdown("<div class='chart-section-title'>📊 Lũy kế Năm tài chính (từ Tháng 3) — đến hiện tại</div>", unsafe_allow_html=True)

    fiscal_months_full = [3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 1, 2]
    cut_idx = fiscal_months_full.index(curr_month) + 1
    fiscal_months_order = fiscal_months_full[:cut_idx]
    month_labels = [f"Tháng {m}" for m in fiscal_months_order]

    def monthly_series(df_period, col):
        return [df_period[df_period['ngay_duong'].dt.month == m][col].sum() for m in fiscal_months_order]

    g1, g2, g3 = st.columns(3, gap="medium")

    legend_top_right = dict(orientation="h", yanchor="bottom", y=1.04, xanchor="right", x=1, font=dict(size=11))
    common_layout = dict(
        margin=dict(l=10, r=10, t=70, b=10), height=340,
        title_font=dict(size=21), title_x=0.02, title_xanchor='left',
        legend=legend_top_right, barmode='group'
    )

    chart_border_css = "border-radius:6px; padding:4px; box-shadow:20 6px 16px rgba(0,0,0,0.22);"

    with g1:
        st.markdown(f"<div style='border:3px solid {RED}; {chart_border_css}'>", unsafe_allow_html=True)
        fig = go.Figure()
        fig.add_trace(go.Bar(x=month_labels, y=monthly_series(df_ytd, 'dt_ns_ly'), name="DT 2025", marker_color=RED_LIGHT))
        fig.add_trace(go.Bar(x=month_labels, y=monthly_series(df_ytd, 'dt_ns'), name="DT 2026", marker_color=RED))
        fig.add_trace(go.Scatter(x=month_labels, y=monthly_series(df_ytd, 'bill_ns_ly'), name="Bill 2025", mode='lines+markers', yaxis='y2', line=dict(color='#7C2D12', dash='dash')))
        fig.add_trace(go.Scatter(x=month_labels, y=monthly_series(df_ytd, 'bill_ns'), name="Bill 2026", mode='lines+markers', yaxis='y2', line=dict(color='#7C2D12', width=3)))
        fig.update_layout(title_text="🔴 AS NGHI SƠN", yaxis2=dict(overlaying='y', side='right', showgrid=False), **common_layout)
        st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})
        st.markdown(f"<div class='chart-caption' style='background:#FEE2E2;color:{RED}'>🎯 Lũy kế năm: {ytd_as_ns:,.0f} đ ({pct_ann_ns:.1f}% target năm)</div>", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

    with g2:
        st.markdown(f"<div style='border:3px solid {BLUE}; {chart_border_css}'>", unsafe_allow_html=True)
        fig = go.Figure()
        fig.add_trace(go.Bar(x=month_labels, y=monthly_series(df_ytd, 'dt_tx_ly'), name="DT 2025", marker_color=BLUE_LIGHT))
        fig.add_trace(go.Bar(x=month_labels, y=monthly_series(df_ytd, 'dt_tx'), name="DT 2026", marker_color=BLUE))
        fig.add_trace(go.Scatter(x=month_labels, y=monthly_series(df_ytd, 'bill_tx_ly'), name="Bill 2025", mode='lines+markers', yaxis='y2', line=dict(color='#1E3A8A', dash='dash')))
        fig.add_trace(go.Scatter(x=month_labels, y=monthly_series(df_ytd, 'bill_tx'), name="Bill 2026", mode='lines+markers', yaxis='y2', line=dict(color='#1E3A8A', width=3)))
        fig.update_layout(title_text="🔵 AS THỌ XUÂN", yaxis2=dict(overlaying='y', side='right', showgrid=False), **common_layout)
        st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})
        st.markdown(f"<div class='chart-caption' style='background:#DBEAFE;color:{BLUE}'>🎯 Lũy kế năm: {ytd_as_tx:,.0f} đ ({pct_ann_tx:.1f}% target năm)</div>", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

    with g3:
        st.markdown(f"<div style='border:3px solid #475569; {chart_border_css}'>", unsafe_allow_html=True)
        fig = go.Figure()
        fig.add_trace(go.Bar(x=month_labels, y=monthly_series(df_ytd, 'kvc_ns_ly'), name="KVC NS 2025", marker_color=RED_LIGHT))
        fig.add_trace(go.Bar(x=month_labels, y=monthly_series(df_ytd, 'kvc_ns'), name="KVC NS 2026", marker_color=RED))
        fig.add_trace(go.Bar(x=month_labels, y=monthly_series(df_ytd, 'kvc_tx_ly'), name="KVC TX 2025", marker_color=BLUE_LIGHT))
        fig.add_trace(go.Bar(x=month_labels, y=monthly_series(df_ytd, 'kvc_tx'), name="KVC TX 2026", marker_color=BLUE))
        fig.update_layout(title_text="🎡 KHU VUI CHƠI (KVC)", **common_layout)
        st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})
        st.markdown(f"<div class='chart-caption' style='background:#F1F5F9;color:#334155'>🔴 KVC NS lũy kế: {ytd_kvc_ns:,.0f} đ &nbsp;|&nbsp; 🔵 KVC TX lũy kế: {ytd_kvc_tx:,.0f} đ</div>", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

except Exception as e:
    st.error(f"❌ Có lỗi xảy ra khi xử lý dữ liệu: {e}")
    st.exception(e)
