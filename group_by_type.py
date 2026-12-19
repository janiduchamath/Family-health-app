import os, glob, re, collections
d = r"C:\Users\DELL\Desktop\FamilyHealth\reports_text"
by = collections.defaultdict(list)
for p in sorted(glob.glob(os.path.join(d, "*.txt"))):
    fn = os.path.basename(p); suf = fn.split("_")[-1].replace(".txt","")
    t = open(p, encoding="utf-8").read(); flat = re.sub(r"\s+"," ",t)
    u = re.search(r"REG\d+", flat); u = u.group(0) if u else "?"
    by[suf].append((fn, u))
for suf in sorted(by, key=lambda s: (len(s), s)):
    print(f"### suffix {suf}  ({len(by[suf])} files)")
    for fn,u in by[suf]: print("   ", u, fn)
