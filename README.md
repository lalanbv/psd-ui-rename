# psd-ui-rename

整理遊戲 UI（使用者介面）的 PSD／PSB 圖層與群組名稱，保留 PSD2UIForSM 的控制項標籤。你可以只看改名前後的差異，也可以將結果寫入獨立副本，保留原稿。

例如，專案已確認「預報」分頁指的是天氣預報，可以將 `ForecastTab.bt` 改為 `WeatherForecastTab.bt`。你只需提供核心名稱 `WeatherForecastTab`，工具會保留按鈕標籤 `.bt`，並在報告中記錄改名依據。

[下載最新版安裝包（macOS arm64）](https://github.com/lalanbv/psd-ui-rename/releases/latest/download/psd-ui-rename-macos-arm64.zip) · [技能說明](SKILL.md) · [UI 通用命名規範](references/ui-naming-standard.md) · [PSD 改名規範](references/psd-rename-standard.md)

## 安裝

每次推送到 `main` 時，GitHub Actions（自動化工作流程）會建立一個新版本。請從 [Releases（版本發佈頁）](https://github.com/lalanbv/psd-ui-rename/releases) 下載所需版本的 `psd-ui-rename-macos-arm64.zip`。倉庫內不存放壓縮包。

需要 Python 3.9 以上版本。隨附的執行檔適用於搭載 Apple Silicon（蘋果晶片）的 Mac。其他平台需自行準備同版本的原生執行檔，並在每一步用 `--binary` 指定路徑。

下載並解壓縮後，保留整個 `psd-ui-rename` 目錄。若使用支援 `SKILL.md` 的助手，將該目錄放入助手的技能目錄。若要直接使用命令列，也可以執行以下指令取得倉庫並查看參數。

```sh
git clone https://github.com/lalanbv/psd-ui-rename.git
cd psd-ui-rename
python3 scripts/rename.py --help
```

## 交給助手處理

啟用技能後，將下列範例中的路徑換成你的原稿。若有畫面預覽、企劃說明或需要保留的節點路徑，請一起提供。

**只看差異**

> 使用 $psd-ui-rename 審查「/設計稿/Shop.psd」。列出原名、建議名稱、判斷依據和待確認項目。產生預檢報告後停止，不輸出 PSD 副本。

**產生改名副本**

> 使用 $psd-ui-rename 整理「/設計稿/Shop.psd」。只改用途已確認的節點，保留圖片名稱和用途不明的按鈕。將副本及報告放在新的工作目錄，驗證後告訴我哪些路徑可能影響 Unity 引用。

## 手動操作

腳本負責讀取圖層、檢查決策和寫入副本。圖層的實際用途由你或助手根據文字、畫面與專案資料判斷。**掃描產生的決策清單預設為空**，直接執行預檢不會自動採用命名提示。

### 1. 掃描原稿

在技能根目錄開啟終端機，修改 `SOURCE` 後依序執行。後續步驟請沿用同一個終端機視窗。每份原稿使用獨立工作目錄。

```sh
SOURCE="$HOME/Downloads/Shop.psd"
JOB="$(mktemp -d "$HOME/psd-rename.XXXXXX")"
echo "$JOB"
python3 scripts/rename.py scan "$SOURCE" \
  --ticket "$JOB/decisions.json" > "$JOB/tree.json"
```

開啟 `tree.json`，對照圖層名稱、父層、原生文字與畫面。已有鎖定原因的節點請保留原名。

### 2. 填寫改名決策

只編輯 `decisions.json` 的 `choices` 陣列，保留原有檔名與三個摘要。下例是陣列中的一筆資料。請從自己的掃描結果複製 `id`、`parentId`，並把 `name` 原樣填入 `oldName`。

```json
{
  "id": 1231450235,
  "parentId": null,
  "oldName": "ForecastTab.bt",
  "baseName": "WeatherForecastTab",
  "status": "confirmed",
  "evidence": "子層文字為「預報」，企劃已確認此分頁顯示天氣預報"
}
```

`baseName` 使用英文大駝峰命名，以大寫字母開頭，限英文字母和數字，最多 64 個字元。不要加上控制項前綴或標籤。每筆決策都要填寫 `evidence`（判斷依據）。

| 狀態 | 何時使用 | 預檢行為 |
| --- | --- | --- |
| `confirmed` | 已確認用途 | 預設採用 |
| `neutral` | 只確定元件角色 | 填寫 `unknown`，在預檢時加上 `--neutral` 才採用 |
| `review` | 證據衝突或不足 | 在 `unknown` 寫下疑問，保留原名 |
| `keep` | 已決定保留 | 保留原名 |

未列出的節點會保留原名。若要暫時排除某筆提案，可加入 `"approved": false`。

### 3. 預檢並閱讀差異

```sh
python3 scripts/rename.py plan "$SOURCE" \
  --decisions "$JOB/decisions.json" --work "$JOB/audit"
cat "$JOB/audit/report.md"
```

**只做審查可以停在這裡。** 此時尚未輸出 PSD／PSB 副本。請核對報告中的原名、完整新名、鎖定原因和待確認項目。`audit/report.json` 另含結構化資料與預估路徑。若需調整，請修正決策並以新的工作目錄重新預檢，避免直接修改 `plan.json`。

### 4. 寫入副本並驗證

```sh
python3 scripts/rename.py apply "$SOURCE" \
  --work "$JOB/audit" --dest "$JOB/Reviewed"
python3 scripts/rename.py verify "$SOURCE" \
  --work "$JOB/audit" --dest "$JOB/Reviewed"
```

成品位於 `$JOB/Reviewed/`，檔名與原稿相同。`apply` 寫入後會立即驗證，日後也可單獨執行 `verify`，從原稿與計畫重建預期結果，逐位元組比對副本。成功時會列出成品路徑、變更數量與 SHA-256（檔案摘要）。

## 專案設定與交付

- **自訂規則**　用 `--config` 指定[標籤配置](references/PSD2UIForSMConfig.json)，用 `--vocab` 指定[專案詞典](references/vocabulary.json)。四個步驟請沿用相同設定。圖片名稱預設受保護。
- **延續上次決策**　在 `scan` 和 `plan` 都加上 `--previous 上次的report.json`。如果原稿版本已變，請重新掃描並核對圖層身分，避免誤用其他版本的編號。
- **避免覆寫**　輸出目錄必須位於 Unity 的 `Assets` 之外。若同名成品已存在，請改用新的輸出目錄。
- **匯入前驗收**　檔案比對通過後，仍需用 Photoshop 重開副本，並在 Unity 測試專案核對生成路徑、腳本引用、動畫綁定與按鈕事件。工具不會自動遷移這些依賴。

## 授權

本專案採用 [MIT 授權條款](LICENSE)。
