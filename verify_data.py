import json
d = json.load(open(r"C:\Users\DELL\Desktop\FamilyHealth\data.json", encoding="utf-8"))
for r in d["records"]:
    if (r["memberId"], r["date"]) in [("father","2023-05-12"),("father","2024-01-28"),("grandmother","2024-04-27"),("janidu","2024-01-29"),("osada","2024-01-29"),("dinuli","2025-05-05"),("mother","2026-06-16"),("mother","2026-07-16"),("father","2026-10-17"),("father","2026-08-02"),("grandmother","2026-01-12"),("grandmother","2026-12-14"),("father","2025-03-02"),("grandmother","2023-07-12"),("mother","2025-07-21")]:
        print("="*10, r["memberId"], r["date"], [x["title"] for x in r["reports"]])
        for l in r["labs"]:
            extra = f' abs={l["abs"]}' if "abs" in l else ""
            note = f' note={l["note"]}' if "note" in l else ""
            print(f'  {l["k"]:18s} {l["n"]:32s} {l["v"]:>8} {l["u"]:12s} ref=[{l["r"]:12s}] flag={l["f"]}{extra}{note}')
        for q in r["quals"]:
            print(f'  URINE {q["n"]:28s} {q["v"]}')
