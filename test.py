import os
import json
from urllib.parse import unquote
from collections import defaultdict

HISTORY_ROOT = "/root/.vscode-server/data/User/History"
TARGET_WORKSPACE = "/opt/yjw/"
file_versions = defaultdict(list)

for root, dirs, files in os.walk(HISTORY_ROOT):
    meta_path = None
    content_path = None
    for fname in files:
        if fname.endswith(".json"):
            meta_path = os.path.join(root, fname)
        else:
            content_path = os.path.join(root, fname)
    if not meta_path or not content_path:
        continue
    try:
        with open(meta_path, "r", encoding="utf-8") as f:
            meta = json.load(f)
        uri = meta["resource"]
        uri_decoded = unquote(uri)
        pos = uri_decoded.find(TARGET_WORKSPACE)
        if pos != -1:
            real_path = uri_decoded[pos:]
            mtime = os.path.getmtime(content_path)
            file_versions[real_path].append((mtime, content_path))
    except Exception as e:
        print("err", e)

for fp, items in sorted(file_versions.items()):
    print(f"{fp}  → 版本数量：{len(items)}")
print(f"\n总文件数：{len(file_versions)}")