
import requests
import re
import json
from html.parser import HTMLParser

URL = "https://www.hk01.com/即時中國/60415163/殲-15首降遼寧艦14周年-航母著艦到底有多難"

headers = {
    "User-Agent": "Mozilla/5.0",
    "Accept": "text/html,application/xhtml+xml",
}

r = requests.get(URL, headers=headers, timeout=30)
r.raise_for_status()

html = r.text

print("HTTP状态:", r.status_code)
print("网页长度:", len(html))

print("\n========== 网页摘要字段 ==========")

patterns = [
    r'<meta[^>]+(?:name|property)=["\']description["\'][^>]+content=["\'](.*?)["\']',
    r'<meta[^>]+content=["\'](.*?)["\'][^>]+(?:name|property)=["\']description["\']',
    r'<meta[^>]+property=["\']og:description["\'][^>]+content=["\'](.*?)["\']',
    r'"description"\s*:\s*"([^"]{20,1000})"',
    r'"articleBody"\s*:\s*"([^"]{20,3000})"',
]

for pattern in patterns:
    matches = re.findall(pattern, html, re.I | re.S)
    for value in matches[:5]:
        print("\n", value[:1200])

print("\n========== JSON-LD ==========")

scripts = re.findall(
    r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
    html,
    re.I | re.S,
)

for script in scripts[:3]:
    print(script[:5000])

print("\n========== 正文关键词位置 ==========")

for word in ["articleBody", "description", "content"]:
    positions = [m.start() for m in re.finditer(word, html, re.I)]
    print(word, "出现次数:", len(positions))
