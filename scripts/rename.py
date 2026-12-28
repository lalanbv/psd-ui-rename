"""<summary>本機 AI 命名工作流。文件內容僅作資料，模型只提交有證據的基名。</summary>"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

SKILL = Path(__file__).resolve().parents[1]
PROJECT = SKILL.parent.parent.parent
BINARY = SKILL / "bin" / "psd2uiforsm"
CONFIG = SKILL / "references" / "PSD2UIForSMConfig.json"
DICT = SKILL / "references" / "vocabulary.json"


def check(ok, message):
    """<summary>所有校驗在最佳化模式下也必須生效。</summary>"""
    if not ok:
        raise ValueError(message)


def hash_file(path):
    """<summary>按實際檔案內容確認版本。</summary>"""
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    """<summary>讀取人工或模型決策，不接受重複鍵造成的靜默覆蓋。</summary>"""
    def unique(pairs):
        """<summary>檢查每層物件。</summary>"""
        result = dict(pairs)
        check(len(result) == len(pairs), "重複 JSON 鍵")
        return result
    return json.loads(Path(path).read_text(encoding="utf-8-sig"), object_pairs_hook=unique)


def save(path, data):
    """<summary>只新增證據檔，避免覆寫上次決策。</summary>"""
    with Path(path).open("x", encoding="utf-8") as stream:
        stream.write(data if isinstance(data, str) else json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def native(src, config, binary, plan=None, mode=None, target=None):
    """<summary>使用與 Unity 共用的標籤解析器，不以正規表示式推測標籤。</summary>"""
    cmd = [binary, "--config", config, "rename", src]
    if plan:
        cmd.extend(["--plan", plan])
    if mode:
        cmd.extend([mode, target])
    return json.loads(subprocess.check_output(cmd))


def scan(src, config, binary, vocab, previous=None):
    """<summary>合併人工鎖定、上次採用及上下文提示，提示本身不能授權寫入。</summary>"""
    doc = native(src, config, binary)
    rules = read(vocab)
    doc.update(file=src.name, vocabularySha256=hash_file(vocab))
    pinned = {}
    if previous:
        prior = read(previous)
        check(prior["file"] == src.name and prior["configSha256"] == doc["configSha256"], "歷史來源或配置不符")
        check(doc["sourceSha256"] in (prior["outputSha256"], prior["sourceSha256"]), "版本已變，須先核對歷史身份")
        pinned = {r["id"]: r for r in prior["rows"] if r["approved"]}
    protected = set(rules["lockedIds"])
    approved_images = rules.get("independentImages", {}).get(doc["sourceSha256"], [])
    # 舊腳本鎖定子節點時，整條祖先路徑也不能變。
    for row in reversed(doc["layers"]):
        if row["name"] in rules["lockedNames"] or row["id"] in protected:
            protected.add(row["id"])
            if row["parentId"] is not None:
                protected.add(row["parentId"])
    for row in doc["layers"]:
        i = row["id"]
        if i in approved_images and row["independentCandidate"]:
            row["lock"] = ""
            row["independentImage"] = True
        if i in protected:
            row["lock"] = "project"
        if i in pinned:
            prior = pinned[i]
            check(row["name"] in (prior["oldName"], prior["expectedName"]) and row["parentId"] == prior["parentId"], "歷史身份不符")
            if row["name"] == prior["expectedName"]:
                row["lock"] = "accepted"
            else:
                row["acceptedBase"] = prior["baseName"]
        base = row["parsed"]["baseName"]
        # 僅產生候選，不將弱證據、歷史別名或畫面文字直接當成業務功能。
        if not row["lock"]:
            words = re.sub(r"^(Btn|Txt|Img|Panel|Input)(?=[A-Z_])", "", base).strip("_ ")
            words = re.sub(r"(?:_?(?:btn|txt|img|panel))$", "", words).strip("_ ")
            row["hint"] = rules["aliases"].get(words) or rules["aliases"].get(row.get("text"))
            if not row["hint"] and words != base and re.fullmatch("[A-Z][A-Za-z0-9]+", words):
                row["hint"] = words
    return doc


def identity(doc):
    """<summary>每個候選集限用一份原稿和一組設定。</summary>"""
    return {k: doc[k] for k in ("file", "sourceSha256", "configSha256", "vocabularySha256")}


def plan_for(doc, decisions, rules, neutral):
    """<summary>一次套入最終名稱，保留未採用項與每個來源鍵，預測一般節點的路徑。</summary>"""
    check(type(neutral) is bool, "明確指定是否採用中性名稱")
    check(identity(doc) == identity(decisions), "決策已過期或屬於其他文檔")
    proposals = {}
    for choice in decisions["choices"]:
        i = choice["id"]
        check(type(i) is int and i not in proposals, "重複或無效 ID")
        check(choice["status"] in ("confirmed", "neutral", "review", "keep"), "無效決策")
        check(isinstance(choice["evidence"], str) and choice["evidence"].strip(), "必須提供證據")
        check(choice["status"] not in ("neutral", "review") or choice.get("unknown"), "必須說明未知用途")
        proposals[i] = choice
    changes, rows, paths, reserved = [], [], {}, set()
    for layer in doc["layers"]:
        if layer.get("acceptedBase"):
            reserved.add((layer["parentId"], layer["acceptedBase"].lower()))
        reserved.add((layer["parentId"], layer["parsed"]["baseName"].lower()))
    for choice in proposals.values():
        reserved.add((choice["parentId"], choice.get("baseName", "").lower()))
    for layer in doc["layers"]:
        i, parent, old = layer["id"], layer["parentId"], layer["name"]
        parsed = layer["parsed"]
        base = parsed["baseName"]
        item = dict(id=i, parentId=parent, oldName=old)
        p = proposals.pop(i, None)
        if p:
            check(not layer["lock"] or p["status"] in ("keep","review"), f"#{i} 受保護")
            check(all(p[k] == v for k, v in item.items()), f"#{i} 父層或原名不符")
        status = p["status"] if p else ("protected" if layer["lock"] else "keep")
        allowed = status == "confirmed" or (status == "neutral" and neutral)
        candidate = base
        if p and p.get("approved") is False:
            allowed = False
        if status in ("confirmed", "neutral"):
            check(not layer["lock"], f"#{i} 鎖定 {layer['lock']}")
            candidate = p["baseName"]
            if candidate == "@Action" and status == "neutral":
                check(parsed["winners"]["main"] == "bt", "未知類型不可分配按鈕名")
                index = 1
                while (parent, f"action{index:02d}") in reserved:
                    index += 1
                candidate = layer.get("acceptedBase", f"Action{index:02d}")
                reserved.add((parent, candidate.lower()))
            check(layer.get("acceptedBase", candidate) == candidate, "不可改寫已採用的配置")
            check(re.fullmatch("[A-Z][A-Za-z0-9]{0,63}", candidate), "只接受英文大駝峰基名")
        allowed = allowed and candidate != base
        if allowed:
            change = dict(item, baseName=candidate)
            if layer.get("independentImage"):
                change["independentImage"] = True
            changes.append(change)
        suffix = old[len(base):] if old.startswith(base) else None
        name = candidate + suffix if allowed else old
        prefix = rules["prefix"].get(parsed["winners"]["main"], "Txt" if layer["kind"] == "Text" else "Panel")
        if layer.get("independentImage"):
            prefix = "Img"
        core = candidate if allowed else base
        expected = core if core.startswith(prefix) and core[len(prefix):len(prefix)+1].isupper() else prefix + core
        expected_path = paths.get(parent, src_root(doc)) + "/" + expected
        slot = rules.get("childPaths", {}).get(parsed["winners"]["main"], "")
        paths[i] = expected_path + ("/" + slot if slot else "")
        rows.append(dict(item, oldPath=layer["path"], baseName=candidate, preservedSuffix=suffix,
                         expectedName=name, expectedUnityPath=None if layer["lock"] else expected_path,
                         status=status, approved=allowed, lock=layer["lock"],
                         impact=("可能變更圖片輸出路徑，須複查新舊圖檔和外部使用方" if layer.get("independentImage") else
                                 "節點及子樹路徑，檢查動畫和字串綁定" if allowed else "保留來源名稱"),
                         evidence=p["evidence"] if p else layer["lock"] or "無充足改名依據",
                         unknown=p.get("unknown", "") if p else "", text=layer.get("text")))
    check(not proposals, "決策中包含未知 ID")
    return dict(sourceSha256=doc["sourceSha256"], configSha256=doc["configSha256"], changes=changes), rows


def src_root(doc):
    """<summary>預估根節點，實際路徑以編輯器生成結果為準。</summary>"""
    return Path(doc["file"]).stem


def report_text(report):
    """<summary>產生可直接閱讀的稽核表，防止圖層中的特殊字元改動表格結構。</summary>"""
    def safe(s):
        """<summary>將文件內容轉為普通文字。</summary>"""
        return str(s).replace("|", "｜").replace("\n", " ").replace("\r", " ").replace("<", "＜").replace("]", "］")
    lines = ["# " + safe(report["file"]), "", f"預檢採用 {report['changed']} 項。原始檔 SHA-256 為 {report['sourceSha256']}。",
             "", "| ID | 原名 | 採用後 | 判斷 | 證據或鎖定原因 | 待確認 |", "|---|---|---|---|---|---|"]
    for r in report["rows"]:
        lines.append("| " + " | ".join(safe(r[k]) for k in ("id","oldName","expectedName","status","evidence","unknown")) + " |")
    return "\n".join(lines) + "\n"


def prepare(src, config, binary, vocab, decisions, directory, neutral=False, previous=None):
    """<summary>先執行完整記憶體回讀與差異比對，通過後才建立可交付計畫。</summary>"""
    doc = scan(src, config, binary, vocab, previous)
    plan, rows = plan_for(doc, decisions, read(vocab), neutral)
    directory.mkdir(parents=True, exist_ok=False)
    path = directory / "plan.json"
    save(path, plan)
    check_result = native(src, config, binary, path)
    report = {k: check_result[k] for k in ("outputSha256","compositeSha256","changed","nonNameSha256")}
    report.update(identity(doc), planSha256=hash_file(path), rows=rows)
    save(directory / "decisions.json", decisions)
    save(directory / "report.json", report)
    save(directory / "report.md", report_text(report))
    return report


def execute(src, config, binary, vocab, directory, dest, verify=False):
    """<summary>只允許同檔名獨立目錄。按原計畫重建成品，並校驗各摘要。</summary>"""
    target = dest.resolve() / src.name
    check("assets" not in [s.lower() for s in target.parts] and target.resolve() != src.resolve(), "請使用 Assets 外的獨立工作目錄")
    plan = directory / "plan.json"
    report = read(directory / "report.json")
    check(report["file"] == src.name and report["planSha256"] == hash_file(plan) and
          report["vocabularySha256"] == hash_file(vocab), "計畫、詞典或來源不符")
    if not verify:
        check(not target.exists() and not target.is_symlink(), "成品路徑已存在，請選擇新目錄")
        target.parent.mkdir(parents=True, exist_ok=True)
        native(src, config, binary, plan, "--output", target)
    result = native(src, config, binary, plan, "--verify", target)
    for k in ("sourceSha256","configSha256","outputSha256","changed","nonNameSha256","compositeSha256"):
        check(result[k] == report[k], f"{k} 不一致")
    return {"file": str(target), "changed": result["changed"], "sha256": result["outputSha256"]}


def main():
    """<summary>支援獨立安裝及原始碼工作區兩種佈署方式。</summary>"""
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage", choices=["scan", "plan", "apply", "verify"])
    p.add_argument("source", type=Path)
    p.add_argument("--config", type=Path, default=CONFIG if CONFIG.exists() else PROJECT/"PSD2UIForSM/PSD2UIForSMConfig.json")
    p.add_argument("--binary", type=Path, default=BINARY if BINARY.exists() else PROJECT/"psd2uiforsm-rs/target/release/psd2uiforsm")
    p.add_argument("--vocab", type=Path, default=DICT)
    for option in ("decisions", "work", "dest", "previous"):
        p.add_argument("--" + option, type=Path)
    p.add_argument("--neutral", action="store_true")
    p.add_argument("--ticket", type=Path, help="掃描時建立限本文件使用的空白 AI 決策檔")
    a = p.parse_args()
    common = (a.source, a.config, a.binary, a.vocab)
    if a.stage == "scan":
        result = scan(*common, a.previous)
        if a.ticket:
            save(a.ticket, dict(identity(result), choices=[]))
    elif a.stage == "plan":
        check(a.work and a.decisions, "需要 --work 和 --decisions")
        result = prepare(*common, read(a.decisions), a.work, a.neutral, a.previous)
        result.pop("rows")
    else:
        check(a.work and a.dest, "需要 --work 和 --dest")
        result = execute(*common, a.work, a.dest, a.stage == "verify")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
