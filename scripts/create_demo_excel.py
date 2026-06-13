from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"

orders_path = DATA_DIR / "orders_sample.csv"
budget_path = DATA_DIR / "budget_sample.csv"
ar_path = DATA_DIR / "ar_aging_sample.csv"
output_path = DATA_DIR / "高科技設備製造業_ERP模擬資料.xlsx"


def read_csv_clean(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(f"找不到資料檔：{path}")
    df = pd.read_csv(path, encoding="utf-8-sig")
    df.columns = df.columns.astype(str).str.strip()
    return df


def to_number(df: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    df = df.copy()
    for col in cols:
        if col in df.columns:
            df[col] = (
                df[col].astype(str)
                .str.replace(",", "", regex=False)
                .str.strip()
                .replace({"": "0", "nan": "0", "None": "0"})
            )
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)
    return df


orders = read_csv_clean(orders_path)
budget = read_csv_clean(budget_path)
ar_aging = read_csv_clean(ar_path)

orders = to_number(
    orders,
    [
        "Qty",
        "SalesAmount",
        "MaterialCost",
        "LaborCost",
        "OverheadCost",
        "OutsourceCost",
        "TotalCost",
        "GrossProfit",
        "GrossMarginPct",
    ],
)

budget = to_number(
    budget,
    [
        "BudgetRevenue",
        "BudgetGrossMarginPct",
        "BudgetGrossProfit",
    ],
)

ar_aging = to_number(
    ar_aging,
    [
        "InvoiceAmount",
        "DaysOverdue",
    ],
)

# 日期欄位轉換
for col in ["OrderDate", "ExpectedShipDate", "ActualShipDate", "InvoiceDate", "DueDate"]:
    if col in orders.columns:
        orders[col] = pd.to_datetime(orders[col], errors="coerce")
    if col in ar_aging.columns:
        ar_aging[col] = pd.to_datetime(ar_aging[col], errors="coerce")

# 必要欄位檢查
required_orders = [
    "OrderID",
    "OrderDate",
    "OrderMonth",
    "RecognitionMonth",
    "CustomerID",
    "Customer",
    "ProductID",
    "Product",
    "SalesAmount",
    "Status",
    "Segment",
    "GrossProfit",
]

required_budget = [
    "Month",
    "ProductID",
    "Product",
    "BudgetRevenue",
    "BudgetGrossMarginPct",
    "BudgetGrossProfit",
]

required_ar = [
    "InvoiceNo",
    "OrderID",
    "CustomerID",
    "Customer",
    "InvoiceDate",
    "DueDate",
    "InvoiceAmount",
    "PaidFlag",
    "DaysOverdue",
]

missing_orders = [c for c in required_orders if c not in orders.columns]
missing_budget = [c for c in required_budget if c not in budget.columns]
missing_ar = [c for c in required_ar if c not in ar_aging.columns]

if missing_orders:
    raise ValueError(f"orders_sample.csv 缺少欄位：{missing_orders}")

if missing_budget:
    raise ValueError(f"budget_sample.csv 缺少欄位：{missing_budget}")

if missing_ar:
    raise ValueError(f"ar_aging_sample.csv 缺少欄位：{missing_ar}")

# 主檔：由 Orders 產生，保持與訂單勾稽
customer_cols = ["CustomerID", "Customer"]
if "Segment" in orders.columns:
    customer_cols.append("Segment")
if "Region" in orders.columns:
    customer_cols.append("Region")

customers = (
    orders[customer_cols]
    .drop_duplicates()
    .sort_values("CustomerID")
    .reset_index(drop=True)
)

product_cols = ["ProductID", "Product"]
if "ProjectType" in orders.columns:
    # ProjectType 是訂單層級，產品主檔不強制放入
    pass

products = (
    orders[product_cols]
    .drop_duplicates()
    .sort_values("ProductID")
    .reset_index(drop=True)
)

# 參數表，方便說明作品資料邏輯
parameters = pd.DataFrame(
    [
        {"Parameter": "資料來源", "Value": "orders_sample.csv / budget_sample.csv / ar_aging_sample.csv"},
        {"Parameter": "營收認列依據", "Value": "Orders.RecognitionMonth"},
        {"Parameter": "預算達成率", "Value": "Orders.SalesAmount ÷ Budget.BudgetRevenue"},
        {"Parameter": "應收帳款", "Value": "AR_Aging.PaidFlag = N"},
        {"Parameter": "逾期應收帳款", "Value": "AR_Aging.PaidFlag = N 且 DaysOverdue > 0"},
        {"Parameter": "AR勾稽", "Value": "AR_Aging.OrderID 對應 Orders.OrderID；InvoiceAmount 對應 SalesAmount"},
    ]
)

with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
    orders.to_excel(writer, sheet_name="Orders", index=False)
    budget.to_excel(writer, sheet_name="Budget", index=False)
    customers.to_excel(writer, sheet_name="Customers", index=False)
    products.to_excel(writer, sheet_name="Products", index=False)
    ar_aging.to_excel(writer, sheet_name="AR_Aging", index=False)
    parameters.to_excel(writer, sheet_name="Parameters", index=False)

print(f"已產生：{output_path}")
print("工作表：Orders / Budget / Customers / Products / AR_Aging / Parameters")
