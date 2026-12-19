import re, sys
d = r"C:\Users\DELL\Desktop\FamilyHealth\reports_layout"
def show(fn):
    t = open(d + "\\" + fn, encoding="utf-8").read()
    print("=" * 20, fn)
    for ln in t.splitlines():
        s = re.sub(r"\s{2,}", " | ", ln.strip())
        if s: print(s)
for f in sys.argv[1:]: show(f)
