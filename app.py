import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import io
import os
import re
from streamlit_javascript import st_javascript

# 1. 페이지 기본 설정 및 MES 스타일 다크 네이비 테마 적용
st.set_page_config(
    page_title="사출생산팀 소모품/포장재 관리 대시보드",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ========================================================================
# 🎨 라이트 / 다크 / 시스템 3-way 테마 시스템
# pks_template.html과 동일한 UX. 사이드바 최상단에 3버튼 토글.
# ========================================================================
if "theme_mode" not in st.session_state:
    st.session_state.theme_mode = "auto"  # auto | light | dark

st.sidebar.markdown("##### 🎨 테마")
# 사이드바 너비 좁아 가로 3열은 글자가 세로로 떨어짐 → 세로 배치 + full-width
if st.sidebar.button("🌓 시스템", use_container_width=True,
                     type=("primary" if st.session_state.theme_mode == "auto" else "secondary"),
                     help="브라우저/OS 다크모드 설정 따라가기",
                     key="theme_btn_auto"):
    st.session_state.theme_mode = "auto"
    st.rerun()
if st.sidebar.button("☀️ 라이트", use_container_width=True,
                     type=("primary" if st.session_state.theme_mode == "light" else "secondary"),
                     key="theme_btn_light"):
    st.session_state.theme_mode = "light"
    st.rerun()
if st.sidebar.button("🌙 다크", use_container_width=True,
                     type=("primary" if st.session_state.theme_mode == "dark" else "secondary"),
                     key="theme_btn_dark"):
    st.session_state.theme_mode = "dark"
    st.rerun()
st.sidebar.markdown("---")

# auto(시스템) 모드는 브라우저 prefers-color-scheme 감지 (st_javascript는 첫 호출시 None을 반환했다가 다시 rerun 됨)
if st.session_state.theme_mode == "auto":
    _sys_dark = st_javascript(
        "window.matchMedia('(prefers-color-scheme: dark)').matches",
        key="pks_sys_dark_detect",
    )
    if _sys_dark in (True, 1):
        effective_theme = "dark"
    elif _sys_dark in (False, 0):
        effective_theme = "light"
    else:
        effective_theme = st.session_state.get("_last_effective_theme", "dark")
else:
    effective_theme = st.session_state.theme_mode
st.session_state["_last_effective_theme"] = effective_theme

# Plotly 차트 템플릿 — 테마와 연동
plotly_template = "plotly_dark" if effective_theme == "dark" else "plotly_white"

# 커스텀 CSS (제조업 관리자용 MES 스타일 최적화) — 라이트/다크 두 세트
_DARK_CSS = """
    <style>
    .stApp, .reportview-container { background: #0B132B; color: #FFFFFF; }
    section[data-testid="stSidebar"] { background: #1C2541; }
    h1, h2, h3, h4 { color: #5BC0BE; font-weight: 700; }
    div[data-testid="stMetricValue"] { font-size: 22px; font-weight: bold; color: #FFFFFF; }
    div[data-testid="stMetricDelta"] { font-size: 13px; }
    .kpi-card { background-color: #1C2541; padding: 18px; border-radius: 8px;
        border-left: 6px solid #5BC0BE; margin-bottom: 12px; box-shadow: 0 4px 6px rgba(0,0,0,0.1); color: #FFFFFF; }
    .kpi-card-yearly { background-color: #111A35; padding: 18px; border-radius: 8px;
        border-left: 6px solid #FFD60A; margin-bottom: 12px; box-shadow: 0 4px 6px rgba(0,0,0,0.1); color: #FFFFFF; }
    .alert-card { background-color: #2D122D; padding: 12px; border-radius: 6px;
        border-left: 6px solid #FF0055; margin-bottom: 8px; color: #FFD60A; font-weight: bold; font-size: 13px; }
    .section-container { border-radius: 12px; padding: 20px; margin-bottom: 20px;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.3); }
    .yearly-box { background-color: #191D26; border-left: 6px solid #FFD60A; }
    .monthly-box { background-color: #141E24; border-left: 6px solid #5BC0BE; }
    .custom-label { font-size: 0.9rem; color: #A0AAB2; margin-bottom: 2px; }
    .custom-value { font-size: 1.6rem; font-weight: 700; color: #FFFFFF; margin-bottom: 4px; }
    .custom-subtext { font-size: 0.85rem; font-weight: 500; }
    .kpi-yearly-cell { background: #222630; padding: 15px; border-radius: 8px; text-align: center; }
    .kpi-monthly-cell { background: #1A242B; padding: 15px; border-radius: 8px; text-align: center; }
    .accent-info { color: #4CC9F0; }
    .accent-pink { color: #F72585; }
    </style>
"""

_LIGHT_CSS = """
    <style>
    .stApp, .reportview-container { background: #F5F7FA; color: #1a1f2e; }
    section[data-testid="stSidebar"] { background: #E8ECF3; }
    h1, h2, h3, h4 { color: #0F766E; font-weight: 700; }
    div[data-testid="stMetricValue"] { font-size: 22px; font-weight: bold; color: #1a1f2e; }
    div[data-testid="stMetricDelta"] { font-size: 13px; }
    .kpi-card { background-color: #FFFFFF; padding: 18px; border-radius: 8px;
        border-left: 6px solid #0F766E; margin-bottom: 12px; box-shadow: 0 2px 6px rgba(0,0,0,0.06); color: #1a1f2e; }
    .kpi-card-yearly { background-color: #FFF8E1; padding: 18px; border-radius: 8px;
        border-left: 6px solid #B8860B; margin-bottom: 12px; box-shadow: 0 2px 6px rgba(0,0,0,0.06); color: #1a1f2e; }
    .alert-card { background-color: #FEE2E2; padding: 12px; border-radius: 6px;
        border-left: 6px solid #DC2626; margin-bottom: 8px; color: #991B1B; font-weight: bold; font-size: 13px; }
    .section-container { border-radius: 12px; padding: 20px; margin-bottom: 20px;
        box-shadow: 0 2px 6px rgba(0, 0, 0, 0.08); }
    .yearly-box { background-color: #FFF8E1; border-left: 6px solid #B8860B; }
    .monthly-box { background-color: #E0F4F3; border-left: 6px solid #0F766E; }
    .custom-label { font-size: 0.9rem; color: #5a6478; margin-bottom: 2px; }
    .custom-value { font-size: 1.6rem; font-weight: 700; color: #1a1f2e; margin-bottom: 4px; }
    .custom-subtext { font-size: 0.85rem; font-weight: 500; }
    .kpi-yearly-cell { background: #FFFFFF; padding: 15px; border-radius: 8px; text-align: center; border: 1px solid #e2e8f0; box-shadow: 0 1px 3px rgba(0,0,0,0.05); }
    .kpi-monthly-cell { background: #FFFFFF; padding: 15px; border-radius: 8px; text-align: center; border: 1px solid #e2e8f0; box-shadow: 0 1px 3px rgba(0,0,0,0.05); }
    .accent-info { color: #0284c7; }
    .accent-pink { color: #be185d; }
    </style>
"""

st.markdown(_DARK_CSS if effective_theme == "dark" else _LIGHT_CSS, unsafe_allow_html=True)

# 2. 실무형 샘플 데이터 생성 함수 (테스트 및 초기 구동용)
@st.cache_data
def generate_sample_data():
    months = [f"2026-{str(i).zfill(2)}" for i in range(1, 6)]
    items = [
        ("장갑", "소모품비", "소모품", 500, "EA", "공급사A", "사출현장", "STD-G"),
        ("노즐", "소모품비", "소모품", 15000, "EA", "공급사B", "사출현장", "NZ-15F"),
        ("PURGE 수지", "소모품비", "소모품", 3500, "KG", "공급사A", "사출현장", "PG-PM"),
        ("포장 비닐", "포장비", "포장재", 200, "EA", "공급사C", "후공정", "PE-100"),
        ("트레이", "포장비", "포장재", 1200, "EA", "공급사D", "후공정", "TY-ABS"),
        ("라벨", "포장비", "포장재", 1500, "ROLL", "공급사C", "후공정", "LB-TH"),
        ("에탄올", "소모품비", "소모품", 4500, "통", "공급사B", "사출현장", "ET-99"),
        ("막보루", "소모품비", "소모품", 800, "KG", "공급사A", "사출현장", "BR-01"),
        ("테이프", "포장비", "포장재", 2500, "BOX", "공급사C", "후공정", "TP-OPP"),
        ("스티커", "포장비", "포장재", 50, "EA", "공급사D", "후공정", "ST-BAR"),
        ("귀마개", "소모품비", "소모품", 400, "EA", "공급사B", "사출현장", "EAR-03"),
        ("청소포", "소모품비", "소모품", 1300, "EA", "공급사A", "사출현장", "CP-05"),
        ("태그", "포장비", "포장재", 80, "EA", "공급사D", "후공정", "TG-INJ")
    ]
    
    data_list = []
    np.random.seed(42)
    
    for m in months:
        for item, acct, cat, price, unit, df_v, line, spec in items:
            usage = np.random.randint(100, 800)
            if m == "2026-05" and item in ["장갑", "포장 비닐", "PURGE 수지"]:
                usage = int(usage * 1.6)
                
            current_price = int(price * 1.35) if (m == "2026-05" and item == "노즐") else price
            stock = np.random.randint(10, 150)
            req_qty = max(0, int(usage * 1.2 - stock))
            
            data_list.append({
                "월": m, "품명": item, "계정명": acct, "구분": cat, "단가": current_price, "단위": unit,
                "업체명": df_v, "사용라인": line, "상품번호(규격)": spec, "월 사용량": usage, "현재고": stock,
                "청구수량": req_qty, "구매금액": int(usage * current_price)
            })
            
    return pd.DataFrame(data_list)

# --- 📁 데이터 등록 관리 ---
st.sidebar.header("📁 데이터 등록 관리")
uploaded_file = st.sidebar.file_uploader("Excel 데이터를 업로드하세요.", type=["xlsx", "xls"])

raw_df_list = []

if uploaded_file:
    try:
        excel_file = pd.ExcelFile(uploaded_file)
        sheet_names = excel_file.sheet_names
        
        for sheet in sheet_names:
            sheet_df = pd.read_excel(uploaded_file, sheet_name=sheet)
            sheet_df.columns = [str(col).strip() for col in sheet_df.columns]
            
            if "월" not in sheet_df.columns:
                digits = re.findall(r'\d+', sheet)
                if digits:
                    month_num = str(digits[-1]).zfill(2)
                    sheet_df["월"] = f"2026-{month_num}"
                else:
                    sheet_df["월"] = str(sheet).strip()
            
            raw_df_list.append(sheet_df)
            
        df = pd.concat(raw_df_list, ignore_index=True)
        st.sidebar.success(f"총 {len(sheet_names)}개의 월별 시트 데이터가 통합 로드되었습니다!")
    except Exception as e:
        st.sidebar.error(f"파일을 통합하는 중 오류가 발생했습니다: {e}")
        df = generate_sample_data()
else:
    df = generate_sample_data()
    st.sidebar.info("💡 데모용 연간 샘플 데이터(1월~5월)를 표시 중입니다.")

# 컬럼명 전처리 및 매핑 엔진
if df is not None and not df.empty:
    rename_map = {}
    for col in df.columns:
        if col in ["품목명", "품목", "자재명", "물품명", "품 명", "품목 명"]:
            rename_map[col] = "품명"
        elif col in ["업체 정보", "업체", "공급사", "공급업체", "업체명", "업체 명"]:
            rename_map[col] = "업체명"
        elif col in ["계정", "계정구분", "계정 명", "계정명"]:
            rename_map[col] = "계정명"
        elif col in ["품번", "규격", "품번/규격", "상품번호(규격)", "상품번호"]:
            rename_map[col] = "상품번호(규격)"
        elif col in ["사용 수량", "사용량", "월사용량", "월 사용량"]:
            rename_map[col] = "월 사용량"
        elif col in ["재고", "재고량", "현재고"]:
            rename_map[col] = "현재고"
        elif col in ["구매금액", "금액", "총금액", "구매비용", "지출금액"]:
            rename_map[col] = "구매금액"

    if rename_map:
        df = df.rename(columns=rename_map)

    for string_col in ["품명", "업체명", "사용라인", "계정명", "월"]:
        if string_col in df.columns:
            df[string_col] = df[string_col].astype(str).str.strip()

    if "계정명" in df.columns:
        df["계정명"] = df["계정명"].replace({
            "제)소모품비(구매)": "소모품비",
            "제)소모품비(일반용)": "소모품비",
            "제)포장비": "포장비"
        })

if "품명" not in df.columns:
    st.error("❌ 데이터셋에서 '품명' 또는 '품목명' 컬럼을 찾을 수 없습니다.")
    st.stop()

# 수식 연산 엔진 및 형변환 세팅 (누적합 꼬임 방지 초기화)
df = df.sort_values(by=["품명", "월"]).reset_index(drop=True)

for _num_col in ("월 사용량", "현재고", "구매금액", "단가"):
    if _num_col in df.columns:
        df[_num_col] = pd.to_numeric(df[_num_col], errors='coerce').fillna(0)

# 품명 단위 안전 누적합 연산
if "구매금액" in df.columns:
    df["누적금액"] = df.groupby("품명")["구매금액"].cumsum()
else:
    df["누적금액"] = 0

df["전월 사용량"] = df.groupby("품명")["월 사용량"].shift(1) if "월 사용량" in df.columns else 0
df["전월 단가"] = df.groupby("품명")["단가"].shift(1) if "단가" in df.columns else 0

if "월 사용량" in df.columns:
    df["전월 대비 증감"] = df["월 사용량"] - df["전월 사용량"]
    df["전월 대비 증감률"] = (df["전월 대비 증감"] / df["전월 사용량"]).replace([np.inf, -np.inf], 0).fillna(0) * 100
    df["예상 다음달 사용량"] = df.groupby("품명")["월 사용량"].transform(lambda x: x.rolling(3, min_periods=1).mean().shift(-1)).fillna(df["월 사용량"])
else:
    df["전월 대비 증감"] = 0
    df["전월 대비 증감률"] = 0
    df["예상 다음달 사용량"] = 0

if "단가" in df.columns:
    df["단가 변동률"] = ((df["단가"] - df["전월 단가"]) / df["전월 단가"]).replace([np.inf, -np.inf], 0).fillna(0) * 100
else:
    df["단가 변동률"] = 0


# --- 🔍 통합 필터바 영역 ---
st.sidebar.header("🔍 대시보드 조회 필터")

if not df.empty and "월" in df.columns:
    year_month_list = sorted(df["월"].unique(), reverse=True)
else:
    year_month_list = ["2026-05"]

selected_month = st.sidebar.selectbox("조회 대상 월 선택", year_month_list, index=0)

current_idx = year_month_list.index(selected_month)
prev_month = year_month_list[current_idx + 1] if current_idx + 1 < len(year_month_list) else None

# 데이터 기반 가용 리스트 추출
available_vendors = sorted(df["업체명"].unique().tolist()) if "업체명" in df.columns else []
available_lines = sorted(df["사용라인"].unique().tolist()) if "사용라인" in df.columns else []
available_accts = sorted(df["계정명"].unique().tolist()) if "계정명" in df.columns else []
available_items = sorted(df["품명"].unique().tolist()) if "품명" in df.columns else []


# 📉 [UI 개선] 각 필터 항목을 드롭다운(Expander)으로 감싸 사이즈 축소
with st.sidebar.expander("🏢 업체 선택 필터", expanded=False):
    selected_vendor = st.multiselect("업체 선택", available_vendors, default=available_vendors, label_visibility="collapsed")

with st.sidebar.expander("⚙️ 사용라인 선택 필터", expanded=False):
    selected_line = st.multiselect("사용라인 선택", available_lines, default=available_lines, label_visibility="collapsed")

with st.sidebar.expander("💳 계정명 선택 필터", expanded=False):
    selected_acct = st.multiselect("계정명 선택", available_accts, default=available_accts, label_visibility="collapsed")

with st.sidebar.expander("📦 특정 품목 필터", expanded=False):
    selected_items = st.multiselect("특정 품목 필터", available_items, default=[], label_visibility="collapsed")


st.sidebar.markdown("---") # 시각적 구분을 위한 라인 추가
top10_criterion = st.sidebar.selectbox("🎯 TOP10 관리 기준", ["비용 기준 TOP10", "사용량 기준 TOP10", "변동률 기준 TOP10"])


# =========================================================================
# 기존 데이터 필터링 및 TOP10 연산 로직 (기존 기전 100% 동일 유지)
# =========================================================================
m_df = df[df["월"] == selected_month]
filtered_df = m_df.copy()

if "업체명" in filtered_df.columns and selected_vendor:
    filtered_df = filtered_df[filtered_df["업체명"].isin(selected_vendor)]
if "사용라인" in filtered_df.columns and selected_line:
    filtered_df = filtered_df[filtered_df["사용라인"].isin(selected_line)]
if "계정명" in filtered_df.columns and selected_acct:
    filtered_df = filtered_df[filtered_df["계정명"].isin(selected_acct)]
if selected_items:
    filtered_df = filtered_df[filtered_df["품명"].isin(selected_items)]

p_df = df[df["월"] == prev_month] if prev_month else pd.DataFrame()

# TOP10 명단 추출
if not filtered_df.empty:
    if top10_criterion == "비용 기준 TOP10" and "구매금액" in filtered_df.columns:
        top10_items = filtered_df.nlargest(10, "구매금액")["품명"].tolist()
    elif top10_criterion == "사용량 기준 TOP10" and "월 사용량" in filtered_df.columns:
        top10_items = filtered_df.nlargest(10, "월 사용량")["품명"].tolist()
    elif "전월 대비 증감률" in filtered_df.columns:
        top10_items = filtered_df.nlargest(10, "전월 대비 증감률")["품명"].tolist()
    else:
        top10_items = []
else:
    top10_items = []

# --- 대시보드 UI 그리기 (상단 로고 & 타이틀 영역) ---
logo_path = "during_logo.png"

if os.path.exists(logo_path):
    # 로고 비율과 타이틀 너비에 맞춰 1:18 비율로 좌우 분할
    logo_col, title_col = st.columns([1, 18])
    
    with logo_col:
        # 상단 여백을 맞추기 위한 빈 공간 삽입 후 로고 이미지 출력
        st.write("")
        st.image(logo_path, use_container_width=True)
        
    with title_col:
        st.markdown("<h2 style='margin-bottom: 0px; padding-bottom: 0px;'> 사출생산팀 소모품/포장재 종합 구매 관리</h2>", unsafe_allow_html=True)
        st.caption(f"통계 기준월 : {selected_month} | 운영 책임자 : 사출팀 박광수 책임매니저")
else:
    # 로고 파일이 없을 경우 레이아웃이 깨지지 않도록 기존 기본 타이틀 형태로 출력하는 예외 처리
    st.title("🏭 사출생산팀 소모품/포장재 종합 구매 관리")
    st.caption(f"통계 기준월 : {selected_month} | 실무 운영 책임자 : 사출팀 박광수 책임매니저")

st.write("---")

# --- [1. 상단 연간/월간 구매실적 현황 영역] ---
st.subheader("📊 연간/당월 구매실적 종합 분석")

# 1. 연간 누적 데이터 연산
yearly_som = df[df["계정명"] == "소모품비"]["구매금액"].sum() if "계정명" in df.columns else 0
yearly_poj = df[df["계정명"] == "포장비"]["구매금액"].sum() if "계정명" in df.columns else 0
yearly_total = yearly_som + yearly_poj

# 연간 점유율 계산
yearly_som_share = (yearly_som / yearly_total * 100) if yearly_total > 0 else 0
yearly_poj_share = (yearly_poj / yearly_total * 100) if yearly_total > 0 else 0

# 2. 당월 데이터 연산 (filtered_df 기반)
som_curr = filtered_df[filtered_df["계정명"] == "소모품비"]["구매금액"].sum() if "계정명" in filtered_df.columns else 0
poj_curr = filtered_df[filtered_df["계정명"] == "포장비"]["구매금액"].sum() if "계정명" in filtered_df.columns else 0
total_curr = som_curr + poj_curr

# 당월 점유율 계산
curr_som_share = (som_curr / total_curr * 100) if total_curr > 0 else 0
curr_poj_share = (poj_curr / total_curr * 100) if total_curr > 0 else 0

# 3. 전월 데이터 기반 증감률 연산 (p_df 기반)
if not p_df.empty:
    som_prev = p_df[p_df["계정명"] == "소모품비"]["구매금액"].sum() if "계정명" in p_df.columns else 0
    poj_prev = p_df[p_df["계정명"] == "포장비"]["구매금액"].sum() if "계정명" in p_df.columns else 0
else:
    som_prev, poj_prev = 0, 0

# 전월 대비 증감액 및 증감률
som_diff_val = som_curr - som_prev
som_diff_pct = ((som_curr - som_prev) / som_prev * 100) if som_prev > 0 else 0

# 포장비 전월 대비 증감액 누락 코드 추가 보완
poj_diff_val = poj_curr - poj_prev
poj_diff_pct = ((poj_curr - poj_prev) / poj_prev * 100) if poj_prev > 0 else 0


# --- 좌우 레이아웃 분리 조닝 ---
perf_col1, perf_col2 = st.columns(2)

# [좌측 영역 : 연간 누적 구매 현황]
with perf_col1:
    st.markdown(
        f"""
        <div class='section-container yearly-box'>
            <h4 style='margin-top:0; color: #FFD60A; text-align: center; border-bottom: 1px solid #333; padding-bottom: 10px;'>
                📅 26년 연간 누적 구매 현황
            </h4>
        </div>
        """,
        unsafe_allow_html=True
    )

    yl_col1, yl_col2 = st.columns(2)
    with yl_col1:
        st.markdown(
            f"""
            <div class='kpi-yearly-cell'>
                <div class='custom-label'>📊 연간 누적 소모품비</div>
                <div class='custom-value'>{yearly_som:,.0f} 원</div>
                <div class='custom-subtext accent-info'>비중: {yearly_som_share:.1f}%</div>
            </div>
            """,
            unsafe_allow_html=True
        )
    with yl_col2:
        st.markdown(
            f"""
            <div class='kpi-yearly-cell'>
                <div class='custom-label'>📦 연간 누적 포장비</div>
                <div class='custom-value'>{yearly_poj:,.0f} 원</div>
                <div class='custom-subtext accent-pink'>총 합계: {yearly_total:,.0f}원</div>
            </div>
            """,
            unsafe_allow_html=True
        )

# [우측 영역 : 선택월 당월 구매 현황]
with perf_col2:
    st.markdown(
        f"""
        <div class='section-container monthly-box'>
            <h4 style='margin-top:0; color: #5BC0BE; text-align: center; border-bottom: 1px solid #333; padding-bottom: 10px;'>
                📌 {selected_month} 당월 구매 현황
            </h4>
        </div>
        """,
        unsafe_allow_html=True
    )

    ml_col1, ml_col2 = st.columns(2)

    # 라이트/다크 모드에 따라 증감 강조색 조정 (라이트에서 네온 연두는 가독성↓)
    _up_color = "#FF4B4B" if effective_theme == "dark" else "#dc2626"
    _down_color = "#00F0A8" if effective_theme == "dark" else "#16a34a"

    with ml_col1:
        som_arrow = "↑" if som_diff_val >= 0 else "↓"
        som_color = _up_color if som_diff_val > 0 else _down_color
        som_diff_str = f"{som_arrow} {abs(som_diff_val):,.0f}원 ({som_diff_pct:+.1f}%)" if som_prev > 0 else "전월 데이터 없음"

        st.markdown(
            f"""
            <div class='kpi-monthly-cell'>
                <div class='custom-label'>📉 당월 소모품비 사용금액</div>
                <div class='custom-value'>{som_curr:,.0f} 원</div>
                <div class='custom-subtext' style='color: {som_color}; margin-bottom: 2px;'>전월비 {som_diff_str}</div>
                <div class='custom-subtext accent-info' style='font-size: 0.8rem;'>당월 내 점유율: {curr_som_share:.1f}%</div>
            </div>
            """,
            unsafe_allow_html=True
        )

    with ml_col2:
        poj_arrow = "↑" if poj_diff_val >= 0 else "↓"
        poj_color = _up_color if poj_diff_val > 0 else _down_color
        poj_diff_str = f"{poj_arrow} {abs(poj_diff_val):,.0f}원 ({poj_diff_pct:+.1f}%)" if poj_prev > 0 else "전월 데이터 없음"

        st.markdown(
            f"""
            <div class='kpi-monthly-cell'>
                <div class='custom-label'>🛍️ 당월 포장재 사용금액</div>
                <div class='custom-value'>{poj_curr:,.0f} 원</div>
                <div class='custom-subtext' style='color: {poj_color}; margin-bottom: 2px;'>전월비 {poj_diff_str}</div>
                <div class='custom-subtext accent-pink' style='font-size: 0.8rem;'>당월 내 점유율: {curr_poj_share:.1f}%</div>
            </div>
            """,
            unsafe_allow_html=True
        )

st.write("---")

# =========================================================================
# 📈 트렌드 분석 및 생산 공정 이상 소비 알림
# =========================================================================
st.subheader("📈 트렌드 분석 및 생산 공정 이상 소비 알림")

# 🛠️ [원인 해결] 트렌드 분석을 위한 'chart_data' 생성부 자동 연산 기전 추가
try:
    # 월별로 계정명(소모품비/포장비) 그룹핑 집계 진행
    monthly_trend = df.groupby(["월", "계정명"])["구매금액"].sum().reset_index()
    monthly_trend.columns = ["구분", "계정구분", "금액"]

    # 전체 연간 누적 데이터 계산해서 하단에 결합할 프레임워크 생성
    yearly_trend = df.groupby(["계정명"])["구매금액"].sum().reset_index()
    yearly_trend.columns = ["계정구분", "금액"]
    yearly_trend["구분"] = "연 누적"

    # 두 데이터를 최종 결합하여 차트의 본래 목적인 완성형 'chart_data' 빌드 완료
    chart_data = pd.concat([monthly_trend, yearly_trend], ignore_index=True)
except Exception:
    chart_data = pd.DataFrame()


# 📐 [요청사항 반영] 좌우 비율을 정확히 5:5로 조정합니다.
trend_col1, trend_col2 = st.columns([1.0, 1.0]) 

# --- [좌측 영역 : 연간 누적 및 최근 5개월 비용 추이 분석] ---
with trend_col1:
    if not chart_data.empty:
        chart_data["큰글씨_표시금액"] = chart_data["금액"].apply(
            lambda x: f"<b>{x:,.0f}원</b>" if x > 0 else ""
        )

        fig_trend_stacked = px.bar(
            chart_data,
            x="구분",
            y="금액",
            color="계정구분",
            barmode="relative",
            title="⚖️ 연간 누적 및 최근 5개월 비용 추이 분석 (업로드 데이터 자동 동기화)",
            text="큰글씨_표시금액",
            color_discrete_map={"소모품비": "#4CC9F0", "포장비": "#F72585"}
        )

        xaxis_order = sorted([m for m in chart_data["구분"].unique() if m != "연 누적"]) + ["연 누적"]

        fig_trend_stacked.update_layout(
            template=plotly_template,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            xaxis=dict(title="", type="category", categoryorder="array", categoryarray=xaxis_order),
            yaxis=dict(title="지출 금액 (원)", tickformat=",.0f"),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            height=400
        )

        fig_trend_stacked.update_traces(
            textposition="auto",
            textfont=dict(size=12, color="white")
        )
        st.plotly_chart(fig_trend_stacked, use_container_width=True)
    else:
        # DOM 에러 방지를 위해 st.info 대신 가벼운 HTML 카드로 경고 처리
        st.markdown(
            """
            <div style='background-color: #112233; border-left: 5px solid #4CC9F0; padding: 15px; border-radius: 4px; margin-top: 10px;'>
                <span style='color: #4CC9F0; font-weight: bold;'>ℹ 안내</span><br>
                <span style='color: #A0AAB2; font-size: 0.9rem;'>데이터가 부족하여 추이 분석 차트를 표시할 수 없습니다.</span>
            </div>
            """,
            unsafe_allow_html=True
        )


# --- [우측 영역 : MES 실시간 이상 소비 경고 시스템] ---
with trend_col2:
    st.markdown("##### 🚨 MES 실시간 이상 소비 경고 시스템")
    
    anomaly_items = []

    if not filtered_df.empty and not p_df.empty:
        # 🔧 [수정] 전월 대비 30% 이상 급증 시 알림 — 금액(구매금액) 또는 수량(월 사용량) 중 하나라도 충족하면 표시
        # 🔧 [수정] 품명이 같아도 상품번호(규격)가 다르면 별개 품목으로 구분하여 집계
        ALERT_THRESHOLD = 30.0  # 전월 대비 증가율(%) 기준값

        if "품명" in filtered_df.columns:
            # 그룹 키: 품명 + 상품번호(규격) — 규격까지 일치해야 동일 품목으로 합산
            group_keys = ["품명"]
            if "상품번호(규격)" in filtered_df.columns and "상품번호(규격)" in p_df.columns:
                # 결측 규격은 빈 문자열로 통일해 그룹키로 정상 동작하게 함
                filtered_df = filtered_df.copy()
                p_df = p_df.copy()
                filtered_df["상품번호(규격)"] = filtered_df["상품번호(규격)"].fillna("").astype(str).str.strip()
                p_df["상품번호(규격)"] = p_df["상품번호(규격)"].fillna("").astype(str).str.strip()
                group_keys.append("상품번호(규격)")

            # 당월/전월 그룹 집계 (금액 + 수량 동시 산출)
            agg_cols = {}
            if "구매금액" in filtered_df.columns and "구매금액" in p_df.columns:
                agg_cols["구매금액"] = "sum"
            if "월 사용량" in filtered_df.columns and "월 사용량" in p_df.columns:
                agg_cols["월 사용량"] = "sum"

            if agg_cols:
                curr_grouped = filtered_df.groupby(group_keys).agg(agg_cols)
                prev_grouped = p_df.groupby(group_keys).agg(agg_cols)

                # 두 기간에 모두 존재하는 (품명, 규격) 조합에 대해서만 비교
                common_keys = curr_grouped.index.intersection(prev_grouped.index)

                for key in common_keys:
                    if isinstance(key, tuple):
                        item_name, spec = key[0], key[1] if len(key) > 1 else ""
                    else:
                        item_name, spec = key, ""

                    curr_amt = float(curr_grouped.loc[key].get("구매금액", 0)) if "구매금액" in agg_cols else 0
                    prev_amt = float(prev_grouped.loc[key].get("구매금액", 0)) if "구매금액" in agg_cols else 0
                    curr_qty = float(curr_grouped.loc[key].get("월 사용량", 0)) if "월 사용량" in agg_cols else 0
                    prev_qty = float(prev_grouped.loc[key].get("월 사용량", 0)) if "월 사용량" in agg_cols else 0

                    amt_rate = (curr_amt - prev_amt) / prev_amt * 100 if prev_amt > 0 else None
                    qty_rate = (curr_qty - prev_qty) / prev_qty * 100 if prev_qty > 0 else None

                    # 금액 OR 수량 중 하나라도 30% 이상 증가하면 알림
                    amt_hit = amt_rate is not None and amt_rate >= ALERT_THRESHOLD
                    qty_hit = qty_rate is not None and qty_rate >= ALERT_THRESHOLD

                    if amt_hit or qty_hit:
                        # 표시명: "품명 (규격)" — 규격이 비어있으면 품명만 표시
                        display_name = f"{item_name} ({spec})" if spec else item_name
                        anomaly_items.append({
                            "품명": display_name,
                            "금액증감률": amt_rate,
                            "수량증감률": qty_rate,
                            "금액": curr_amt,
                            "수량": curr_qty,
                            "amt_hit": amt_hit,
                            "qty_hit": qty_hit,
                        })

                # 가장 큰 증감률 기준 내림차순 정렬
                anomaly_items.sort(
                    key=lambda x: max(x["금액증감률"] or 0, x["수량증감률"] or 0),
                    reverse=True
                )

        # HTML 출력 — Markdown이 indented-code-block으로 잘못 해석하지 않도록 들여쓰기/빈줄 없이 한 줄로 결합
        if anomaly_items:
            item_blocks = []
            for anomaly in anomaly_items:
                detail_parts = []
                if anomaly["amt_hit"]:
                    detail_parts.append(
                        f"<span style='color:#FF4B4B; font-weight:bold;'>💰 금액 {anomaly['금액증감률']:+.1f}%</span> "
                        f"<span style='color:#A0AAB2; font-size:0.85rem;'>({anomaly['금액']:,.0f}원)</span>"
                    )
                if anomaly["qty_hit"]:
                    detail_parts.append(
                        f"<span style='color:#FFB627; font-weight:bold;'>📦 수량 {anomaly['수량증감률']:+.1f}%</span> "
                        f"<span style='color:#A0AAB2; font-size:0.85rem;'>({anomaly['수량']:,.0f}개)</span>"
                    )
                detail_html = "<br>".join(detail_parts)
                item_blocks.append(
                    f"<div style='margin-bottom:10px; padding-bottom:6px; border-bottom:1px dashed #4a1f28;'>"
                    f"<span style='color:#FFFFFF; font-weight:bold;'>• {anomaly['품명']}</span><br>"
                    f"{detail_html}"
                    f"</div>"
                )

            items_html = "".join(item_blocks)
            full_html = (
                f"<div style='background-color:#311218; border:2px solid #FF4B4B; padding:15px; border-radius:8px; margin-top:10px;'>"
                f"<h5 style='color:#FF4B4B; margin-top:0; font-weight:bold;'>⚠️ 이상 소비 경고: 전월비 {ALERT_THRESHOLD:.0f}% 이상 급증 품목 {len(anomaly_items)}건</h5>"
                f"<p style='color:#F8D7DA; font-size:0.9rem; margin-bottom:10px;'>사출생산 공정 내 전월 대비 자재 소비(금액/수량)가 급증한 품목이 감지되었습니다. 과다 청구 여부 확인이 필요합니다.</p>"
                f"<hr style='border-color:#551A22; margin:10px 0;'>"
                f"{items_html}"
                f"</div>"
            )
            st.markdown(full_html, unsafe_allow_html=True)
        else:
            st.markdown(
                """
                <div style='background-color: #101F1A; border-left: 5px solid #00F0A8; padding: 18px; border-radius: 6px; margin-top: 10px;'>
                    <span style='color: #00F0A8; font-weight: bold; font-size: 1.05rem;'>✔ 선택 월 전품목 자재 스펙 이상 없음.</span><br>
                    <span style='color: #A0AAB2; font-size: 0.85rem;'>현재 모든 소모품 및 포장재 청구 금액이 안정 범위 내에서 운영되고 있습니다.</span>
                </div>
                """,
                unsafe_allow_html=True
            )
    else:
        # 🛠️ [NotFoundError 유발 해결] st.info를 지우고 고정된 정적 HTML 카드로 교체해 React DOM 충돌을 차단합니다.
        st.markdown(
            """
            <div style='background-color: #1a1a24; border-left: 5px solid #7928CA; padding: 18px; border-radius: 6px; margin-top: 10px;'>
                <span style='color: #9B5DE5; font-weight: bold; font-size: 1.05rem;'>💡 데이터 분석 대기 중</span><br>
                <span style='color: #A0AAB2; font-size: 0.85rem;'>비교 분석할 전월(<code style='color:#FF007A;'>p_df</code>) 또는 당월(<code style='color:#FF007A;'>filtered_df</code>) 데이터가 로드되지 않았습니다. 상단 필터를 변경해 보세요.</span>
            </div>
            """,
            unsafe_allow_html=True
        )

st.write("---")

# =========================================================================
# 🎯 연간 vs 당월 지출 기준 TOP 10 품목 집중 관리 영역
# =========================================================================
st.subheader("🎯 TOP10 핵심 집중 관리 및 주요 품목 모니터링")
st.markdown("💡 각 차트의 **상위 5개(TOP 1~5) 핵심 자재**는 품목명이 <span style='color:#FF4B4B; font-weight:bold;'>굵고 붉은색</span>으로 강조됩니다.", unsafe_allow_html=True)

if "품명" in df.columns and "구매금액" in df.columns:
    
    yearly_top10 = (
        df.groupby("품명")["구매금액"]
        .sum()
        .reset_index()
        .sort_values(by="구매금액", ascending=False)
        .head(10)
    )
    yearly_top10 = yearly_top10.iloc[::-1].reset_index(drop=True)
    
    yearly_labels = []
    n_yearly = len(yearly_top10)
    for idx, row in yearly_top10.iterrows():
        if idx >= (n_yearly - 5):
            yearly_labels.append(f"<b><span style='color:#FF4B4B;'>[주요] {row['품명']}</span></b>")
        else:
            yearly_labels.append(row['품명'])
    yearly_top10["품명_디스플레이"] = yearly_labels
    yearly_top10["표시금액"] = yearly_top10["구매금액"].apply(lambda x: f"{x:,.0f}원")

    if not filtered_df.empty:
        monthly_top10 = (
            filtered_df.groupby("품명")["구매금액"]
            .sum()
            .reset_index()
            .sort_values(by="구매금액", ascending=False)
            .head(10)
        )
        monthly_top10 = monthly_top10.iloc[::-1].reset_index(drop=True)
        
        monthly_labels = []
        n_monthly = len(monthly_top10)
        for idx, row in monthly_top10.iterrows():
            if idx >= (n_monthly - 5):
                monthly_labels.append(f"<b><span style='color:#FF4B4B;'>[핵심] {row['품명']}</span></b>")
            else:
                monthly_labels.append(row['품명'])
        monthly_top10["품명_디스플레이"] = monthly_labels
        monthly_top10["표시금액"] = monthly_top10["구매금액"].apply(lambda x: f"{x:,.0f}원")
    else:
        monthly_top10 = pd.DataFrame(columns=["품명", "구매금액", "품명_디스플레이", "표시금액"])


    top_col1, top_col2 = st.columns(2)

    with top_col1:
        if not yearly_top10.empty:
            fig_yearly_top = px.bar(
                yearly_top10,
                x="구매금액",
                y="품명_디스플레이",
                orientation="h",
                title="📊 26년 연간 누적 지출 TOP 10 품목",
                text="표시금액",
                color_discrete_sequence=["#1F77B4"]
            )
            fig_yearly_top.update_layout(
                template=plotly_template,
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                xaxis=dict(title="연간 누적 금액 (원)", tickformat=",.0f"),
                yaxis=dict(title="", automargin=True, tickfont=dict(size=11)),
                height=450
            )
            fig_yearly_top.update_traces(textposition="inside", textfont_color="white")
            st.plotly_chart(fig_yearly_top, use_container_width=True)
        else:
            st.info("연간 누적 지출 데이터가 존재하지 않습니다.")

    with top_col2:
        if not monthly_top10.empty:
            fig_monthly_top = px.bar(
                monthly_top10,
                x="구매금액",
                y="품명_디스플레이",
                orientation="h",
                title=f"📅 {selected_month} 당월 지출 TOP 10 품목",
                text="표시금액",
                color_discrete_sequence=["#00B4D8"]
            )
            fig_monthly_top.update_layout(
                template=plotly_template,
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                xaxis=dict(title="당월 지출 금액 (원)", tickformat=",.0f"),
                yaxis=dict(title="", automargin=True, tickfont=dict(size=11)),
                height=450
            )
            fig_monthly_top.update_traces(textposition="inside", textfont_color="white")
            st.plotly_chart(fig_monthly_top, use_container_width=True)
        else:
            st.info(f"📌 {selected_month}에 해당하는 당월 지출 명세 내역이 없습니다.")

else:
    st.warning("🚨 데이터프레임 내에 '품명' 또는 '구매금액' 컬럼명이 유실되었는지 확인해 주세요.")

st.write("---")

# 대시보드 제목 또는 섹션 헤더 (기존 코드 유지)
st.markdown("### 📋 소모품/포장재 상세 현황")
st.caption("📂 상세 데이터 조회 범위 선택 (전체 혹은 개별 월 선택 가능)")

# 1. 세션 상태(Session State) 초기화 (기본 선택값: '전체')
if "selected_month" not in st.session_state:
    st.session_state.selected_month = "전체"

# 2. 버튼에 표시될 옵션 리스트 생성 ('전체', '1월', '2월', ..., '12월')
month_options = ["전체"] + [f"{i}월" for i in range(1, 13)]

# 3. 13개의 버튼을 가로로 정렬하기 위한 컬럼 생성
cols = st.columns(len(month_options))

# 4. 각 컬럼에 버튼 배치 및 클릭 이벤트 처리
for idx, month in enumerate(month_options):
    with cols[idx]:
        # 현재 선택된 월의 버튼은 강조(primary)하고, 나머지는 기본 스타일로 표시
        button_type = "primary" if st.session_state.selected_month == month else "secondary"
        
        # 가로 폭을 꽉 채우도록 use_container_width=True 설정
        if st.button(month, key=f"btn_{month}", type=button_type, use_container_width=True):
            st.session_state.selected_month = month

selected_table_scope = st.session_state.selected_month

# "1월" → "2026-01" 형식 변환
if selected_table_scope != "전체":
    month_num = selected_table_scope.replace("월", "").zfill(2)
    selected_table_scope = f"2026-{month_num}"

if selected_table_scope == "전체":
    table_target_df = df.copy()
else:
    table_target_df = df[df["월"] == selected_table_scope].copy()

if "업체명" in table_target_df.columns and selected_vendor:
    table_target_df = table_target_df[table_target_df["업체명"].isin(selected_vendor)]
if "사용라인" in table_target_df.columns and selected_line:
    table_target_df = table_target_df[table_target_df["사용라인"].isin(selected_line)]
if "계정명" in table_target_df.columns and selected_acct:
    table_target_df = table_target_df[table_target_df["계정명"].isin(selected_acct)]
if selected_items:
    table_target_df = table_target_df[table_target_df["품명"].isin(selected_items)]

if not table_target_df.empty:
    if "현재고" in table_target_df.columns and "월 사용량" in table_target_df.columns:
        table_target_df["재고 부족 여부"] = table_target_df.apply(lambda r: "⚠️ 부족" if r["현재고"] < r["월 사용량"] * 0.3 else "정상", axis=1)
    else:
        table_target_df["재고 부족 여부"] = "정상"
        
    base_cols = ["월", "품명", "계정명"]
    optional_cols = ["상품번호(규격)", "업체명", "사용라인", "단위", "현재고", "월 사용량", "청구수량", "단가", "구매금액", "누적금액", "전월 대비 증감", "예상 다음달 사용량", "재고 부족 여부"]
    
    output_cols = base_cols + [c for c in optional_cols if c in table_target_df.columns]
    display_table = table_target_df[output_cols].sort_values(by=["월", "품명"])

    format_dict = {}
    for num_col in ["현재고", "월 사용량", "청구수량", "단가", "구매금액", "누적금액", "전월 대비 증감"]:
        if num_col in display_table.columns:
            format_dict[num_col] = "{:,.0f}"
    if "예상 다음달 사용량" in display_table.columns:
        format_dict["예상 다음달 사용량"] = "{:,.1f}"

    st.dataframe(display_table.style.format(format_dict), use_container_width=True)

    # --- [5. 데이터 익스포트 및 레포트 출력 다운로드 스테이션] ---
    st.subheader("📥 데이터 내보내기")
    down_col1, down_col2 = st.columns(2)
    
    csv_bytes = display_table.to_csv(index=False).encode('utf-8-sig')
    
    excel_buffer = io.BytesIO()
    with pd.ExcelWriter(excel_buffer, engine='xlsxwriter') as writer:
        display_table.to_excel(writer, index=False, sheet_name='소모품정산원장')
    excel_bytes = excel_buffer.getvalue()

    with down_col1:
        st.download_button(
            label=f"📄 [{selected_table_scope}] 범위 CSV 다운로드",
            data=csv_bytes,
            file_name=f"사출생산팀_소모품내역_{selected_table_scope}.csv",
            mime="text/csv"
        )
    with down_col2:
        st.download_button(
            label=f"📊 [{selected_table_scope}] 범위 Excel 다운로드",
            data=excel_bytes,
            file_name=f"사출생산팀_소모품장부_{selected_table_scope}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
else:
    st.warning("선택하신 조건의 상세 내역 데이터가 존재하지 않습니다.")