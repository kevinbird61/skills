---
name: handbook-html-report
description: "Use when 要產生單檔 HTML 手冊、操作指南或指令字典。支援深淺色、簡報模式與搜尋，並可拆解既有頁面。"
---

# 手冊式 HTML 產生器

只需 Python 3 標準函式庫，輸出是可離線開啟的單一 HTML。

## 建立新報告

複製 `examples/` 內的一種版型，修改 `report.json` 後執行：

```bash
python3 scripts/handbook_report.py build <project> <out.html>
```

| layout | 用途 | 專用區塊 |
|---|---|---|
| `handbook` | 架構手冊；`F` 簡報、`T` 深淺色、數字鍵切換分層圖 | `cards`、`stages`、`layers` |
| `guide` | 操作步驟；可複製程式碼 | `tabs`、`checklist` |
| `reference` | 可搜尋、篩選的指令字典 | 使用 `categories`、`groups`、`entries` |

`handbook` 和 `guide` 共用 `text`、`heading`、`list`、`table`、`callout`、`code`、`raw`。文字可用反引號標示程式碼，用 `**` 標示粗體。

## 修改既有頁面

```bash
python3 scripts/handbook_report.py verify  <page.html>
python3 scripts/handbook_report.py extract <page.html> <project>
python3 scripts/handbook_report.py build   <project> <new.html>
```

`extract` 拆出 CSS、JS 和 section，其餘留在 `skeleton.html`；它不會把內容轉成 `report.json`。

## 規則

- 沒有證據的值填 `null`，會顯示「未驗證」。
- `raw` 不跳脫 HTML，只放可信內容。
- 報告內容、位址、帳號和內部路徑不要放進本 skill。

## 驗證

```bash
python3 -m unittest discover -s tests
```

再用瀏覽器檢查導覽、深淺色、簡報、分頁和搜尋。
