# psd-ui-rename

整理遊戲 PSD／PSB 的圖層與群組名稱，保留 PSD2UIForSM 的控制項標籤。你可以先看改名報告，確認後再輸出同檔名副本。**原稿不會被覆寫。**

[下載最新版安裝包（macOS arm64）](https://github.com/lalanbv/psd-ui-rename/releases/latest/download/psd-ui-rename-macos-arm64.zip) · [所有版本](https://github.com/lalanbv/psd-ui-rename/releases) · [技能說明](SKILL.md)

例如，企劃已確認「預報」分頁顯示天氣預報。填寫核心名稱 `WeatherForecastTab` 後，工具會把 `ForecastTab.bt` 改為 `WeatherForecastTab.bt`，保留按鈕標籤 `.bt`。圖層的用途由你或 Codex 根據畫面、文字和專案資料判斷。

| 你想做什麼 | 從哪裡開始 |
| --- | --- |
| 請 Codex 檢查命名或交付改名副本 | [安裝到 Codex](#install) → [複製提示詞](#codex) |
| 自己挑選要改的圖層，不使用助手 | [命令列操作](#cli) |
| 更新、回退或解決安裝問題 | [更新與排錯](#help) |

## 使用前確認

- 安裝包適用於搭載 Apple Silicon（蘋果晶片）的 Mac。終端機執行 `uname -m` 應看到 `arm64`。倉庫未提供 Intel Mac、Windows 或 Linux 的原生執行檔。
- 執行 `python3 --version`，確認為 **Python 3.9 以上**。如尚未安裝，可使用 [Python 官方 macOS 安裝程式](https://www.python.org/downloads/macos/)。腳本只使用標準函式庫。
- 掃描、預檢、寫入與驗證可在本機完成，無需開啟 Photoshop 或 Unity。要確認實際匯入結果，仍需在目標專案測試。

<a id="install"></a>
## 安裝到 Codex

### 方式一　手動安裝

1. 從[版本發佈頁](https://github.com/lalanbv/psd-ui-rename/releases/latest)的 **Assets（附件）** 下載 `psd-ui-rename-macos-arm64.zip`。選擇這個檔名，避免誤用 GitHub 自動產生的原始碼封存檔。
2. 解壓縮一次。若瀏覽器已自動解壓，直接使用 `psd-ui-rename` 資料夾。保留裡面的 `SKILL.md`、`agents/`、`bin/`、`references/` 和 `scripts/`。
3. 在 Finder（檔案管理器）按 **⌘⇧G**，前往 `~/.agents/skills/`。若目錄不存在，先在終端機執行 `mkdir -p "$HOME/.agents/skills"`。把整個 `psd-ui-rename` 資料夾移入。

安裝完成後應能找到 `~/.agents/skills/psd-ui-rename/SKILL.md`。若只想在單一專案使用，改放在該專案根目錄的 `.agents/skills/psd-ui-rename/`，並從該專案開啟 Codex。兩種位置擇一即可。詳見 [Codex 技能載入規則](https://developers.openai.com/codex/skills/)。

### 方式二　用終端機全域安裝

以下指令適合首次安裝。它會下載到暫存目錄，確認封裝結構後才移入技能目錄。若已有同名安裝，會停止並保留舊版。

```sh
(
  set -eu
  ROOT="$HOME/.agents/skills"
  mkdir -p "$ROOT"
  if [ -e "$ROOT/psd-ui-rename" ] || [ -L "$ROOT/psd-ui-rename" ]; then
    echo "已安裝，請先按更新說明備份舊版。"
    exit 1
  fi
  TEMP_DIR="$(mktemp -d)"
  curl -fLsS --retry 3 -o "$TEMP_DIR/skill.zip" \
    https://github.com/lalanbv/psd-ui-rename/releases/latest/download/psd-ui-rename-macos-arm64.zip
  unzip -q "$TEMP_DIR/skill.zip" -d "$TEMP_DIR"
  test -f "$TEMP_DIR/psd-ui-rename/SKILL.md"
  test -x "$TEMP_DIR/psd-ui-rename"/bin/*
  mv "$TEMP_DIR/psd-ui-rename" "$ROOT/"
)
```

### 檢查安裝

下文使用全域安裝路徑。若採專案安裝或單獨解壓，請將 `K` 改為直接含有 `SKILL.md` 的資料夾絕對路徑。

```sh
K="$HOME/.agents/skills/psd-ui-rename"
python3 "$K/scripts/rename.py" --help
"$K"/bin/* rename --help
```

第一條說明應列出 `scan`、`plan`、`apply`、`verify`，第二條應列出 `--plan`、`--output`、`--verify`。這兩項分別檢查腳本和原生工具能否啟動。

<a id="codex"></a>
## 用 Codex 審查或改名

在 Codex 輸入 `$psd-ui-rename` 選取技能。若清單未更新，重新啟動 Codex。把下方路徑換成 Codex 可讀取的實際檔案，並提供畫面預覽、命名規範或必須保留的節點路徑。

**先看差異**

> 使用 $psd-ui-rename 審查「/設計稿/Shop.psd」。對照畫面和原生文字，列出原名、建議名稱、判斷依據、鎖定原因與待確認項目。產生預檢報告後停止，不輸出 PSD 副本。

**直接產生副本**

> 使用 $psd-ui-rename 整理「/設計稿/Shop.psd」。只改用途已確認的節點，保留圖片名稱與用途不明的按鈕。在 Unity 的 Assets 之外建立新工作目錄，產生副本並驗證。請提供副本與報告路徑、變更數量和可能受影響的引用。

<a id="cli"></a>
## 命令列操作

不使用 Codex 時，下載並解壓安裝包即可。先完成上方「檢查安裝」並保留 `K`。以下指令在同一個終端機視窗依序執行，任一步報錯先停止。

### 1. 掃描原稿

將 `SOURCE` 改成原稿的絕對路徑。每份原稿建立一個新目錄，記下印出的 `JOB` 路徑。

```sh
SOURCE="$HOME/Downloads/Shop.psd"
JOB="$(mktemp -d "$HOME/psd-rename.XXXXXX")"
echo "$JOB"
python3 "$K/scripts/rename.py" scan "$SOURCE" \
  --ticket "$JOB/decisions.json" > "$JOB/tree.json"
```

用文字編輯器開啟 `tree.json`。在 `layers` 中找出要改的節點，核對原生文字、父子關係及畫面。`lock` 有值表示受保護，圖片預設也受保護。`hint` 只是候選提示。

### 2. 填寫決策

開啟同一目錄的 `decisions.json`，保留檔名和三個摘要。**只把 `"choices": []` 裡的空陣列 `[]` 換成下列形式**。範例數字屬於示範稿，請換成自己檔案的資料。

```json
[
  {
    "id": 1231450235,
    "parentId": null,
    "oldName": "ForecastTab.bt",
    "baseName": "WeatherForecastTab",
    "status": "confirmed",
    "evidence": "子層文字為「預報」，企劃已確認此分頁顯示天氣預報"
  }
]
```

- 從同一節點複製 `id`、`parentId`，將 `name` 原樣填入 `oldName`，包含所有標籤。根節點的 `parentId` 為 `null` 時保留原值。
- `baseName` 填入英文大駝峰核心名稱，以大寫字母開頭，最多 64 個英文字母或數字。不要附加 `Btn` 等元件前綴或 `.bt` 等標籤。
- 每筆都要提供 `evidence`（判斷依據）。多筆物件用逗號分隔，同一個 ID 只能出現一次。未列出的節點會保留原名。

| `status`（狀態） | 用途 | 預檢結果 |
| --- | --- | --- |
| `confirmed` | 已確認用途 | 預設採用 |
| `neutral` | 已知元件角色，用途未明 | 填寫 `unknown`，預檢時加 `--neutral` 才採用 |
| `review` | 證據衝突或不足 | 在 `unknown` 寫下疑問，保留原名 |
| `keep` | 明確要求保留 | 保留原名 |

### 3. 預檢差異

```sh
python3 "$K/scripts/rename.py" plan "$SOURCE" \
  --decisions "$JOB/decisions.json" --work "$JOB/audit"
cat "$JOB/audit/report.md"
```

**只要審查就停在這裡。** 此時還沒有輸出設計稿副本。請核對 `report.md` 的變更數量、原名、新名、後綴和證據。`report.json` 另含預估路徑及檔案摘要。

若要修正，先編輯 `$JOB/decisions.json`，再將預檢及後續指令的 `--work` 一併換成全新路徑，例如 `"$JOB/audit-2"`。不要直接修改 `plan.json`。

### 4. 輸出並驗證

```sh
python3 "$K/scripts/rename.py" apply "$SOURCE" \
  --work "$JOB/audit" --dest "$JOB/Reviewed"
python3 "$K/scripts/rename.py" verify "$SOURCE" \
  --work "$JOB/audit" --dest "$JOB/Reviewed"
```

若原稿為 `Shop.psd`，副本就在 `$JOB/Reviewed/Shop.psd`。`apply` 寫入後會立即驗證。`verify` 可在日後用原稿及原計畫重建預期結果，逐位元組比對副本。成功時兩次輸出的 `file`、`changed` 和 `sha256` 應一致。請保留原稿與整個工作目錄。

檔案驗證不涵蓋 Photoshop 重開或 Unity 匯入。替換專案資源前，請在測試專案核對實際生成路徑、腳本引用、動畫綁定與按鈕事件。工具不會自動遷移這些依賴。

<a id="help"></a>
## 更新與排錯

**更新或回退**　先把舊版整個資料夾移到技能目錄以外備份，再依安裝步驟放入新版。要回退可還原備份，或從[歷史版本](https://github.com/lalanbv/psd-ui-rename/releases)下載指定版本的附件。專案自訂詞典與配置請另存，避免更新時遺失。

| 遇到的狀況 | 處理方式 |
| --- | --- |
| Codex 找不到技能或顯示兩份 | 確認 `SKILL.md` 沒有多包一層資料夾，檢查全域和專案是否重複安裝，再重新啟動 Codex。 |
| 腳本可啟動，原生工具卻無法執行 | 確認使用 Apple Silicon Mac 和正式附件。若缺少執行權限，對照安裝包重新解壓。若 macOS 顯示安全提示，請先確認來源與系統政策。 |
| 預檢顯示 `changed: 0` | 空白 `choices` 不會套用任何提示。檢查新舊名稱是否相同、狀態是否採用，以及是否設了 `"approved": false`。 |
| 決策已過期、父層或原名不符 | 確認使用同一原稿、配置和詞典。原稿有變動時重新掃描，逐項核對後再填決策。 |
| 目錄或成品已存在 | 改用全新的工作或輸出路徑。輸出必須在 Unity 的 `Assets` 之外，且不得指向原稿。 |

## 專案規則與版本發佈

- 四個步驟可用 `--config` 指定[標籤配置](references/PSD2UIForSMConfig.json)，用 `--vocab` 指定[專案詞典](references/vocabulary.json)。全程沿用同一組設定。要保護既有引用，可先在詞典副本填入 `lockedIds` 或 `lockedNames` 再掃描。
- 重新處理同一份原稿或上次的副本時，可在 `scan` 和 `plan` 都加上 `--previous` 並指定上次的 `report.json`。同名但內容不同的新版稿件需重新核對身分。
- 每次推送到 `main` 都會觸發[發佈流程](.github/workflows/release.yml)。流程從最近成功公開的正式版遞增修訂號，例如 `v1.0.3` → `v1.0.4`。草稿、預覽版和失敗的執行不計入版號。安裝包只放在版本附件。

[UI 通用命名規範](references/ui-naming-standard.md) · [PSD 節點改名規範](references/psd-rename-standard.md) · [MIT 授權條款](LICENSE)
