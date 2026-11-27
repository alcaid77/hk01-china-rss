import requests
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import format_datetime
import re
import html

API_URL = "https://web-data.api.hk01.com/v2/feed/category/0?bucketId=00000"

RSS_TITLE = "香港01｜中国新闻"
RSS_LINK = "https://www.hk01.com/"
RSS_DESCRIPTION = "香港01中国栏目新闻自动更新"
RSS_FILE = "feed.xml"

# 中国频道所属子栏目
CHINA_CHANNELS = {
    "即時中國",
    "大國小事",
    "北上廣東",
    "藝文中國",
    "中國觀察",
    "台灣新聞",
    "即时中国",
    "大国小事",
    "北上广东",
    "艺文中国",
    "中国观察",
    "台湾新闻",
}


def clean_html(text):
    if not text:
        return ""
    text = html.unescape(str(text))
    text = re.sub(r"<script.*?</script>", "", text, flags=re.I | re.S)
    text = re.sub(r"<style.*?</style>", "", text, flags=re.I | re.S)
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def get_text(data, keys):
    for key in keys:
        value = data.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return ""


def get_categories(article):
    names = set()

    main_category = article.get("mainCategory")
    if isinstance(main_category, str):
        names.add(main_category.strip())

    for category in article.get("categories", []):
        if isinstance(category, dict):
            name = category.get("publishName") or category.get("name")
            if name:
                names.add(str(name).strip())

    zone = article.get("zone")
    if isinstance(zone, dict):
        name = zone.get("publishName") or zone.get("name")
        if name:
            names.add(str(name).strip())

    return names


def is_china_article(article):
    return bool(get_categories(article) & CHINA_CHANNELS)


def parse_date(value):
    if not value:
        return None

    try:
        if isinstance(value, (int, float)):
            # Unix timestamp
            if value > 100000000000:
                value = value / 1000
            return datetime.fromtimestamp(value, timezone.utc)

        if isinstance(value, str):
            value = value.strip()

            # Unix timestamp stored as text
            if value.isdigit():
                number = int(value)
                if number > 100000000000:
                    number = number / 1000
                return datetime.fromtimestamp(number, timezone.utc)

            # ISO date
            return datetime.fromisoformat(
                value.replace("Z", "+00:00")
            ).astimezone(timezone.utc)

    except Exception:
        return None

    return None


def main():
    print("开始抓取香港01中国频道...")

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/132 Safari/537.36",
        "Accept": "application/json",
    }

    response = requests.get(API_URL, headers=headers, timeout=30)
    response.raise_for_status()
    result = response.json()

    raw_items = result.get("items", [])
    print(f"API返回项目数：{len(raw_items)}")

    articles = []

    for entry in raw_items:
        article = entry.get("data", {})
        if not isinstance(article, dict):
            continue

        title = get_text(article, ["title", "metaTitle"])
        link = get_text(article, ["canonicalUrl", "publishUrl"])

        if not title or not link:
            continue

        articles.append(article)

    print(f"有效新闻数：{len(articles)}")

    # 显示 API 返回的栏目名称，方便核实分类
    category_counts = {}
    for article in articles:
        for name in get_categories(article):
            category_counts[name] = category_counts.get(name, 0) + 1

    print("API栏目统计：")
    for name, count in sorted(
        category_counts.items(), key=lambda x: x[1], reverse=True
    ):
        print(f"  {name}: {count}")

    # 只保留中国频道相关子栏目
    china_articles = [
        article for article in articles if is_china_article(article)
    ]

    # 按链接去重
    unique = []
    seen = set()

    for article in china_articles:
        link = get_text(article, ["canonicalUrl", "publishUrl"])
        if link not in seen:
            seen.add(link)
            unique.append(article)

    if not unique:
        raise RuntimeError(
            "没有识别到中国频道新闻。请查看上面的栏目统计，"
            "确认实际栏目名称后再调整筛选规则。"
        )

    print(f"中国栏目新闻数：{len(unique)}")

    rss = ET.Element("rss", version="2.0")
    channel = ET.SubElement(rss, "channel")

    ET.SubElement(channel, "title").text = RSS_TITLE
    ET.SubElement(channel, "link").text = RSS_LINK
    ET.SubElement(channel, "description").text = RSS_DESCRIPTION
    ET.SubElement(channel, "language").text = "zh-Hant"

    ET.SubElement(channel, "lastBuildDate").text = format_datetime(
        datetime.now(timezone.utc)
    )

    for article in unique[:50]:
        title = get_text(article, ["title", "metaTitle"])
        link = get_text(article, ["canonicalUrl", "publishUrl"])

        summary = get_text(
            article,
            [
                "description",
                "summary",
                "excerpt",
                "intro",
                "metaDescription",
                "content",
            ],
        )

        published = (
            article.get("publishedAt")
            or article.get("publishTime")
            or article.get("publishDate")
            or article.get("createdAt")
        )

        item = ET.SubElement(channel, "item")
        ET.SubElement(item, "title").text = clean_html(title)
        ET.SubElement(item, "link").text = link
        ET.SubElement(item, "guid", isPermaLink="true").text = link

        ET.SubElement(item, "description").text = (
            clean_html(summary) if summary else clean_html(title)
        )

        date = parse_date(published)
        if date:
            ET.SubElement(item, "pubDate").text = format_datetime(date)

        category_names = sorted(get_categories(article))
        if category_names:
            ET.SubElement(item, "category").text = category_names[0]

    ET.ElementTree(rss).write(
        RSS_FILE, encoding="utf-8", xml_declaration=True
    )

    print(f"RSS生成成功：{RSS_FILE}")
    print(f"写入新闻数：{min(len(unique), 50)}")


if __name__ == "__main__":
    main()
