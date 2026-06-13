from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(PROJECT_ROOT))

from src.data_loader import load_erp_excel
from src.analytics import calc_kpis, product_analysis, customer_analysis
from src.report_generator import generate_management_report, generate_management_report_docx


def main(month: str = "2026-06") -> None:
    sheets = load_erp_excel()
    orders = sheets["Orders"]
    budget = sheets["Budget"]
    ar = sheets["AR_Aging"]

    kpis = calc_kpis(orders, budget, ar, month)
    prod_df = product_analysis(orders, budget, month)
    cust_df = customer_analysis(orders, month)

    report = generate_management_report(kpis, prod_df, cust_df, orders)
    output_dir = PROJECT_ROOT / "outputs"
    output_dir.mkdir(exist_ok=True)
    output_path = output_dir / f"經營分析報告_{month}.docx"
    output_path.write_bytes(generate_management_report_docx(report))
    print(f"已產生：{output_path}")


if __name__ == "__main__":
    main()
