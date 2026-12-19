import os, glob, sys
from pypdf import PdfReader
src = r"C:\Users\DELL\Desktop\FamilyHealth\reports"
out = r"C:\Users\DELL\Desktop\FamilyHealth\reports_text"
os.makedirs(out, exist_ok=True)
for p in sorted(glob.glob(os.path.join(src, "*.pdf"))):
    try:
        r = PdfReader(p)
        txt = "\n".join((pg.extract_text() or "") for pg in r.pages)
        name = os.path.splitext(os.path.basename(p))[0] + ".txt"
        open(os.path.join(out, name), "w", encoding="utf-8").write(txt)
        print(f"{os.path.basename(p)} | pages={len(r.pages)} | chars={len(txt)}")
    except Exception as e:
        print("ERR", p, e)
