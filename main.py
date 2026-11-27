
import requests
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from html.parser import HTMLParser
from html import unescape
from concurrent.futures import ThreadPoolExecutor

BASE = "https://web-data.api.hk01.com/v2/feed/category/"

CATEGORIES = {
    "即時中國": (364, "即時中國"),
    "大國小事": (366, "大國小事"),
    "台灣新聞": (367, "台灣新聞"),
    "藝文中國": (369, "藝文中國"),
    "中國觀察": (458, "中國觀察"),
}

HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Accept": "application/json,text/html",
}

class TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)

    def get_text(self):
        return " ".join(self.parts)

class MetaParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.description = ""

    def handle_starttag(self, tag, attrs):
        if tag != "meta":
            return

        attrs = dict(attrs)
        name = (attrs.get("name") or "").lower()
        prop = (attrs.get("property") or "").lower()

        if name == "description" or prop == "og:description":
            value = attrs.get("content", "")
            if value and len(value) > len(self.description):
                self.description = value

def clean_text(value):
    if not value:
        return ""

    parser = TextExtractor()
    try:
        parser.feed(str(value))
        text = parser.get_text()
    except Exception:
        text = str(value)

    text = unescape(text)
    return " ".join(text.split()).strip()

def get_web_summary(url, title):
    try:
        response = requests.get(
            url,
            headers=HEADERS,
            timeout=20,
        )
        response.raise_for_status()

        parser = MetaParser()
        parser.feed(response.text)

        summary = clean_text(parser.description)

        if summary and summary != title and len(summary) > 20:
            return summary[:1200]

    except Exception as e:
        print(f"  网页摘要读取失败: {e}")

    return ""

def get_summary(article, url, title):
    # 优先读取香港01文章网页的真实摘要
    summary = get_web_summary(url, title)
    if summary:
        return summary

    # 网页读取失败时，使用 API 备用字段
    fields = [
        "summary",
        "description",
        "excerpt",
        "intro",
        "metaDescription",
        "subtitle",
        "content",
    ]

    for field in fields:
        value = article.get(field)
        if value:
            text = clean_text(value)
            if text and text != title and len(text) > 20:
                return text[:1200]

    return "点击标题阅读全文。"

def get_url(article):
    url = article.get("canonicalUrl") or article.get("publishUrl") or ""

    if url.startswith("/"):
        url = "https://www.hk01.com" + url

    return url

def get_date(article):
    fields = [
        "publishTime",
        "publishDate",
        "publishedAt",
        "createdAt",
        "updatedAt",
        "timestamp",
        "date",
    ]

    for field in fields:
        value = article.get(field)

        if value is None:
            continue

        try:
            if isinstance(value, (int, float)):
                if value > 100000000000:
                    value = value / 1000

                return datetime.fromtimestamp(value, timezone.utc)

            if isinstance(value, str):
                value = value.strip()

                if value.isdigit():
                    num = int(value)

                    if num > 100000000000:
                        num = num / 1000

                    return datetime.fromtimestamp(num, timezone.utc)

                dt = datetime.fromisoformat(
                    value.replace("Z", "+00:00")
                )

                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)

                return dt.astimezone(timezone.utc)

        except Exception:
            continue

    return datetime.now(timezone.utc)

def fetch_articles():
    articles = []
    seen = set()

    for category_name, (cid, expected_category) in CATEGORIES.items():
        print(f"正在抓取: {category_name} ({cid})")

        try:
            response = requests.get(
                f"{BASE}{cid}?bucketId=00000",
                headers=HEADERS,
                timeout=30,
            )

            response.raise_for_status()
            data = response.json()
            items = data.get("items", [])

            matched = 0

            for entry in items:
                article = entry.get("data", entry)

                if article.get("mainCategory") != expected_category:
                    continue

                title = clean_text(article.get("title"))
                url = get_url(article)

                if not title or not url or url in seen:
                    continue

                seen.add(url)
                matched += 1

                articles.append({
                    "title": title,
                    "url": url,
                    "article": article,
                    "summary": "",
                    "category": category_name,
                    "date": get_date(article),
                })

            print(f"  返回 {len(items)} 篇，符合分类 {matched} 篇")

        except Exception as e:
            print(f"  抓取失败: {e}")

    articles.sort(key=lambda x: x["date"], reverse=True)

    print("\n开始读取新闻网页摘要...")

    def enrich(article):
        article["summary"] = get_summary(
            article["article"],
            article["url"],
            article["title"],
        )

        return article

    with ThreadPoolExecutor(max_workers=5) as executor:
        articles = list(executor.map(enrich, articles))

    success = sum(
        1 for a in articles
        if a["summary"] != "点击标题阅读全文。"
    )

    print(f"成功取得详细摘要: {success}/{len(articles)} 篇")

    return articles

def build_rss(articles):
    rss = ET.Element("rss", version="2.0")
    channel = ET.SubElement(rss, "channel")

    ET.SubElement(channel, "title").text = "香港01中国新闻"
    ET.SubElement(channel, "link").text = "https://www.hk01.com/"
    ET.SubElement(channel, "description").text = (
        "香港01中国新闻 RSS：即时中国、大国小事、台湾新闻、艺文中国、中国观察"
    )
    ET.SubElement(channel, "language").text = "zh-Hant"

    ET.SubElement(channel, "lastBuildDate").text = (
        datetime.now(timezone.utc).strftime(
            "%a, %d %b %Y %H:%M:%S GMT"
        )
    )

    for article in articles:
        item = ET.SubElement(channel, "item")

        ET.SubElement(item, "title").text = article["title"]
        ET.SubElement(item, "link").text = article["url"]

        ET.SubElement(
            item, "guid", isPermaLink="true"
        ).text = article["url"]

        ET.SubElement(item, "description").text = article["summary"]
        ET.SubElement(item, "category").text = article["category"]

        ET.SubElement(item, "pubDate").text = (
            article["date"].strftime(
                "%a, %d %b %Y %H:%M:%S GMT"
            )
        )

    tree = ET.ElementTree(rss)
    ET.indent(tree, space="  ")

    tree.write(
        "feed.xml",
        encoding="utf-8",
        xml_declaration=True,
    )

def main():
    articles = fetch_articles()

    print(f"\n合并去重后文章总数: {len(articles)}")

    if not articles:
        raise RuntimeError("没有抓取到符合条件的中国新闻，停止生成 RSS")

    build_rss(articles)

    print("RSS 已生成: feed.xml")

if __name__ == "__main__":
    main()
