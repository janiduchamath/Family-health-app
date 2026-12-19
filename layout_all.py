import os, glob
from pypdf import PdfReader
src = r"C:\Users\DELL\Desktop\FamilyHealth\reports"
out = r"C:\Users\DELL\Desktop\FamilyHealth\reports_layout"
os.makedirs(out, exist_ok=True)
for p in sorted(glob.glob(os.path.join(src, "*.pdf"))):
    r = PdfReader(p)
    txt = "\n".join((pg.extract_text(extraction_mode="layout") or "") for pg in r.pages)
    open(os.path.join(out, os.path.splitext(os.path.basename(p))[0] + ".txt"), "w", encoding="utf-8").write(txt)
print("done", len(glob.glob(os.path.join(out, "*.txt"))))
