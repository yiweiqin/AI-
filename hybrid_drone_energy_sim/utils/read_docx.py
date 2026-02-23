# -*- coding: utf-8 -*-
import zipfile
import xml.etree.ElementTree as ET
import glob
import os
import re

# 使用项目根目录查找 docx（utils 的上级的上级 = hybrid_drone_energy_sim）
_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(_root)
docx = glob.glob("*20260123*.docx")
if not docx:
    docx = glob.glob("*.docx")
path = docx[0] if docx else None
if not path:
    print("No docx found")
    raise SystemExit(1)

with zipfile.ZipFile(path, "r") as z:
    xml = z.read("word/document.xml").decode("utf-8")

# Strip namespaces
xml2 = re.sub(r"<w:([^>\s]+)", r"<\1", xml)
xml2 = re.sub(r"</w:([^>]+)>", r"</\1>", xml2)
root = ET.fromstring(xml2)

def get_text(elem):
    t = elem.text or ""
    for c in elem:
        t += get_text(c)
    t += elem.tail or ""
    return t

out = []
for p in root.iter("p"):
    s = get_text(p).strip()
    if s:
        out.append(s)

result = "\n".join(out)
print(result)
# save for inspection
with open(os.path.join(_root, "docx_content.txt"), "w", encoding="utf-8") as f:
    f.write(result)
