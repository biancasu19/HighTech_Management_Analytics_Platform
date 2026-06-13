from __future__ import annotations

from datetime import datetime

import pandas as pd

ORDER_NUMERIC_COLS = [
    "Qty",
    "SalesAmount",
    "MaterialCost",
    "LaborCost",
    "OverheadCost",
    "OutsourceCost",
    "TotalCost",
    "GrossProfit",
    "GrossMarginPct",
]
BUDGET_NUMERIC_COLS = ["BudgetRevenue", "BudgetGrossMarginPct", "BudgetGrossProfit"]
AR_NUMERIC_COLS = ["InvoiceAmount", "DaysOverdue"]


def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """清理欄位名稱前後空白，避免 CSV / Excel 欄位含空白造成 KeyError。"""
    df = df.copy()
    df.columns = df.columns.astype(str).str.strip()
    return df


def to_number(series: pd.Series) -> pd.Series:
    """將金額或數值欄位轉成 float，支援千分位逗號與空白。"""
    return pd.to_numeric(
        series.astype(str)
        .str.replace(",", "", regex=False)
        .str.strip()
        .replace({"": "0", "nan": "0", "None": "0"}),
        errors="coerce",
    ).fillna(0)


def normalize_month_label(value) -> str:
    """將月份欄位統一為 YYYY-MM，支援 26-Jun 與 2026-06 等常見格式。"""
    if pd.isna(value):
        return ""

    text = str(value).strip()
    if not text:
        return ""

    for fmt in ("%Y-%m", "%Y/%m", "%Y%m", "%y-%b", "%y-%B", "%b-%y", "%B-%y"):
        try:
            return datetime.strptime(text, fmt).strftime("%Y-%m")
        except ValueError:
            pass

    parsed = pd.to_datetime(text, errors="coerce")
    if pd.notna(parsed):
        return parsed.strftime("%Y-%m")

    return text


def normalize_month_series(series: pd.Series) -> pd.Series:
    return series.map(normalize_month_label)


