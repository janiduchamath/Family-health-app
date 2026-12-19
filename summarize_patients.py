import os, glob, re, collections
d = r"C:\Users\DELL\Desktop\FamilyHealth\reports_text"
rows = []
for p in sorted(glob.glob(os.path.join(d, "*.txt"))):
    t = open(p, encoding="utf-8").read()
    flat = re.sub(r"\s+", " ", t)
    m = re.search(r"(MR|MRS|MISS|MS|MASTER|BABY|REV)[.\s]+([A-Z][A-Z.\s]{2,45}?)\s*(?::|/|UHID|Age|Specimen|$)", flat)
    name = (m.group(1)+" "+m.group(2)).strip() if m else "?"
    a = re.search(r"/\s*(\d+)\s*Y\s*([MF])", flat)
    age = f"{a.group(1)}{a.group(2)}" if a else "?"
    u = re.search(r"REG\d+", flat)
    uhid = u.group(0) if u else "?"
    fn = os.path.basename(p)
    ds = re.search(r"-(\d{6})_", fn)
    dt = ds.group(1) if ds else "?"
    suffix = fn.split("_")[-1].replace(".txt","")
    rows.append((name, age, uhid, dt, suffix, fn))
c = collections.Counter((r[0], r[1], r[2]) for r in rows)
for k, v in sorted(c.items(), key=lambda x: -x[1]):
    print(f"{v:2d}x  {k[0]:35s} {k[1]:4s} UHID={k[2]}")
print("----")
for r in rows:
    if r[0] == "?" or r[2] == "?": print("UNPARSED:", r)
