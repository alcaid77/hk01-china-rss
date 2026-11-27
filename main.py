import requests
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from html import unescape
import re

# 香港01中国频道 API
API_URL = "https://web-data.api.hk01.com/v2/feed/category/5?bucketId=00000"

RSS_FILE = "feed.xml"
RSS_TITLE = "香港01中国新闻"
RSS_LINK = "https://www.hk01.com/"
RSS_DESCRIPTION = "香港01中国栏目新闻自动更新"


def clean_html(text):
    if not text:
        return ""
    text = unescape(str(text))
    text = re.sub(r"<script.*?</script>", "", text, flags=re.I | re.S)
    text = re.sub(r"<style.*?</style>", "", text, flags=re.I | re.S)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def get_value(item, keys):
    for key in keys:
        value = item.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return ""


def find_articles(data):
    results = []

    def walk(obj):
        if isinstance(obj, dict):
            title = get_value(obj, ["title", "headline", "name"])
            link = get_value(obj, ["url", "link", "shareUrl", "webUrl"])

            if title and link and link.startswith("http"):
                results.append(obj)

            for value in obj.values():
                walk(value)

        elif isinstance(obj, list):
            for value in obj:
                walk(value)

    walk(data)
    return results


def main():
    print("开始抓取香港01中国频道...")

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64) AppleWebKit/537.36 Chrome/132 Safari/537.36",
        "Accept": "application/json",
    }

    response = requests.get(API_URL, headers=headers, timeout=30)
    response.raise_for_status()

    data = response.json()
    articles = find_articles(data)

    # 去重
    unique_articles = []
    seen = set()

    for article in articles:
        link = get_value(article, ["url", "link", "shareUrl", "webUrl"])
        if link and link not in seen:
            seen.add(link)
            unique_articles.append(article)

    if not unique_articles:
        raise RuntimeError(
            "API没有识别到新闻内容，请检查接口返回数据。\n"
            + str(data)[:1500]
        )

    print(f"识别到 {len(unique_articles)} 篇新闻")

    rss = ET.Element("rss", version="2.0")
    channel = ET.SubElement(rss, "channel")

    ET.SubElement(channel, "title").text = RSS_TITLE
    ET.SubElement(channel, "link").text = RSS_LINK
    ET.SubElement(channel, "description").text = RSS_DESCRIPTION
    ET.SubElement(channel, "language").text = "zh-Hant"

    ET.SubElement(channel, "lastBuildDate").text = (
        datetime.now(timezone.utc).strftime("%a, %d %b %Y %H:%M:%S GMT")
    )

    for article in unique_articles[:50]:
        title = get_value(article, ["title", "headline", "name"])
        link = get_value(article, ["url", "link", "shareUrl", "webUrl"])

        summary = get_value(
            article,
            ["description", "summary", "excerpt", "intro", "content", "text"]
        )

        published = get_value(
            article,
            ["publishedAt", "publishTime", "createdAt", "date", "time"]
        )

        item = ET.SubElement(channel, "item")
        ET.SubElement(item, "title").text = clean_html(title)
        ET.SubElement(item, "link").text = link
        ET.SubElement(item, "guid", isPermaLink="true").text = link

        if summary:
            ET.SubElement(item, "description").text = clean_html(summary)
        else:
            ET.SubElement(item, "description").text = clean_html(title)

        if published:
            ET.SubElement(item, "pubDate").text = published

    tree = ET.ElementTree(rss)
    tree.write(RSS_FILE, encoding="utf-8", xml_declaration=True)

    print(f"RSS生成成功：{RSS_FILE}")
    print(f"新闻数量：{len(unique_articles[:50])}")


if __name__ == "__main__":
    main()
