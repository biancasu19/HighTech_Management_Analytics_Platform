# HighTech Management Analytics Platform

高科技設備製造業經營績效分析平台  
Management Analytics Dashboard for High-Tech Equipment Manufacturing

## 1. 專案目的

本專案模擬高科技設備製造業的 ERP / Excel 經營資料，將訂單、預算、產品、客戶與應收帳款資料轉換為主管可用的經營 Dashboard、Word 版經營分析報告與經營月會簡報。

適用展示情境：

- 財務績效與預算達成分析
- 產品別營收、毛利與差異分析
- 客戶營收貢獻分析
- 接單、出貨、未出貨追蹤
- 應收帳款與逾期風險提醒
- 經營月報與簡報自動化

## 2. 系統流程

```text
ERP / Excel 資料
↓
Python 讀取與清理
↓
Pandas KPI 計算
↓
Plotly 圖表視覺化
↓
Streamlit Dashboard
↓
經營分析報告
↓
經營月會簡報
```

## 3. 資料來源

預設資料檔：
```text
data/高科技設備製造業_ERP模擬資料.xlsx
```
![FAQ Input](screenshots/ERP模擬資料.png)

來源樣本：
```text
data/orders_sample.csv
data/budget_sample.csv
data/ar_aging_sample.csv
```
![FAQ Input](screenshots/data_sample.png)

Excel 工作表：
- Orders：訂單、接單、出貨、營收認列與成本毛利資料
![FAQ Input](screenshots/orders_1.png)
![FAQ Input](screenshots/orders_2.png)
![FAQ Input](screenshots/orders_3.png)

- Budget：月份、產品別預算與預算毛利
![FAQ Input](screenshots/Budget.png)

- Customers：客戶主檔
![FAQ Input](screenshots/Customers.png)

- Products：產品主檔
![FAQ Input](screenshots/Products.png)

- AR_Aging：應收帳款與逾期天數
![FAQ Input](screenshots/AR_Aging.png)

- Parameters：資料邏輯與 KPI 說明
![FAQ Input](screenshots/Parameters.png)

## 4. 重要資料邏輯

### 月份格式

原始資料可能使用 `26-Jun`，程式內部會標準化為 `2026-06`。Dashboard、報告與簡報都以標準化後的月份運算，避免資料格式不同造成數字失真。

### 接單與營收認列

- `OrderMonth`：接單月份
- `RecognitionMonth`：營收認列月份
- `RecognitionMonth` 空白：代表尚未符合本月營收認列條件

例如 2026-06 的 `維護保養服務` 有接單，但尚無已認列營收。報告會自動補充原因，例如已出貨但尚未達到認列條件、待驗收、或生產中。

### 產品別預算

產品分析會同時保留：

- 有預算且有營收的產品
- 有預算但尚無認列營收的產品
- 有營收但預算表未列出的產品

這樣可以避免產品別分析與總體 KPI 對不起來。

### AR 風險分級

未收應收帳款會用當月認列營收換算約當月數：

- `<= 2 個月`：正常
- `2 - 3 個月`：需追蹤
- `> 3 個月`：高風險
- `> 4 個月`：重大現金流風險

目前 2026-06 的未收應收帳款已調整為約 2 個月營收以內，符合合理上限。

## 5. 程式執行 SOP

以下指令建議在 PowerShell 執行。

### Step 1. 進入專案資料夾

```powershell
cd D:\Docker\HighTech_Management_Analytics_Platform
```

### Step 2. 建立 Python 3.12 虛擬環境

若 `.venv` 已存在且可正常使用，可略過重建。

```powershell
python --version
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

建議使用 Python 3.12.x。

### Step 3. 安裝套件

```powershell
pip install -r requirements.txt
```

### Step 4. 若 CSV 有更新，先重建 Excel 主檔

```powershell
python scripts/create_demo_excel.py
```

輸出：

```text
data/高科技設備製造業_ERP模擬資料.xlsx
```

### Step 5. 啟動 Dashboard

```powershell
streamlit run app.py
```

Dashboard 可使用預設 Excel，也可從側邊欄上傳新的 ERP / Excel 檔案。

### Step 6. 產生經營分析報告

```powershell
python scripts/export_management_report.py
```

輸出：
```text
outputs/經營分析報告_2026-06.docx
```
![FAQ Input](screenshots/經營分析報告.png)

### Step 7. 產生經營月會簡報

```powershell
python scripts/export_monthly_pptx.py
```

輸出：
```text
outputs/經營月會簡報_2026-06.pptx
```
![FAQ Input](screenshots/經營月會簡報.png)
![FAQ Input](screenshots/經營績效總覽.png)
![FAQ Input](screenshots/產品別營收與毛利.png)
![FAQ Input](screenshots/客戶貢獻分析.png)
![FAQ Input](screenshots/經營分析與管理建議.png)


## 6. 主要檔案功能

- `app.py`：Streamlit Dashboard 主程式
- `src/data_loader.py`：讀取 Excel，轉換日期與數值欄位
- `src/analytics.py`：月份標準化、KPI、趨勢、產品、客戶、接單與出貨分析
- `src/report_generator.py`：產生經營分析報告與差異原因說明
- `scripts/create_demo_excel.py`：由 CSV 樣本重建 Excel 主檔
- `scripts/export_management_report.py`：匯出Word 版經營分析報告
- `scripts/export_monthly_pptx.py`：匯出 PowerPoint 經營月會簡報
- `requirements.txt`：Python 套件需求

## 7. Dashboard 功能

- 經營管理總覽：營收、預算達成率、毛利率、接單、未出貨、應收帳款
![FAQ Input](screenshots/Dashboard_經營管理總覽.png)

- 產品別分析：產品營收、預算、毛利率、達成率、差異金額
![FAQ Input](screenshots/Dashboard_產品別分析.png)

- 客戶別分析：客戶營收排名、毛利率、訂單數、客戶分級
![FAQ Input](screenshots/Dashboard_客戶別分析.png)

- 接單與出貨分析：接單與出貨趨勢、未出貨訂單追蹤
![FAQ Input](screenshots/Dashboard_接單與出貨.png)

- 經營分析報告：自動產生主管月會可用的分析文字
![FAQ Input](screenshots/Dashboard_經營分析報告.png)

## 8. 目前 2026-06 範例結果

- 本月認列營收：NT$ 52,196,000
- 本月預算：NT$ 54,943,158
- 預算達成率：95.0%
- 未收應收帳款：NT$ 104,120,000，約當 2.0 個月營收，AR風險分級為正常
- 維護保養服務：6 月有接單，但本月尚無已認列營收；報告會列出已出貨、待驗收、生產中等原因

## 9. 展示重點

此作品可用來說明如何用 Python 將 ERP / Excel 經營資料轉成可決策的管理資訊，並將原本需要人工整理的月報、圖表、分析文字與簡報流程自動化。
