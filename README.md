# Su(mob) Prediction Model — Random Forest

**A pre-trained Random Forest model for predicting undrained shear strength `su(mob) (kPa)` from CPT and geotechnical index data.**

---

## English

### What You Need

| Software | Version | How to Install |
|----------|---------|----------------|
| Python | ≥ 3.8 | https://www.python.org/downloads/ |
| numpy | ≥ 1.20 | `pip install numpy` |
| pandas | ≥ 1.3 | `pip install pandas` |
| scikit-learn | ≥ 1.0 | `pip install scikit-learn` |
| joblib | ≥ 1.1 | `pip install joblib` |
| openpyxl | ≥ 3.0 | `pip install openpyxl` |

One-command install:

```bash
pip install numpy pandas scikit-learn joblib openpyxl
```

### Files You Should Have

```
your_folder/
├── rf_model.pkl           # Trained Random Forest model
├── rf_model_meta.pkl      # Metadata (feature names, preprocessing info)
└── predict_new_data.py    # Prediction script
```

### How to Prepare Your Input Data

Create an Excel file (`.xlsx`) with the following **15 required columns**.
Column names must match **exactly** — including spaces, parentheses, and letter case.

| Column Name | Description | Unit |
|-------------|-------------|------|
| `LL (%)` | Liquid limit | % |
| `PI (%)` | Plasticity index | % |
| `LI` | Liquidity index | — |
| `sv' (kPa)` | Vertical effective stress | kPa |
| `sp' (kPa)` | Preconsolidation stress | kPa |
| `St` | Sensitivity | — |
| `Bq` | Pore pressure ratio | — |
| `(qt-sv)/sv'` | Normalized net cone resistance | — |
| `(qt-u2)/sv'` | Normalized effective cone resistance | — |
| `OCR` | Overconsolidation ratio | — |
| `w (%)` | Water content | % |
| `qt (kPa)` | Corrected cone resistance | kPa |
| `sv (kPa)` | Total vertical stress | kPa |
| `u2 (kPa)` | Pore pressure (shoulder) | kPa |
| `su test type` | Test type: `VST`, `DSS`, `CAUC`, or `UC` (case-insensitive) | — |

> ⚠️ **Important notes:**
> - The four columns `qt (kPa)`, `sv' (kPa)`, `sp' (kPa)`, `sv (kPa)` **must be > 0**.
>   Rows with values ≤ 0 will be automatically marked as "Data missing".
> - Enter the test type as **text** in the `su test type` column (e.g. `VST`, `dss`, `Cauc`).
>   The script will auto-convert it. Test types other than the four above will be
>   marked as "Unknown test type" and will **not** receive a prediction.
> - Alternatively, you may still use the four binary columns (`su_test_CAUC`,
>   `su_test_DSS`, `su_test_UC`, `su_test_VST`) instead of the text column.
> - You may include extra columns (e.g. Country, City, Site ID) — they will be
>   preserved in the output and will **not** interfere with prediction.
> - You may optionally include `su(mob)/sv'` and `su(mob)/sp'` — they will be dropped.
> - Do **NOT** include `su(mob) (kPa)` or `log10_su(mob) (kPa)` in your file.

### How to Predict

1. Place your Excel file (e.g., `sample_input.xlsx`) in the same folder as the three files above.

2. Open a terminal in that folder and run:

   ```bash
   python predict_new_data.py sample_input.xlsx
   ```

3. A new file `sample_input_predicted.xlsx` will be created. It contains all your original columns plus a new column:

   ```
   su(mob)_predicted (kPa)
   ```

   This is the predicted undrained shear strength in kPa.

### Model Info

| Item | Detail |
|------|--------|
| Algorithm | Random Forest Regressor |
| Training samples | 470 |
| Features | 22 (18 raw + 4 log10-transformed) |
| Target | log10(su(mob)) |
| 5-fold CV R² (log10) | 0.8547 |
| 5-fold CV RMSE | 13.27 kPa |
| 5-fold CV MAE | 6.38 kPa |
| Best hyperparams | n_estimators=200, max_depth=15, min_samples_leaf=3, min_samples_split=2, max_features=0.5 |

---

## 繁體中文

### 所需環境

