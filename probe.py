
import requests
import re
from html.parser import HTMLParser

URL = "https://www.hk01.com/即時中國/60415163/殲-15首降遼寧艦14周年-航母著艦到底有多難"

r = requests.get(
    URL,
    headers={"User-Agent": "Mozilla/5.0"},
    timeout=30,
)
r.raise_for_status()
html = r.text

print("网页长度:", len(html))

class MetaParser(HTMLParser):
    def handle_starttag(self, tag, attrs):
        if tag == "meta":
            a = dict(attrs)
            if a.get("name") in ("description", "twitter:description") or a.get("property") in ("og:description",):
                print("\nMETA:", a)

parser = MetaParser()
parser.feed(html)

keywords = [
    "11月23日是中國自主研製",
    "殲-15艦載機成功著艦14周年",
]

for word in keywords:
    print("\n========== 搜索:", word, "==========")
    positions = [m.start() for m in re.finditer(re.escape(word), html)]

    print("出现次数:", len(positions))

    for pos in positions[:3]:
        print("\n--- 网页源码上下文 ---")
        print(html[max(0, pos-1200):pos+2500])
