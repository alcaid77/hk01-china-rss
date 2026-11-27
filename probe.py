import requests
from collections import Counter

BASE = "https://web-data.api.hk01.com/v2/feed/category/"

IDS = {
    "即時中國": 364,
    "大國小事": 366,
    "北上廣東（待核實）": 477,
    "台灣新聞": 367,
    "藝文中國": 369,
    "中國觀察": 458,
    "综合接口": 0,
}

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/132",
    "Accept": "application/json",
}


def get_article(entry):
    return entry.get("data", entry) if isinstance(entry, dict) else {}


def get_names(article):
    names = []

    main = article.get("mainCategory")
    if main:
        names.append(str(main))

    for c in article.get("categories", []):
        if isinstance(c, dict):
            n = c.get("publishName") or c.get("name")
            if n:
                names.append(str(n))

    zone = article.get("zone")
    if isinstance(zone, dict):
        n = zone.get("publishName") or zone.get("name")
        if n:
            names.append("zone:" + str(n))

    return names


def inspect(name, cid):
    url = f"{BASE}{cid}?bucketId=00000"
    print("\n" + "=" * 65)
    print(f"栏目测试：{name}  ID={cid}")
    print("URL:", url)

    try:
        r = requests.get(url, headers=headers, timeout=25)
        print("HTTP:", r.status_code)
        r.raise_for_status()

        data = r.json()
        items = data.get("items", [])
        print("项目数量:", len(items))
        print("顶层 category:", data.get("category"))
        print("顶层 zone:", data.get("zone"))
        print("nextOffset:", data.get("nextOffset"))

        # 统计实际文章分类和 zone
        counter = Counter()
        for entry in items:
            article = get_article(entry)
            for n in set(get_names(article)):
                counter[n] += 1

        print("分类统计:")
        for n, count in counter.most_common():
            print(f"  {n}: {count}")

        # 输出栏目菜单，帮助寻找真实 ID
        menu = data.get("menu")
        if menu:
            print("menu结构/内容:")
            print(str(menu)[:2500])

        print("新闻样本:")
        for entry in items[:5]:
            article = get_article(entry)
            print(" -", article.get("title"))
            print("   categories:", article.get("categories"))
            print("   mainCategory:", article.get("mainCategory"))
            print("   zone:", article.get("zone"))

    except Exception as e:
        print("请求失败:", repr(e))


for name, cid in IDS.items():
    inspect(name, cid)
