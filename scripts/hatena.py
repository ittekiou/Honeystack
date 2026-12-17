import os
import base64
import urllib.request
import xml.etree.ElementTree as ET

ATOM = "http://www.w3.org/2005/Atom"
APP = "http://www.w3.org/2007/app"
ENDPOINT = "https://blog.hatena.ne.jp/hajime_t/bluebone.hateblo.jp/atom/entry"

def create_entry(title, body, draft=True):
    ET.register_namespace("", ATOM)
    ET.register_namespace("app", APP)
    entry = ET.Element(f"{{{ATOM}}}entry")
    ET.SubElement(entry, f"{{{ATOM}}}title").text = title
    ET.SubElement(entry, f"{{{ATOM}}}content", {"type": "text/plain"}).text = body
    control = ET.SubElement(entry, f"{{{APP}}}control")
    ET.SubElement(control, f"{{{APP}}}draft").text = "yes" if draft else "no"
    auth = base64.b64encode(("hajime_t:" + os.environ["HATENA_API_KEY"]).encode()).decode()
    request = urllib.request.Request(
        ENDPOINT,
        data=ET.tostring(entry, encoding="utf-8", xml_declaration=True),
        headers={"Authorization": "Basic " + auth, "Content-Type": "application/atom+xml; charset=utf-8"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        result = ET.fromstring(response.read())
        print("HTTP", response.status)
        print("Entry ID:", result.findtext(f"{{{ATOM}}}id"))
        print("Draft:", result.findtext(f"{{{APP}}}control/{{{APP}}}draft"))
        return result

if __name__ == "__main__":
    create_entry("🍯 Honeystack ── 蜜壺の試験便", "開花は随時。集荷は定時。熟成は不定。\n\nこれは接続確認用の下書きです。")
