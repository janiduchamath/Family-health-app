import os, glob, re, sys
d = r"C:\Users\DELL\Desktop\FamilyHealth\reports_layout"
codes = set(sys.argv[1].split(","))
for p in sorted(glob.glob(os.path.join(d, "*.txt"))):
    fn = os.path.basename(p)
    if "(1)" in fn: continue
    suf = fn.split("_")[-1].replace(".txt","")
    if suf not in codes: continue
    t = open(p, encoding="utf-8").read()
    lines = [re.sub(r"\s{2,}", " | ", l.strip()) for l in t.splitlines()]
    lines = [l for l in lines if l]
    print("=" * 15, fn)
    # print from first line with panel header info: result region
    start = 0
    for i,l in enumerate(lines):
        if re.search(r"Laboratory Investigation|COMPLETE BLOOD COUNT|URINE FULL REPORT|LIPID PROFILE|PROTHROMBIN TIME|THYROID-STIMULATING|C-REACTIVE|VITAMIN D|CALCIUM IONIZED|ALKALINE PHOSPHATASE|ERYTHROCYTE|PLASMA|LIVER PROFILE|ELECTROLYTE|PROTEINS|LIPOPROTEIN|CRP|CREATININE|CYSTATIN|MAGNESIUM|PHOSPHATE|URIC|IRON|FERRITIN|VITAMIN B|FOLATE|T3|T4", l, re.I):
            start = i; break
    for l in lines[start:start+48]:
        if re.match(r"^(Reported on|Printed on|Page \d|Comment)", l): break
        print("  ", l)
