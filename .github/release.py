"""<summary>以最近公開的正式版為基準，驗證附件後才發佈。</summary>"""
import hashlib
import json
import os
from pathlib import Path
import re
from urllib.request import Request, urlopen

PACKAGE = Path("psd-ui-rename-macos-arm64.zip")
MARKER = "<!-- psd-ui-rename:automated-draft -->"


def request(method, route, data=None):
    """<summary>只向本倉庫的 GitHub API 傳送資料。失敗時停止，避免把查詢失敗當作初次發佈。</summary>"""
    host = "api.github.com"
    content_type = "application/json"
    if isinstance(data, bytes):
        host = "uploads.github.com"
        content_type = "application/zip"
    elif data is not None:
        data = json.dumps(data).encode()
    url = f"https://{host}/repos/{os.environ['GITHUB_REPOSITORY']}/{route}"
    headers = {"Authorization": "Bearer " + os.environ["GH_TOKEN"], "Content-Type": content_type}
    with urlopen(Request(url, data=data, headers=headers, method=method), timeout=90) as response:
        return json.loads(response.read() or b"null")


def list_releases():
    """<summary>遍歷所有分頁，含可重用的草稿與過去已發佈的提交。</summary>"""
    rows = []
    page = 1
    while True:
        batch = request("GET", f"releases?per_page=100&page={page}")
        rows.extend(batch)
        if len(batch) < 100:
            return rows
        page += 1


def next_version(rows, sha):
    """<summary>按正式發佈時間取上一版，只遞增修訂號。重跑成功的提交不再發佈。</summary>"""
    stable = [r for r in rows if not r["draft"] and not r["prerelease"] and r["published_at"]]
    if any(r["target_commitish"] == sha for r in stable):
        return None
    if not stable:
        return "v1.0.0"
    last = max(stable, key=lambda r: (r["published_at"], r["id"]))["tag_name"]
    match = re.fullmatch(r"(v[0-9]+[.][0-9]+[.])([0-9]+)", last)
    if not match:
        raise ValueError(f"上一個正式版 {last} 不符合 v主版.次版.修訂號，請先核對")
    return match[1] + str(int(match[2]) + 1)


def publish(sha, notes, data):
    """<summary>只重用本流程建立的草稿，保留人工草稿及既有標籤。</summary>"""
    rows = list_releases()
    tag = next_version(rows, sha)
    if not tag:
        print(f"{sha} 已發佈")
        return
    print(f"準備發佈 {tag}", flush=True)
    # 已存在的標籤可能指向另一份原始碼，不能直接用它發佈或跳過版號。
    refs = request("GET", f"git/matching-refs/tags/{tag}")
    if any(r["ref"] == f"refs/tags/{tag}" and r["object"]["sha"] != sha for r in refs):
        raise ValueError(f"{tag} 已指向其他提交")
    draft = next((r for r in rows if r["tag_name"] == tag), None)
    fields = {"tag_name": tag, "name": "psd-ui-rename " + tag, "target_commitish": sha,
              "body": MARKER + "\n" + notes, "draft": True}
    if draft:
        if not (draft["draft"] and draft["author"]["login"] == "github-actions[bot]"
                and (draft["body"] or "").startswith(MARKER)):
            raise ValueError(f"{tag} 已被其他發佈占用")
        draft = request("PATCH", f"releases/{draft['id']}", fields)
    else:
        draft = request("POST", "releases", fields)
    path = f"releases/{draft['id']}"
    # 上次可能在上傳中斷線，僅替換自動草稿中同名的附件。
    for asset in draft["assets"]:
        if asset["name"] == PACKAGE.name:
            request("DELETE", f"releases/assets/{asset['id']}")
    asset = request("POST", f"{path}/assets?name={PACKAGE.name}", data)
    digest = "sha256:" + hashlib.sha256(data).hexdigest()
    if asset["state"] != "uploaded" or asset["size"] != len(data) or asset.get("digest") != digest:
        raise ValueError("附件未完整上傳，保留草稿供重試")
    # 公開為最後一個寫入動作。即使回應遺失，重跑也能依提交識別已發佈的版本。
    result = request("PATCH", path, {"draft": False, "body": notes, "make_latest": "true"})
    if result["draft"] or not result["published_at"] or result["tag_name"] != tag:
        raise ValueError("無法確認正式版狀態")
    print(result["html_url"])


if __name__ == "__main__":
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text())
    publish(os.environ["GITHUB_SHA"], event["head_commit"]["message"], PACKAGE.read_bytes())
