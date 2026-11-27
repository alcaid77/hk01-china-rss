import requests
from collections import Counter

BASE = "https://web-data.api.hk01.com/v2/feed/category/"

CATEGORIES = {
    "即时中国": 2,
    "北上广东": 14,
    "艺文中国": 4,
    "中国观察": 5,
    "大国小事": 366,
    "台湾新闻": 367,
}

headers = {
    "User-Agent": "Mozilla/5.0",
    "Accept": "application/json",
}

for name, cid in CATEGORIES.items():
    print("\n" + "=" * 50)
    print(f"测试栏目: {name} | ID: {cid}")

    try:
        r = requests.get(
            f"{BASE}{cid}?bucketId=00000",
            headers=headers,
            timeout=25,
        )
        print("HTTP状态:", r.status_code)
        r.raise_for_status()

        data = r.json()
        items = data.get("items", [])

        print("文章数量:", len(items))
        print("nextOffset:", data.get("nextOffset"))

        counter = Counter()

        for entry in items:
            a = entry.get("data", entry)
            main = a.get("mainCategory", "未知")
            counter[main] += 1

        print("文章主分类统计:")
        for category, count in counter.most_common():
            print(f"  {category}: {count}")

        print("\n前3篇文章:")
        for entry in items[:3]:
            a = entry.get("data", entry)
            print("- 标题:", a.get("title"))
            print("  主分类:", a.get("mainCategory"))
            print("  链接:", a.get("canonicalUrl") or a.get("publishUrl"))

    except Exception as e:
        print("错误:", repr(e))
