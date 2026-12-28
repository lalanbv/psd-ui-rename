# UI 通用命名規範

作業版 v1.0 · 適用於美術、策劃、程式及 AI（人工智慧）工具

本文件定義跨專案共用的命名原則與一組建議預設值。第 36 版現有功能見專案 docs/node-naming.md。如何修復舊稿見 [PSD 節點改名作業規範](psd-rename-standard.md)。技能以詞典提出候選，由 AI 核對上下文。腳本命名與既有綁定遷移屬於團隊約定，技能不改寫程式碼。

## 1. 同一個用途，分別生成各層名稱

先確定一個穩定、可解釋的核心詞，例如 `Purchase`（購買）。PSD 的標籤描述解析方式，Unity 的前綴描述元件類型，C# 的欄位與方法遵守程式碼約定。皆由同一核心詞推導，避免把一個階段的成品名稱再次加上另一套前後綴。

以下以商店頁為例。採用第 36 版內建控件前綴，另開根節點 `UI` 前綴。現有專案可依自己的設定替換前後綴和欄位風格。

| 責任 | PSD 檔案或圖層 | Unity 預製體或節點 | C# 類別或私有欄位 |
|---|---|---|---|
| 商店畫面 | `Shop.psd` | `UIShop.prefab`，根為 `UIShop` | `UIShopView.cs` 內的 `UIShopView` |
| 玩家資訊區 | `PlayerInfo.panel` | `PanelPlayerInfo` | `_playerInfoPanel` |
| 玩家頭像 | `PlayerAvatar.img` | `ImgPlayerAvatar` | `_playerAvatarImage` |
| 金幣圖示 | `GoldIcon.img` | `ImgGoldIcon` | `_goldIconImage` |
| 金幣數量 | `GoldAmount.txt` | `TxtGoldAmount` | `_goldAmountText` |
| 購買按鈕 | `Purchase.btn` | `BtnPurchase` | `_purchaseButton` |
| 購買按鈕下的獨立標題 | `Label.txt` | `BtnPurchase/TxtLabel` | 在頁面內用 `_purchaseLabelText` |
| 音量滑桿 | `Volume.sld` | `SliderVolume` | `_volumeSlider` |
| 已知為按鈕，僅看得見加號 | `HeaderPlus.btn` | `BtnHeaderPlus` | `_headerPlusButton`，待確認動作 |

表中標籤用於新製作的 PSD。既有稿件只改基名，保留原有標籤及無標籤狀態。檔案名與根節點的規則只作用一次。第 36 版根節點改名預設關閉，`Shop.psd` 預設仍生成 `Shop.prefab`。

## 2. 核心詞怎麼取

1. **命名可長期成立的用途。** 文字節點用所表示的資訊，例如 `PlayerLevel`、`Price`、`ProgressPercent`。顯示的 `Lv.35`、`¥68`、`100%` 留在文字內容中。
2. **先分清對象、操作及狀態。** 對象用名詞，明確操作用動詞或動詞加受詞，狀態用限定詞。例如 `Equipment`（裝備物件）、`EquipItem`（穿戴物品）、`EquippedMark`（已穿戴標記）。同一圖像可在不同業務中使用。
3. **名稱只寫到足以區分為止。** 商店頁同時顯示金幣與鑽石時用 `GoldAmount`、`DiamondAmount`。各列都由同一個物品視圖負責時，各列內可以共用 `Icon`、`Title`、`Amount`。只有共用一個腳本作用域的同名欄位才補父層限定詞。
4. **按證據決定精度。** 僅知道是圖示就保留 `Icon`，能辨認為禮盒才用 `GiftIcon`。要命名成 `ClaimReward`，還需確認該物件是互動入口，且操作確實是領取。無法確認時按第 5 節處理。
5. **詞典處理已知同義詞。** AI 可提出候選，獲確認的專案詞彙才可批量套用。保留有意義的舊名與人工鎖定名。

### 建議字形與唯一性

- 核心詞採英文大駝峰，建議符合 `^[A-Z][A-Za-z0-9]*$`。專案可另定多語言規則。保留已定義的縮寫，例如 `UI`、`HP`。不要按固定長度截斷單字。
- 業務名本身不含 `.btn`、`Btn`、`m_`、`(Clone)`、`副本` 等格式資訊。剝離舊前綴前須確認詞界與元件類型。例如 `InputMethod` 可能表示輸入法，不宜機械刪除 `Input`。
- PSD 同一父層內的可改基名盡量可區分。Unity 以實際生成父層檢查重名，包含模板保留名稱。C# 欄位在所屬類別內檢查，檔案在所屬目錄內檢查。重用素材和模板槽位有各自的約束。
- 已知不同用途時先區分用途，例如 `PurchaseSingle` 和 `PurchaseBundle`。只在角色相同且沒有可用差異時編號。穩定編號一經分配不得因排序改變而重排。第 36 版的自動重名尾碼跟隨生成順序，適合處理碰撞，不宜作永久身份。

## 3. 各類產物的邊界

