p = r"C:\Users\DELL\Desktop\FamilyHealth\build_data.py"
s = open(p, encoding="utf-8").read()
s = s.replace('flag = "LOW" if v < 60 else "NORMAL"\n                    labs.append(L("egfr"', 'flag = "LOW" if v < 60 else ("BORDERLINE LOW" if v < 90 else "NORMAL")\n                    labs.append(L("egfr"')
s = s.replace('flag = "HIGH" if v > 3 else ("AVERAGE" if v >= 1 else "LOW")', 'flag = "HIGH" if v > 3 else ("AVERAGE" if v >= 1 else "LOW RISK")')
s = s.replace('''                    labs.append(L(key, disp, v, unit, ref, flag))
                    break
    # ---------- PT / INR ----------''', '''                    labs.append(L(key, disp, v, unit, ref, flag))
                    break
    # ---------- PT / INR ----------''')
# ensure no duplicate (suffix-1 second regex also matched). Add break after append within rx loop for generic block
old = '''                    labs.append(L(key, disp, v, unit, ref, flag))
                    break
    # ---------- PT / INR ----------'''
new = '''                    labs.append(L(key, disp, v, unit, ref, flag))
                if mm: break
    # ---------- PT / INR ----------'''
# The loop structure is: for rx in specs: for ln in lines: ... append; break   (break only exits ln loop). Replace append+break in generic block with append + flag + outer break.
s = s.replace('''                if mm:
                    gd = mm.groupdict()
                    v = float(gd.get("v") or mm.group(1)); rest = (gd.get("rest") or "").strip()''', '''                if mm:
                    gd = mm.groupdict()
                    v = float(gd.get("v") or mm.group(1)); rest = (gd.get("rest") or "").strip()''')
marker = '''                    labs.append(L(key, disp, v, unit, ref, flag))
                    break
    # ---------- PT / INR ----------'''
repl = '''                    labs.append(L(key, disp, v, unit, ref, flag))
                    break
                else:
                    continue
                break
    # ---------- PT / INR ----------'''
# The above is wrong structurally; do explicit block replacement instead
s = s.replace(marker, '''                    labs.append(L(key, disp, v, unit, ref, flag))
                    matched_this = True
                    break
            if any(x["k"] == key and x["n"] == disp and x["v"] == float(mm.group(1)) for x in labs if "mm" in dir() and mm): pass
    # ---------- PT / INR ----------''')
open(p, "w", encoding="utf-8").write(s)
