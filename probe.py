
import requests
import json

BASE = "https://web-data.api.hk01.com/v2/feed/category/"

CATEGORIES = {
    "即时中国": (364, "即時中國"),
    "大国小事": (366, "大國小事"),
    "台湾新闻": (367, "台灣新聞"),
    "艺文中国": (369, "藝文中國"),
    "中国观察": (458, "中國觀察"),
}

HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Accept": "application/json",
}

for name, (cid, expected) in CATEGORIES.items():
    print("\n" + "=" * 60)
    print(f"栏目: {name} | ID: {cid}")

    try:
        r = requests.get(
            f"{BASE}{cid}?bucketId=00000",
            headers=HEADERS,
            timeout=25,
        )
        r.raise_for_status()
        data = r.json()

        items = data.get("items", [])
        article = None

        for entry in items:
            a = entry.get("data", entry)
            if a.get("mainCategory") == expected:
                article = a
                break

        if not article:
            print("没有找到符合分类的文章")
            continue

        print("\n文章标题:", article.get("title"))
        print("\n字段总览:")

        for key, value in article.items():
            if isinstance(value, (dict, list)):
                output = json.dumps(
                    value, ensure_ascii=False, default=str
                )
            else:
                output = str(value)

            print(f"\n[{key}]")
            print(output[:1200])

    except Exception as e:
        print("错误:", repr(e))
