import requests
from collections import Counter

BASE = "https://web-data.api.hk01.com/v2/feed/category/"

IDS = {
    "即時中國": 364,
    "大國小事": 366,
    "台灣新聞": 367,
    "藝文中國": 369,
    "中國觀察": 458,
}

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/132",
    "Accept": "application/json",
}


def scan_menu(obj):
    """从 menu 中找出与中国、广东有关的栏目及ID"""
    if isinstance(obj, dict):
        name = str(obj.get("publishName") or obj.get("name") or "")
        cid = obj.get("categoryId", obj.get("channelId", obj.get("id")))

        if any(k in name for k in ["中國", "中国", "广东", "廣東", "北上"]):
            print("  菜单发现:", name, "| ID:", cid)

        for v in obj.values():
            scan_menu(v)

    elif isinstance(obj, list):
        for v in obj:
            scan_menu(v)


for name, cid in IDS.items():
    print("\n" + "=" * 55)
    print("栏目:", name, "| ID:", cid)

    try:
        r = requests.get(
            f"{BASE}{cid}?bucketId=00000",
            headers=headers,
            timeout=25,
        )
        r.raise_for_status()
        data = r.json()

        items = data.get("items", [])
        print("返回文章:", len(items))
        print("nextOffset:", data.get("nextOffset"))

        counter = Counter()

        for entry in items:
            a = entry.get("data", entry)

            # 主分类
            main_id = a.get("mainCategoryId")
            main_name = a.get("mainCategory")
            if main_name:
                counter[f"主分类 {main_id}: {main_name}"] += 1

            # 文章自身分类
            for c in a.get("categories", []):
                if isinstance(c, dict):
                    c_id = c.get("categoryId")
                    c_name = c.get("publishName") or c.get("name")
                    if c_name:
                        counter[f"分类 {c_id}: {c_name}"] += 1

        print("文章分类统计:")
        for label, count in counter.most_common():
            print(f"  {label} = {count}")

    except Exception as e:
        print("错误:", repr(e))


print("\n" + "=" * 55)
print("额外检查中国栏目菜单（从即时中国接口读取）")

try:
    r = requests.get(
        f"{BASE}364?bucketId=00000",
        headers=headers,
        timeout=25,
    )
    r.raise_for_status()
    data = r.json()

    scan_menu(data.get("menu", {}))

except Exception as e:
    print("菜单读取失败:", repr(e))