| 軟體 | 版本 | 安裝方式 |
|------|------|----------|
| Python | ≥ 3.8 | https://www.python.org/downloads/ |
| numpy | ≥ 1.20 | `pip install numpy` |
| pandas | ≥ 1.3 | `pip install pandas` |
| scikit-learn | ≥ 1.0 | `pip install scikit-learn` |
| joblib | ≥ 1.1 | `pip install joblib` |
| openpyxl | ≥ 3.0 | `pip install openpyxl` |

一鍵安裝：

```bash
pip install numpy pandas scikit-learn joblib openpyxl
```

### 你應具備的檔案

```
你的資料夾/
├── rf_model.pkl           # 已訓練的隨機森林模型
├── rf_model_meta.pkl      # 元數據（特徵名稱、預處理資訊）
└── predict_new_data.py    # 預測腳本
```

### 如何準備輸入數據

建立一個 Excel 檔案（`.xlsx`），需包含以下 **15 個必要欄位**。
欄位名稱必須**完全一致**——包括空格、括號與大小寫。

| 欄位名稱 | 說明 | 單位 |
|----------|------|------|
| `LL (%)` | 液限 | % |
| `PI (%)` | 塑性指數 | % |
| `LI` | 液性指數 | — |
| `sv' (kPa)` | 垂直有效應力 | kPa |
| `sp' (kPa)` | 預壓密應力 | kPa |
| `St` | 靈敏度 | — |
| `Bq` | 孔隙壓力比 | — |
| `(qt-sv)/sv'` | 正規化淨錐尖阻力 | — |
| `(qt-u2)/sv'` | 正規化有效錐尖阻力 | — |
| `OCR` | 過壓密比 | — |
| `w (%)` | 含水量 | % |
| `qt (kPa)` | 修正錐尖阻力 | kPa |
| `sv (kPa)` | 總垂直應力 | kPa |
| `u2 (kPa)` | 孔隙水壓（錐肩） | kPa |
| `su test type` | 試驗類型：`VST`、`DSS`、`CAUC` 或 `UC`（不區分大小寫） | — |

> ⚠️ **注意事項：**
> - `qt (kPa)`、`sv' (kPa)`、`sp' (kPa)`、`sv (kPa)` 四個欄位的值**必須大於 0**。
>   若出現 ≤ 0 的值，該列數據將被自動標記為「Data missing」。
> - 請以**文字**形式在 `su test type` 欄中輸入試驗類型（例如 `VST`、`dss`、`Cauc`），
>   腳本會自動轉換。四種以外的測試類型將被標記為「Unknown test type」且**不會**進行預測。
> - 您亦可繼續使用四個二進位欄位（`su_test_CAUC`、`su_test_DSS`、
>   `su_test_UC`、`su_test_VST`）來取代文字欄位。
> - 可放心加入無關欄位（如國家、城市、站點編號）——它們會保留在輸出檔案中，
>   **不會**干擾預測。
> - 可選擇性地包含 `su(mob)/sv'` 和 `su(mob)/sp'`——它們會被自動移除。
> - **請勿**在檔案中包含 `su(mob) (kPa)` 或 `log10_su(mob) (kPa)` 欄位。

### 如何進行預測

1. 將你的 Excel 檔案（例如 `sample_input.xlsx`）放在與上述三個檔案相同的資料夾中。

2. 在該資料夾中開啟終端機，執行：

   ```bash
   python predict_new_data.py sample_input.xlsx
   ```

3. 將產生新檔案 `sample_input_predicted.xlsx`，包含你原有的所有欄位，外加一個新欄位：

   ```
   su(mob)_predicted (kPa)
   ```

   此即預測的不排水抗剪強度，單位 kPa。

### 模型資訊

| 項目 | 內容 |
|------|------|
| 演算法 | 隨機森林迴歸 |
| 訓練樣本數 | 470 |
| 特徵數 | 22（18 個原始 + 4 個 log10 轉換） |
| 目標變量 | log10(su(mob)) |
| 5-fold CV R²（log10 尺度） | 0.8547 |
| 5-fold CV RMSE | 13.27 kPa |
| 5-fold CV MAE | 6.38 kPa |
| 最佳超參數 | n_estimators=200, max_depth=15, min_samples_leaf=3, min_samples_split=2, max_features=0.5 |

