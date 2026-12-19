import re
p = r"C:\Users\DELL\Desktop\FamilyHealth\build_data.py"
s = open(p, encoding="utf-8").read()
s = s.replace('''                if mm:
                    labs.append(L(k, n, float(mm.group(1)), u, "", (mm.group(2) or "").strip()))
                    break''', '''                if mm:
                    g = mm.groups()
                    labs.append(L(k, n, float(g[0]), u, "", (g[1] if len(g) > 1 and g[1] else "").strip()))
                    break''')
open(p, "w", encoding="utf-8").write(s)
