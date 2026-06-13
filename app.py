from __future__ import annotations

import sys
from pathlib import Path
import html

import plotly.express as px
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent
sys.path.append(str(PROJECT_ROOT))

from src.data_loader import load_erp_excel, DEFAULT_DATA_FILE
from src.analytics import (
    available_months, calc_kpis, monthly_trend, product_analysis,
    customer_analysis, order_shipment_analysis
)
from src.report_generator import (
    generate_management_report,
    generate_management_report_docx,
    report_lines,
    fmt_money,
    fmt_pct,
)


st.set_page_config(
    page_title="高科技設備製造業經營績效分析平台",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.title("高科技設備製造業經營績效分析平台")
st.caption("VOC / AMC / 環境監測設備公司｜ERP/Excel → Python → KPI → Plotly → Streamlit → 經營分析報告")
st.markdown(
    """
    <style>
    div[data-testid="stDownloadButton"] button {
        background-color: #0B3A75 !important;
        border-color: #0B3A75 !important;
        color: #FFFFFF !important;
    }
    div[data-testid="stDownloadButton"] button:hover {
        background-color: #082B57 !important;
        border-color: #082B57 !important;
        color: #FFFFFF !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    st.header("資料設定")
    uploaded = st.file_uploader("上傳ERP/Excel資料", type=["xlsx"])
    data_path = uploaded if uploaded else DEFAULT_DATA_FILE
    st.info("預設載入：data/高科技設備製造業_ERP模擬資料.xlsx")

sheets = load_erp_excel(data_path)
orders = sheets["Orders"]
budget = sheets["Budget"]
ar = sheets["AR_Aging"]

months = available_months(orders, budget)
default_index = months.index("2026-06") if "2026-06" in months else len(months)-1
with st.sidebar:
    month = st.selectbox("分析月份", months, index=default_index)

kpis = calc_kpis(orders, budget, ar, month)
trend_df = monthly_trend(orders, budget)
prod_df = product_analysis(orders, budget, month)
cust_df = customer_analysis(orders, month)
ship_df = order_shipment_analysis(orders)

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "經營管理總覽", "產品別分析", "客戶別分析", "接單與出貨", "經營分析報告"
])

with tab1:
    st.subheader(f"{month} 經營管理總覽")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("本月營收", fmt_money(kpis["actual_revenue"]), f"{fmt_money(kpis['budget_gap'])} vs Budget")
    c2.metric("預算達成率", fmt_pct(kpis["budget_achievement"]))
    c3.metric("毛利率", fmt_pct(kpis["gross_margin"]), f"目標 {fmt_pct(kpis['budget_gross_margin'])}")
    c4.metric("未出貨訂單", fmt_money(kpis["backlog"]))

    c5, c6, c7 = st.columns(3)
    c5.metric("本月接單", fmt_money(kpis["booking"]))
    c6.metric(
        "未收應收帳款",
        fmt_money(kpis["open_ar"]),
        f"{kpis['ar_months']:.1f} 個月｜{kpis['ar_risk_level']}",
    )
    c7.metric("逾期應收帳款", fmt_money(kpis["overdue_ar"]), fmt_pct(kpis["overdue_ratio"]))
    st.caption("AR風險分級：<= 2 個月＝正常；2 - 3 個月＝需追蹤；> 3 個月＝高風險；> 4 個月＝重大現金流風險。")

    fig = px.line(
        trend_df, x="Month", y=["Revenue", "BudgetRevenue"],
        markers=True, title="月營收 vs 預算趨勢"
    )
    fig.update_layout(yaxis_title="金額（NTD）", xaxis_title="月份", legend_title="")
    st.plotly_chart(fig, use_container_width=True)

with tab2:
    st.subheader("產品別經營分析")
    col1, col2 = st.columns([1, 1])
    with col1:
        fig = px.bar(
            prod_df, x="Product", y=["Revenue", "BudgetRevenue"],
            barmode="group", title="產品別營收與預算"
        )
        fig.update_layout(yaxis_title="金額（NTD）", xaxis_title="")
        st.plotly_chart(fig, use_container_width=True)
    with col2:
        fig = px.bar(
            prod_df, x="Product", y="GrossMarginPct",
            title="產品別毛利率"
        )
        fig.update_layout(yaxis_tickformat=".1%", yaxis_title="毛利率", xaxis_title="")
        st.plotly_chart(fig, use_container_width=True)
    st.dataframe(prod_df, use_container_width=True)

with tab3:
    st.subheader("客戶別分析")
    fig = px.bar(cust_df, x="Customer", y="Revenue", color="Segment", title="客戶營收貢獻排名")
    fig.update_layout(yaxis_title="金額（NTD）", xaxis_title="")
    st.plotly_chart(fig, use_container_width=True)
    st.dataframe(cust_df, use_container_width=True)

with tab4:
    st.subheader("接單與出貨分析")
    fig = px.line(ship_df, x="Month", y=["Booking", "Shipment"], markers=True, title="接單與出貨趨勢")
    fig.update_layout(yaxis_title="金額（NTD）", xaxis_title="月份", legend_title="")
    st.plotly_chart(fig, use_container_width=True)

    backlog = orders[orders["Status"].isin(["待驗收", "生產中"])].copy()
    st.markdown("#### 未出貨訂單追蹤")
    st.dataframe(
        backlog[["OrderID", "OrderDate", "Customer", "Product", "SalesAmount", "Status", "ExpectedShipDate"]]
        .sort_values("ExpectedShipDate")
        .head(30),
        use_container_width=True
    )

with tab5:
    st.subheader("經營分析報告")
    report = generate_management_report(kpis, prod_df, cust_df, orders)
    st.markdown("自動產生管理報告")
    report_html = "<br>".join(html.escape(line) for line in report_lines(report))
    st.markdown(
        f"""
        <div style="
            background: #ffffff;
            border: 1px solid #d9dee7;
            border-radius: 8px;
            color: #1f2937;
            font-size: 15px;
            line-height: 1.8;
            padding: 18px 20px;
            white-space: normal;
        ">
            {report_html}
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.download_button(
        "下載管理報告.docx",
        data=generate_management_report_docx(report),
        file_name=f"經營分析報告_{month}.docx",
        mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        type="primary",
        key=f"download_report_{month}",
    )