---

## 简体中文

### 所需环境

| 软件 | 版本 | 安装方式 |
|------|------|----------|
| Python | ≥ 3.8 | https://www.python.org/downloads/ |
| numpy | ≥ 1.20 | `pip install numpy` |
| pandas | ≥ 1.3 | `pip install pandas` |
| scikit-learn | ≥ 1.0 | `pip install scikit-learn` |
| joblib | ≥ 1.1 | `pip install joblib` |
| openpyxl | ≥ 3.0 | `pip install openpyxl` |

一键安装：

```bash
pip install numpy pandas scikit-learn joblib openpyxl
```

### 你应具备的文件

```
你的文件夹/
├── rf_model.pkl           # 已训练的随机森林模型
├── rf_model_meta.pkl      # 元数据（特征名称、预处理信息）
└── predict_new_data.py    # 预测脚本
```

### 如何准备输入数据

创建一个 Excel 文件（`.xlsx`），需包含以下 **15 个必要列**。
列名必须**完全一致**——包括空格、括号与大小写。

| 列名 | 说明 | 单位 |
|------|------|------|
| `LL (%)` | 液限 | % |
| `PI (%)` | 塑性指数 | % |
| `LI` | 液性指数 | — |
| `sv' (kPa)` | 垂直有效应力 | kPa |
| `sp' (kPa)` | 预固结应力 | kPa |
| `St` | 灵敏度 | — |
| `Bq` | 孔隙压力比 | — |
| `(qt-sv)/sv'` | 归一化净锥尖阻力 | — |
| `(qt-u2)/sv'` | 归一化有效锥尖阻力 | — |
| `OCR` | 超固结比 | — |
| `w (%)` | 含水量 | % |
| `qt (kPa)` | 修正锥尖阻力 | kPa |
| `sv (kPa)` | 总垂直应力 | kPa |
| `u2 (kPa)` | 孔隙水压（锥肩） | kPa |
| `su test type` | 试验类型：`VST`、`DSS`、`CAUC` 或 `UC`（不区分大小写） | — |

> ⚠️ **注意事项：**
> - `qt (kPa)`、`sv' (kPa)`、`sp' (kPa)`、`sv (kPa)` 四列的值**必须大于 0**。
>   若出现 ≤ 0 的值，该行数据将被自动标记为「Data missing」。
> - 请以**文字**形式在 `su test type` 列中输入试验类型（例如 `VST`、`dss`、`Cauc`），
>   脚本会自动转换。四种以外的测试类型将被标记为「Unknown test type」且**不会**进行预测。
> - 您也可继续使用四个二进制列（`su_test_CAUC`、`su_test_DSS`、
>   `su_test_UC`、`su_test_VST`）来替代文字列。
> - 可放心加入无关列（如国家、城市、站点编号）——它们会保留在输出文件中，
>   **不会**干扰预测。
> - 可选择性地包含 `su(mob)/sv'` 和 `su(mob)/sp'`——它们会被自动移除。
> - **请勿**在文件中包含 `su(mob) (kPa)` 或 `log10_su(mob) (kPa)` 列。

### 如何进行预测

1. 将你的 Excel 文件（例如 `sample_input.xlsx`）放在与上述三个文件相同的文件夹中。

2. 在该文件夹中打开终端，运行：

   ```bash
   python predict_new_data.py sample_input.xlsx
   ```

3. 将生成新文件 `sample_input_predicted.xlsx`，包含你原有的所有列，外加一个新列：

   ```
   su(mob)_predicted (kPa)
   ```

   此即预测的不排水抗剪强度，单位 kPa。

### 模型信息

| 项目 | 内容 |
|------|------|
| 算法 | 随机森林回归 |
| 训练样本数 | 470 |
| 特征数 | 22（18 个原始 + 4 个 log10 变换） |
| 目标变量 | log10(su(mob)) |
| 5-fold CV R²（log10 尺度） | 0.8547 |
| 5-fold CV RMSE | 13.27 kPa |
| 5-fold CV MAE | 6.38 kPa |
| 最佳超参数 | n_estimators=200, max_depth=15, min_samples_leaf=3, min_samples_split=2, max_features=0.5 |