| 產物 | 推薦約定 | 例子與限制 |
|---|---|---|
| PSD 原稿 | 頁面或組件的核心詞 | `Shop.psd`、`RewardDialog.psd`。版本記入版本控制，避免 `final2` 進入根名 |
| PSD 圖層及群組 | 基名接專案有效標籤 | `Purchase.btn`、`ProgressFill.filled.bg`。既有標籤的拼法、順序和角色皆保留 |
| 圖片、精靈與共用資源 | 表達素材內容或穩定資源鍵 | `GoldIcon.png`、`Common/PanelFrame.png`。同一張圖可供多個用途使用，不因某個節點改名而連帶搬移 |
| Unity 界面預製體 | 根名與檔名一致 | `UIShop.prefab`。獨立重用的組件可使用 `ShopItem.prefab` |
| Unity 主節點 | 最終控件類型的專案前綴加核心詞 | `BtnPurchase`、`TxtPrice`。普通文字與 TMP（TextMeshPro 文字元件）可共用前綴 |
| 模板部件 | 保留已有實作約定 | `Label`、`Arrow`、`Background` 或綁定槽位。不為已合併部件虛構獨立節點 |
| 腳本及類別 | 同名檔案與主要類別，職責後綴按專案框架 | `UIShopView.cs`、`ShopItemView.cs`。既有框架優先，避免強制新增架構層 |
| C# 成員 | 私有欄位用底線加小駝峰，公開屬性與方法用大駝峰 | `_purchaseButton`、`Price`、`RefreshPrice`。方法描述行為，布林值用 `Is`、`Has`、`Can` |
| 事件與操作 | 區分點擊、請求和已完成的事實 | `OnPurchaseClicked`、`RequestPurchase`、`PurchaseCompleted`。點擊不能證明交易成功 |
| 動畫及字串資源 | 使用獨立穩定的資源鍵 | `ShopOpen`、`ShopClose`、`shop.purchase.label`。改節點名稱時列出依賴，不自動改翻譯鍵或既有外部協議 |

新增 C# 綁定優先使用序列化元件引用或專案既有綁定產物。名稱易讀有利於維護，節點身份另以文件與圖層鍵記錄。欄位改名須另做序列化與程式引用遷移，原有腳本不隨 PSD 改名自動改寫。

## 4. 如何使用專案詞典

詞典的每條規則記錄概念、適用模組、適用角色、首選詞、可替換的舊詞、反例及確認狀態。作用範圍越具體的已確認規則優先。相同範圍內有衝突時保留現值並列入複核。

| 來源詞 | 可統一的條件 | 應保留差異的例子 |
|---|---|---|
| `Buy` → `Purchase` | 商店確實表示同一購買操作 | `BuyHistory` 是記錄查詢，`Pay` 可能是付款步驟 |
| `UserIcon` → `PlayerAvatar` | 此處展示當前玩家頭像 | 帳號管理的使用者圖示、預設人像佔位符 |
| `GoldCoin` → `Gold` | 經濟系統已確認為同種貨幣 | 僅畫了一枚金色代幣，可能是活動積分 |
| `Gem` → `Diamond` | 專案明確對應同一資源 | 寶石道具與鑽石貨幣並存 |
| `Role` → `Player` | 該舊模組以兩者指同一對象 | 帳號、玩家、可選角色及權限角色各自獨立 |
| `OK` → `Confirm` | 對話框中的確認操作 | 僅關閉提示、領獎或提交訂單的按鈕 |

## 5. 功能未知時的命名順序

由上往下，選第一個能被證據支持的名稱。如果舊名合理且未與證據衝突，先保留舊名。

| 已知程度 | 可以使用的核心詞 | 完成條件 |
|---|---|---|
| 用途已確認 | `ClaimReward`、`GoldAmount` | 由已確認的需求、綁定或可靠的畫面文字和結構支持 |
| 資訊角色已知 | `ProgressPercent`、`ItemLabel`、`Amount` | 不必知道進度屬於經驗值還是下載 |
| 只知道圖形或結構 | `HeaderPlus`、`GiftIcon`、`TrailingArrow` | 只描述可觀察且相對穩定的特徵，避免猜測點擊結果 |
| 僅知道類型 | `Action01`、`Value01`、`Graphic01`、`Section01` | 保留原類型，按父層與角色分配固定編號，記錄待確認 |
| 類型、引用或身份也不確定 | 保留原名 | 只列出需補的證據。不可透過新增標籤猜測類型 |

中性名稱允許正常匯入與預覽。用途不明的按鈕可以有元件引用，不能由名稱推導或自動掛接購買、刪除、支付等業務操作。狀態、置信依據和來源放在改名記錄內，名稱中不加入 `Unknown`、`TODO`、模型分數或原始圖層 ID。

## 6. 跨專案落地

每個專案僅需提供自己的解析配置、已有程式碼命名約定、受保護項目與經確認的術語差異。通用規範可共用。一般匯入、AI 初次命名及舊稿修復都使用相同核心詞。已部署的界面以相容性為先，當改名會影響路徑或綁定時依[改名作業規範](psd-rename-standard.md)另列遷移項目。
