# streamlit_cyber_incidents_app.py
# Streamlit app: Korean Cyber Incidents — interactive analysis & visualizations
# How to run: save this file as app.py, then run: `streamlit run app.py`
# Requirements (example):
# streamlit, pandas, plotly, matplotlib, numpy

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from io import BytesIO
import os

st.set_page_config(page_title="Korean Cyber Incidents Dashboard",
                   layout="wide",
                   initial_sidebar_state="expanded")

# ---------------------------- Helpers & Caching ----------------------------
@st.cache_data
def load_data():
    """현재 파이썬 파일과 같은 폴더에 있는 CSV 파일을 자동으로 불러옵니다."""
    current_dir = os.path.dirname(os.path.abspath(__file__))
    csv_path = os.path.join(current_dir, "Korean_Cyber_Incidents_Merged_Augmented.csv")
    
    if not os.path.exists(csv_path):
        st.error(f"CSV 파일이 현재 폴더에 없습니다: {csv_path}")
        return pd.DataFrame()

    df = pd.read_csv(csv_path)

    # 기본 전처리
    if 'Year' in df.columns:
        df['Year'] = pd.to_numeric(df['Year'], errors='coerce')
    if 'Records_Exposed' in df.columns:
        df['Records_Exposed'] = pd.to_numeric(df['Records_Exposed'], errors='coerce').fillna(0).astype(int)
    if 'Financial_Impact_USD' in df.columns:
        df['Financial_Impact_USD'] = pd.to_numeric(df['Financial_Impact_USD'], errors='coerce').fillna(0)
    if 'Response_Time_Days' in df.columns:
        df['Response_Time_Days'] = pd.to_numeric(df['Response_Time_Days'], errors='coerce').fillna(np.nan)

    return df


def to_excel_bytes(df: pd.DataFrame) -> bytes:
    buffer = BytesIO()
    with pd.ExcelWriter(buffer, engine='xlsxwriter') as writer:
        df.to_excel(writer, index=False, sheet_name='filtered')
        writer.save()
    return buffer.getvalue()

# ---------------------------- Load Data ----------------------------
df = load_data()
if df.empty:
    st.stop()

# ---------------------------- Sidebar Controls ----------------------------
st.sidebar.title("필터 설정")

min_year = int(df['Year'].min()) if 'Year' in df.columns else None
max_year = int(df['Year'].max()) if 'Year' in df.columns else None
if min_year and max_year:
    year_range = st.sidebar.slider("연도 범위", min_value=min_year, max_value=max_year, value=(min_year, max_year))
else:
    year_range = None

attack_types = st.sidebar.multiselect("공격 유형 (Attack_Type)", options=sorted(df['Attack_Type'].dropna().unique()), default=None)
industries = st.sidebar.multiselect("대상 산업 (Target_Industry)", options=sorted(df['Target_Industry'].dropna().unique()), default=None)
sensitivity = st.sidebar.multiselect("데이터 민감도 (Data_Sensitivity)", options=sorted(df['Data_Sensitivity'].dropna().unique()), default=None)
show_only_email_compromised = st.sidebar.checkbox("이메일 손상(Email_Compromised)만 보기", value=False)

# ---------------------------- Filtering ----------------------------
filtered = df.copy()
if year_range is not None:
    filtered = filtered[(filtered['Year'] >= year_range[0]) & (filtered['Year'] <= year_range[1])]
if attack_types:
    filtered = filtered[filtered['Attack_Type'].isin(attack_types)]
if industries:
    filtered = filtered[filtered['Target_Industry'].isin(industries)]
if sensitivity:
    filtered = filtered[filtered['Data_Sensitivity'].isin(sensitivity)]
if show_only_email_compromised and 'Email_Compromised' in filtered.columns:
    filtered = filtered[filtered['Email_Compromised'] == 1]

# ---------------------------- KPIs ----------------------------
st.title("🇰🇷 Korean Cyber Incidents — Dashboard")

kpi1, kpi2, kpi3, kpi4 = st.columns(4)
with kpi1:
    st.metric(label="사건 수(필터 적용)", value=f"{len(filtered)}")
with kpi2:
    st.metric(label="총 유출 레코드 수", value=f"{int(filtered['Records_Exposed'].sum()):,}")
with kpi3:
    st.metric(label="총 재정 피해(USD)", value=f"${float(filtered['Financial_Impact_USD'].sum()):,.0f}")
with kpi4:
    avg_resp = float(filtered['Response_Time_Days'].mean()) if 'Response_Time_Days' in filtered.columns else np.nan
    st.metric(label="평균 대응 시간(일)", value=f"{avg_resp:.1f}" if not np.isnan(avg_resp) else "-")

st.markdown("---")

# ---------------------------- Tabs ----------------------------
tabs = st.tabs(["요약(Overview)", "시각화(Charts)", "표(Table)", "분석 리포트(Report)"])

with tabs[0]:
    st.header("데이터 요약")
    with st.expander("데이터 보기"):
        st.dataframe(filtered.reset_index(drop=True))
    st.subheader("기초 통계")
    st.write(filtered.describe(include='all'))

with tabs[1]:
    st.header("시각화")

    # 1) 연도별 사건 수
    if 'Year' in filtered.columns:
        year_count = filtered.groupby('Year').size().reset_index(name='count')
        fig_year = px.bar(year_count, x='Year', y='count', title='연도별 사건 수')
        st.plotly_chart(fig_year, use_container_width=True)

    # 2) 공격 유형 분포
    if 'Attack_Type' in filtered.columns:
        type_count = filtered['Attack_Type'].value_counts().reset_index()
        type_count.columns = ['Attack_Type', 'count']
        fig_pie = px.pie(type_count, names='Attack_Type', values='count', title='공격 유형 분포', hole=0.3)
        st.plotly_chart(fig_pie, use_container_width=True)

    # 3) 산업별 재정 피해 상자그림
    if 'Target_Industry' in filtered.columns:
        fig_box = px.box(filtered, x='Target_Industry', y='Financial_Impact_USD', title='산업별 재정 피해')
        st.plotly_chart(fig_box, use_container_width=True)

    # 4) 대응 시간 vs 피해액 산점도
    if 'Response_Time_Days' in filtered.columns:
        scatter = filtered.dropna(subset=['Response_Time_Days', 'Financial_Impact_USD'])
        fig_scatter = px.scatter(scatter, x='Response_Time_Days', y='Financial_Impact_USD', color='Attack_Type', title='대응 시간 vs 재정 피해')
        st.plotly_chart(fig_scatter, use_container_width=True)

with tabs[2]:
    st.header("필터된 데이터 표")
    st.dataframe(filtered)

    csv = filtered.to_csv(index=False).encode('utf-8-sig')
    st.download_button(label='CSV로 다운로드', data=csv, file_name='filtered_data.csv', mime='text/csv')

with tabs[3]:
    st.header("자동 리포트")
    report = f"""
    총 사건 수: {len(filtered)}\n
    분석 기간: {int(filtered['Year'].min())} - {int(filtered['Year'].max())}\n
    가장 많은 공격 유형: {filtered['Attack_Type'].mode()[0]}\n
    가장 많이 공격받은 산업: {filtered['Target_Industry'].mode()[0]}\n
    총 재정 피해액(USD): ${filtered['Financial_Impact_USD'].sum():,.0f}\n
    평균 대응 시간: {filtered['Response_Time_Days'].mean():.1f}일
    """
    st.code(report)

st.markdown("---")
st.write("이 대시보드는 동일 폴더 내 CSV 파일을 자동으로 불러옵니다. Streamlit에서 바로 실행 가능합니다.")