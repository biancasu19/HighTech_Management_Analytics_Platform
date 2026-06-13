from __future__ import annotations

from pathlib import Path
import pandas as pd

from src.analytics import (
    AR_NUMERIC_COLS,
    BUDGET_NUMERIC_COLS,
    ORDER_NUMERIC_COLS,
    convert_numeric_columns,
)


DEFAULT_DATA_FILE = Path(__file__).resolve().parents[1] / "data" / "高科技設備製造業_ERP模擬資料.xlsx"
ORDER_DATE_COLS = ["OrderDate", "ExpectedShipDate", "ActualShipDate"]
AR_DATE_COLS = ["InvoiceDate", "DueDate"]


def convert_date_columns(df: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    df = df.copy()
    for col in columns:
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce")
    return df


def load_erp_excel(file_path: str | Path = DEFAULT_DATA_FILE) -> dict[str, pd.DataFrame]:
    """讀取模擬 ERP / Excel 資料。

    Returns:
        dict: Orders, Budget, Customers, Products, AR_Aging, Parameters
    """
    file_path = Path(file_path)
    if not file_path.exists():
        raise FileNotFoundError(f"找不到資料檔：{file_path}")

    sheets = pd.read_excel(file_path, sheet_name=None)
    required = ["Orders", "Budget", "Customers", "Products", "AR_Aging"]
    missing = [name for name in required if name not in sheets]
    if missing:
        raise ValueError(f"Excel缺少工作表：{missing}")

    sheets["Orders"] = convert_numeric_columns(
        convert_date_columns(sheets["Orders"], ORDER_DATE_COLS),
        ORDER_NUMERIC_COLS,
    )
    sheets["Budget"] = convert_numeric_columns(sheets["Budget"], BUDGET_NUMERIC_COLS)
    sheets["AR_Aging"] = convert_numeric_columns(
        convert_date_columns(sheets["AR_Aging"], AR_DATE_COLS),
        AR_NUMERIC_COLS,
    )
    return sheets
