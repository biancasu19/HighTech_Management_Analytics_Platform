from __future__ import annotations

import sys
from pathlib import Path

from pptx import Presentation
from pptx.util import Inches, Pt

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(PROJECT_ROOT))

from src.data_loader import load_erp_excel
from src.analytics import calc_kpis, product_analysis, customer_analysis
from src.report_generator import generate_management_report, fmt_money, fmt_pct


def add_title(slide, title, subtitle=""):
    slide.shapes.title.text = title
    slide.shapes.title.text_frame.paragraphs[0].font.size = Pt(30)
    if subtitle:
        box = slide.shapes.add_textbox(Inches(0.7), Inches(1.35), Inches(8.8), Inches(0.4))
        p = box.text_frame.paragraphs[0]
        p.text = subtitle
        p.font.size = Pt(14)


def add_bullets(slide, items, x=0.8, y=1.7, w=8.7, h=4.8, size=18):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.clear()
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = item
        p.level = 0
        p.font.size = Pt(size)


def main(month: str = "2026-06") -> None:
    sheets = load_erp_excel()
    orders = sheets["Orders"]
    budget = sheets["Budget"]
    ar = sheets["AR_Aging"]
    kpis = calc_kpis(orders, budget, ar, month)
    prod_df = product_analysis(orders, budget, month)
    cust_df = customer_analysis(orders, month)
    report = generate_management_report(kpis, prod_df, cust_df, orders)

    prs = Presentation()

    slide = prs.slides.add_slide(prs.slide_layouts[0])
    slide.shapes.title.text = "高科技設備製造業經營月會簡報"
    slide.placeholders[1].text = f"分析月份：{month}｜VOC / AMC / 環境監測設備"

    slide = prs.slides.add_slide(prs.slide_layouts[5])
    add_title(slide, "一、經營績效總覽")
    add_bullets(slide, [
        f"本月營收：{fmt_money(kpis['actual_revenue'])}",
        f"預算達成率：{fmt_pct(kpis['budget_achievement'])}",
        f"本月毛利率：{fmt_pct(kpis['gross_margin'])}",
        f"未出貨訂單：{fmt_money(kpis['backlog'])}",
        f"逾期應收帳款：{fmt_money(kpis['overdue_ar'])}",
    ])

    slide = prs.slides.add_slide(prs.slide_layouts[5])
    add_title(slide, "二、產品別營收與毛利")
    items = []
    for _, row in prod_df.head(4).iterrows():
        items.append(f"{row['Product']}：營收 {fmt_money(row['Revenue'])}｜毛利率 {fmt_pct(row['GrossMarginPct'])}｜達成率 {fmt_pct(row['AchievementRate'])}")
    add_bullets(slide, items, size=15)

    slide = prs.slides.add_slide(prs.slide_layouts[5])
    add_title(slide, "三、客戶貢獻分析")
    items = []
    for _, row in cust_df.head(5).iterrows():
        items.append(f"{row['Customer']}：營收 {fmt_money(row['Revenue'])}｜毛利率 {fmt_pct(row['GrossMarginPct'])}")
    add_bullets(slide, items, size=16)

    slide = prs.slides.add_slide(prs.slide_layouts[5])
    add_title(slide, "四、經營分析與管理建議")
    add_bullets(slide, report.split("\n\n"), size=14)

    out_dir = PROJECT_ROOT / "outputs"
    out_dir.mkdir(exist_ok=True)
    out_path = out_dir / f"經營月會簡報_{month}.pptx"
    prs.save(out_path)
    print(f"已產生：{out_path}")


if __name__ == "__main__":
    main()
