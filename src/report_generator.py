from __future__ import annotations

from io import BytesIO
from zipfile import ZIP_DEFLATED, ZipFile
import html

import pandas as pd

from src.analytics import normalize_month_label, normalize_month_series


def fmt_money(value: float) -> str:
    return f"NT$ {value:,.0f}"


def fmt_pct(value: float) -> str:
    if value is None or pd.isna(value):
        return "0.0%"
    return f"{value * 100:.1f}%"


def report_lines(report: str) -> list[str]:
    return [line.strip() for line in report.splitlines() if line.strip()]


def generate_management_report_docx(report: str) -> bytes:
    paragraphs = "\n".join(
        f"<w:p><w:r><w:t>{html.escape(line)}</w:t></w:r></w:p>"
        for line in report_lines(report)
    )
    content_types = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
</Types>"""
    rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>"""
    document = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:body>
    {paragraphs}
    <w:sectPr>
      <w:pgSz w:w="11906" w:h="16838"/>
      <w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440"/>
    </w:sectPr>
  </w:body>
</w:document>"""

    output = BytesIO()
    with ZipFile(output, "w", ZIP_DEFLATED) as docx:
        docx.writestr("[Content_Types].xml", content_types)
        docx.writestr("_rels/.rels", rels)
        docx.writestr("word/document.xml", document)
    return output.getvalue()


def explain_unrecognized_product_revenue(
    orders: pd.DataFrame,
    month: str,
    product: str,
) -> str:
    month_key = normalize_month_label(month)

    order_month = normalize_month_series(orders["OrderMonth"])
    product_orders = orders[
        order_month.eq(month_key)
        & orders["Product"].astype(str).str.strip().eq(str(product).strip())
    ].copy()

    if product_orders.empty:
        return ""

    status = product_orders["Status"].astype(str).str.strip()
    booking = float(product_orders["SalesAmount"].sum())
    status_counts = status.value_counts()
    status_text = "、".join(f"{status} {count} 筆" for status, count in status_counts.items())
    shipped_not_recognized = int(status.eq("已出貨").sum())

    reason_parts = []
    if shipped_not_recognized:
        reason_parts.append(f"已出貨但尚未達到認列條件 {shipped_not_recognized} 筆")
    if any(status in status_counts.index for status in ["待驗收", "生產中"]):
        reason_parts.append("待驗收或生產中訂單尚未完成認列")

    reason_text = "；".join(reason_parts) if reason_parts else "尚未符合本月營收認列條件"
    return (
        f"補充說明：{month_key} {product} 雖有接單 {fmt_money(booking)}，"
        f"但本月尚無已認列營收；訂單狀態為 {status_text}，原因是{reason_text}。"
    )


def generate_management_report(
    kpis: dict,
    product_df: pd.DataFrame,
    customer_df: pd.DataFrame,
    orders: pd.DataFrame | None = None,
) -> str:
    """本專案目前未串接 Ollama / OpenAI，經營分析報告是以 Python 規則型分析邏輯產生。
    正式導入企業時，可再替換為本地 Ollama 或 OpenAI API 產生更自然的管理分析文字。
    """
    month = kpis["analysis_month"]
    revenue = kpis["actual_revenue"]
    budget = kpis["budget_revenue"]
    achievement = kpis["budget_achievement"]
    gap = kpis["budget_gap"]
    gm = kpis["gross_margin"]

    top_product = product_df.iloc[0] if len(product_df) else None
    weak_product = (
        product_df.sort_values("AchievementRate", ascending=True).iloc[0]
        if len(product_df) and "AchievementRate" in product_df.columns
        else None
    )
    top_customer = customer_df.iloc[0] if len(customer_df) else None

    lines = []
    lines.append(f"【{month} 經營分析摘要】")
    lines.append(
        f"本月認列營收為 {fmt_money(revenue)}，預算為 {fmt_money(budget)}，"
        f"預算達成率 {fmt_pct(achievement)}，差異 {fmt_money(gap)}。"
    )
    lines.append(f"本月毛利率為 {fmt_pct(gm)}，需持續追蹤產品組合、材料成本與專案驗收時程。")

    if top_product is not None:
        lines.append(
            f"產品別觀察：{top_product['Product']} 為本月主要營收來源，"
            f"營收 {fmt_money(top_product['Revenue'])}，毛利率 {fmt_pct(top_product['GrossMarginPct'])}。"
        )

    if weak_product is not None:
        lines.append(
            f"差異風險：{weak_product['Product']} 的預算達成率為 {fmt_pct(weak_product['AchievementRate'])}，"
            "建議檢討接單轉出貨、驗收進度與成本結構。"
        )
        if (
            orders is not None
            and float(weak_product.get("Revenue", 0)) == 0
            and float(weak_product.get("BudgetRevenue", 0)) > 0
        ):
            explanation = explain_unrecognized_product_revenue(
                orders,
                month,
                str(weak_product["Product"]),
            )
            if explanation:
                lines.append(explanation)

    if top_customer is not None:
        lines.append(
            f"客戶別觀察：{top_customer['Customer']} 為本月主要貢獻客戶，"
            f"營收 {fmt_money(top_customer['Revenue'])}。建議持續追蹤後續擴廠與維護服務機會。"
        )

    if kpis["open_ar"] > 0:
        lines.append(
            f"應收帳款提醒：未收款中逾期金額為 {fmt_money(kpis['overdue_ar'])}，"
            f"逾期比率 {fmt_pct(kpis['overdue_ratio'])}。"
            f"未收應收帳款約當 {kpis.get('ar_months', 0):.1f} 個月營收，"
            f"AR風險分級為「{kpis.get('ar_risk_level', '未分級')}」，"
            "建議由業務與財務共同追蹤回收計畫。"
        )

    lines.append("管理建議：下月經營會議可聚焦三項議題：高毛利產品推廣、出貨/驗收排程管理、低毛利專案成本改善。")
    return "\n\n".join(lines)