def convert_numeric_columns(df: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    df = df.copy()
    for col in columns:
        if col in df.columns:
            df[col] = to_number(df[col])
    return df


def require_columns(df: pd.DataFrame, required: set[str], label: str) -> None:
    missing = required - set(df.columns)
    if missing:
        raise KeyError(f"{label} 缺少必要欄位：{sorted(missing)}")


def with_month_key(df: pd.DataFrame, source_col: str, key_col: str = "MonthKey") -> pd.DataFrame:
    return df.assign(**{key_col: normalize_month_series(df[source_col])})


def filter_by_month(df: pd.DataFrame, source_col: str, month: str) -> pd.DataFrame:
    month_key = normalize_month_label(month)
    return df[normalize_month_series(df[source_col]).eq(month_key)].copy()


def prepare_orders(orders: pd.DataFrame) -> pd.DataFrame:
    return convert_numeric_columns(normalize_columns(orders), ORDER_NUMERIC_COLS)


def prepare_budget(budget: pd.DataFrame) -> pd.DataFrame:
    return convert_numeric_columns(normalize_columns(budget), BUDGET_NUMERIC_COLS)


def prepare_ar(ar: pd.DataFrame) -> pd.DataFrame:
    return convert_numeric_columns(normalize_columns(ar), AR_NUMERIC_COLS)


def ar_risk_level(ar_months: float) -> str:
    if ar_months <= 2:
        return "正常"
    if ar_months <= 3:
        return "需追蹤"
    if ar_months <= 4:
        return "高風險"
    return "重大現金流風險"


def available_months(orders: pd.DataFrame, budget: pd.DataFrame) -> list[str]:
    orders = normalize_columns(orders)
    budget = normalize_columns(budget)

    months = set()
    for col in ["OrderMonth", "RecognitionMonth"]:
        if col in orders.columns:
            month_values = normalize_month_series(orders[col])
            months |= set(month_values[month_values.ne("")].tolist())

    if "Month" in budget.columns:
        month_values = normalize_month_series(budget["Month"])
        months |= set(month_values[month_values.ne("")].tolist())

    return sorted(months)


def filter_month(orders: pd.DataFrame, month: str) -> pd.DataFrame:
    orders = prepare_orders(orders)
    return filter_by_month(orders, "RecognitionMonth", month)


def calc_kpis(orders: pd.DataFrame, budget: pd.DataFrame, ar: pd.DataFrame, month: str) -> dict:
    orders = prepare_orders(orders)
    budget = prepare_budget(budget)
    ar = prepare_ar(ar)
    month_key = normalize_month_label(month)

    required_orders = {"RecognitionMonth", "OrderMonth", "SalesAmount", "GrossProfit", "Status"}
    required_budget = {"Month", "BudgetRevenue", "BudgetGrossProfit"}
    required_ar = {"PaidFlag", "DaysOverdue", "InvoiceAmount"}

    missing_ar = required_ar - set(ar.columns)

    require_columns(orders, required_orders, "Orders")
    require_columns(budget, required_budget, "Budget")
    if missing_ar:
        raise KeyError(
            f"AR_Aging 缺少必要欄位：{sorted(missing_ar)}。"
            "請確認 ar_aging_sample.csv 與 Excel 的 AR_Aging 工作表含有 "
            "InvoiceAmount、PaidFlag、DaysOverdue。"
        )

    actual = filter_by_month(orders, "RecognitionMonth", month_key)
    actual_revenue = float(actual["SalesAmount"].sum())
    actual_gp = float(actual["GrossProfit"].sum())
    actual_gm = actual_gp / actual_revenue if actual_revenue else 0

    budget_m = filter_by_month(budget, "Month", month_key)
    budget_revenue = float(budget_m["BudgetRevenue"].sum())
    budget_gp = float(budget_m["BudgetGrossProfit"].sum())
    budget_gm = budget_gp / budget_revenue if budget_revenue else 0

    order_m = filter_by_month(orders, "OrderMonth", month_key)
    booking = float(order_m["SalesAmount"].sum())

    budget_achievement = actual_revenue / budget_revenue if budget_revenue else 0
    shipment_achievement = budget_achievement

    unshipped = orders[orders["Status"].astype(str).isin(["待驗收", "生產中"])].copy()
    backlog = float(unshipped["SalesAmount"].sum())

    ar_open = ar[ar["PaidFlag"].astype(str).str.upper().str.strip().eq("N")].copy()
    overdue_ar = float(ar_open.loc[ar_open["DaysOverdue"] > 0, "InvoiceAmount"].sum())
    ar_total = float(ar_open["InvoiceAmount"].sum())
    overdue_ratio = overdue_ar / ar_total if ar_total else 0
    ar_months = ar_total / actual_revenue if actual_revenue else 0

    return {
        "analysis_month": month_key,
        "actual_revenue": actual_revenue,
        "budget_revenue": budget_revenue,
        "budget_gap": actual_revenue - budget_revenue,
        "budget_achievement": budget_achievement,
        "gross_profit": actual_gp,
        "gross_margin": actual_gm,
        "budget_gross_margin": budget_gm,
        "booking": booking,
        "shipment_achievement": shipment_achievement,
        "backlog": backlog,
        "open_ar": ar_total,
        "ar_months": ar_months,
        "ar_risk_level": ar_risk_level(ar_months),
        "overdue_ar": overdue_ar,
        "overdue_ratio": overdue_ratio,
    }


def monthly_trend(orders: pd.DataFrame, budget: pd.DataFrame) -> pd.DataFrame:
    orders = prepare_orders(orders)
    budget = prepare_budget(budget)

    orders = with_month_key(orders, "RecognitionMonth", "RecognitionMonthKey")
    budget = with_month_key(budget, "Month")

    actual = (
        orders[orders["RecognitionMonthKey"].ne("")]
        .groupby("RecognitionMonthKey", as_index=False)
        .agg(Revenue=("SalesAmount", "sum"), GrossProfit=("GrossProfit", "sum"))
        .rename(columns={"RecognitionMonthKey": "Month"})
    )

    actual["GrossMarginPct"] = actual["GrossProfit"] / actual["Revenue"].replace({0: pd.NA})

    b = (
        budget[budget["MonthKey"].ne("")]
        .groupby("MonthKey", as_index=False)
        .agg(
            BudgetRevenue=("BudgetRevenue", "sum"),
            BudgetGrossProfit=("BudgetGrossProfit", "sum"),
        )
        .rename(columns={"MonthKey": "Month"})
    )

    df = pd.merge(b, actual, on="Month", how="left").fillna(0)
    df["AchievementRate"] = df["Revenue"] / df["BudgetRevenue"].replace({0: pd.NA})
    return df.sort_values("Month")


def product_analysis(orders: pd.DataFrame, budget: pd.DataFrame, month: str) -> pd.DataFrame:
    orders = prepare_orders(orders)
    budget = prepare_budget(budget)
    month_key = normalize_month_label(month)

    actual = filter_by_month(orders, "RecognitionMonth", month_key)

    p = (
        actual.groupby("Product", as_index=False)
        .agg(
            Revenue=("SalesAmount", "sum"),
            GrossProfit=("GrossProfit", "sum"),
            Qty=("Qty", "sum"),
        )
    )

    p["GrossMarginPct"] = p["GrossProfit"] / p["Revenue"].replace({0: pd.NA})

    b = (
        filter_by_month(budget, "Month", month_key)
        .groupby("Product", as_index=False)
        .agg(BudgetRevenue=("BudgetRevenue", "sum"))
    )

    out = pd.merge(b, p, on="Product", how="outer").fillna(0)
    out["BudgetGap"] = out["Revenue"] - out["BudgetRevenue"]
    out["AchievementRate"] = out["Revenue"] / out["BudgetRevenue"].replace({0: pd.NA})
    return out.sort_values("Revenue", ascending=False)


def customer_analysis(orders: pd.DataFrame, month: str, top_n: int = 10) -> pd.DataFrame:
    orders = prepare_orders(orders)
    month_key = normalize_month_label(month)

    actual = filter_by_month(orders, "RecognitionMonth", month_key)

    c = (
        actual.groupby(["Customer", "Segment"], as_index=False)
        .agg(
            Revenue=("SalesAmount", "sum"),
            GrossProfit=("GrossProfit", "sum"),
            Orders=("OrderID", "count"),
        )
    )

    c["GrossMarginPct"] = c["GrossProfit"] / c["Revenue"].replace({0: pd.NA})
    return c.sort_values("Revenue", ascending=False).head(top_n)


def order_shipment_analysis(orders: pd.DataFrame) -> pd.DataFrame:
    orders = prepare_orders(orders)
    orders = with_month_key(orders, "OrderMonth", "OrderMonthKey")
    orders = with_month_key(orders, "RecognitionMonth", "RecognitionMonthKey")

    booking = (
        orders[orders["OrderMonthKey"].ne("")]
        .groupby("OrderMonthKey", as_index=False)
        .agg(Booking=("SalesAmount", "sum"))
        .rename(columns={"OrderMonthKey": "Month"})
    )

    shipment = (
        orders[orders["RecognitionMonthKey"].ne("")]
        .groupby("RecognitionMonthKey", as_index=False)
        .agg(Shipment=("SalesAmount", "sum"))
        .rename(columns={"RecognitionMonthKey": "Month"})
    )

    df = pd.merge(booking, shipment, on="Month", how="outer").fillna(0).sort_values("Month")
    return df
