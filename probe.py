import requests

BASE = "https://web-data.api.hk01.com/v2/feed"

IDS = {
    "即時中國": 364,
    "大國小事": 366,
    "北上廣東": 477,
    "台灣新聞": 367,
    "藝文中國": 369,
    "中國觀察": 458,
}

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/132",
    "Accept": "application/json",
}

def inspect(url):
    try:
        r = requests.get(url, headers=headers, timeout=20)
        print("HTTP:", r.status_code)
        if not r.ok:
            print("响应:", r.text[:250])
            return

        data = r.json()
        items = data.get("items", []) if isinstance(data, dict) else []

        print("顶层字段:", list(data.keys()) if isinstance(data, dict) else type(data))
        print("项目数量:", len(items))

        for entry in items[:3]:
            article = entry.get("data", entry)
            if isinstance(article, dict):
                print("标题:", article.get("title"))
                print("栏目:", article.get("zone", {}).get("name"))
                print("分类:", article.get("mainCategory"))
                print("链接:", article.get("canonicalUrl"))

    except Exception as e:
        print("错误:", repr(e))


for name, cid in IDS.items():
    print("\n" + "=" * 50)
    print("测试栏目:", name, "ID:", cid)

    # 测试 category 路径
    print("\n[category接口]")
    inspect(f"{BASE}/category/{cid}?bucketId=00000")

    # 测试 channel 路径
    print("\n[channel接口]")
    inspect(f"{BASE}/channel/{cid}?bucketId=00000")
