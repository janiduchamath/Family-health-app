import os, glob, re, json, datetime

LAYOUT = r"C:\Users\DELL\Desktop\FamilyHealth\reports_layout"
SRC = r"C:\Users\DELL\Desktop\FamilyHealth\reports"
OUT = r"C:\Users\DELL\Desktop\FamilyHealth\data.js"

UHID_MAP = {
    "REG210447886": "father", "REG210135163": "father", "REG240714186": "father",
    "REG210302724": "mother", "REG230710551": "mother",
    "REG210383502": "grandmother",
    "REG230089834": "janidu", "REG230686591": "osada", "REG230679517": "dinuli",
}

PANEL = {
    "2662": "Lipid Profile", "702": "Renal Function", "630": "Full Blood Count",
    "211": "HbA1c", "8": "Fasting Blood Sugar", "12": "ALT (SGPT)", "13": "AST (SGOT)",
    "257": "ESR", "2676": "Prothrombin Time / INR", "1": "TSH", "186": "Electrolytes",
    "71": "Ionized Calcium", "154": "Alkaline Phosphatase", "241": "Vitamin D",
    "379": "Serum Proteins", "383": "hs-CRP", "1060": "Lipoprotein(a)",
    "435": "Urine Full Report", "728": "Liver Profile", "162": "CRP",
}

FLAG_RE = re.compile(r"\b(NORMAL|HIGH|LOW|EQUIVOCAL|BORDERLINE HIGH|BORDERLINE|DESIRABLE|UNDESIRABLE|OPTIMAL|NEAR OPTIMAL|ABNORMAL)\b")

def L(member, name, v, u="", r="", f=""):
    return {"k": member, "n": name, "v": v, "u": u, "r": r, "f": f}

def num(x):
    return float(x)

def split_ref_flag(rest):
    rest = rest.strip()
    f = ""
    m = FLAG_RE.search(rest)
    if m:
        f = m.group(1)
        ref = (rest[:m.start()] + rest[m.end():]).strip()
    else:
        ref = rest
    return ref, f

# "Referred By" is the only reason-like field printed on the Durdans reports.
# OCR/layout extraction splits some names around the label (e.g. "DR HEMA" +
# "Referred By :L SENANAYAKA"), so match letter-only keys after removing the label.
REFERRERS = [
    ("DR HEMAL SENANAYAKE", ["DRHEMALSENANAYAK"]),
    ("DR SUNETH KARANURATHNA", ["DRSUNETHKARANURATHNA"]),
    ("DR DILMI SOMATHILAKE", ["DRDILMISOMATHILAKE"]),
    ("DR MRS W M M BOTEJU", ["DRMRSWMMBOTEJU"]),
    ("DR HIMALI SUDUSINGHE", ["DRHIMALISUDUSINGHE"]),
    ("DR ISURU JAYAWARDANA", ["DRISURUJAYAWARDANA"]),
    ("DR ANURADHA JAYATHILAKA", ["DRANURADHAJAYATHILAKA"]),
    ("DR GISHAN PIMBURAGE", ["DRGISHANPIMBURAGE"]),
    ("DR BUDDHIKA ILLEPERUMA", ["DRBUDDHIKAILLEPERUMA"]),
    ("DR LUXMAN DISSANAYAKA", ["DRLUXMANDISSANAYAK", "DRLUKSHMANDISSANAYAK"]),
]
def extract_referrer(flat):
    for m in re.finditer(r"Referred\s+[Bb]y", flat):
        win = flat[max(0, m.start() - 60): m.end() + 110]
        win = re.sub(r"Referred\s+[Bb]y", " ", win)
        letters = re.sub(r"[^A-Za-z]", "", win).upper()
        if "SELF" in letters:
            return "Self"
        for canon, keys in REFERRERS:
            if any(k in letters for k in keys):
                return canon
    return ""

def parse_generic(lines, specs):
    """specs: list of (regex, key, display, unit_default)"""
    out = []
    for ln in lines:
        for rx, key, disp, unit in specs:
            m = re.match(rx, ln)
            if m:
                gd = m.groupdict()
                v = float(gd["v"])
                u = gd.get("u") or unit
                ref = (gd.get("rest") or "").strip()
                flag = ""
                if "flag" in gd and gd["flag"]:
                    flag = gd["flag"].strip()
                    ref = re.sub(r"\b" + re.escape(flag) + r"\b", "", ref).strip()
                else:
                    ref, flag = split_ref_flag(ref)
                out.append(L(key, disp, v, u, ref, flag))
                break
    return out

def parse_report(path, fn):
    raw = open(path, encoding="utf-8").read()
    flat = re.sub(r"\s+", " ", raw)
    base = fn[:-4]  # strip .txt
    m = re.match(r"(AHHH\d+)-(\d{6})_([0-9]+)$", base)
    if not m:
        return None
    ahh, ddmmyy, suf = m.group(1), m.group(2), m.group(3)
    if suf not in PANEL:
        return None
    report_no = f"{ahh}-{ddmmyy}"
    date = f"20{ddmmyy[4:6]}-{ddmmyy[2:4]}-{ddmmyy[0:2]}"
    mu = re.search(r"REG\d+", flat)
    uhid = mu.group(0) if mu else ""
    member = UHID_MAP.get(uhid)
    if not member:
        print("!! unknown uhid", fn, uhid); return None
    # skip duplicate "(1)" handled by caller
    lines = [re.sub(r"\s+", " ", l).strip() for l in raw.splitlines()]
    lines = [l for l in lines if l]
    labs, quals = [], []
    # ---------- LIPID ----------
    if suf == "2662":
        for ln in lines:
            pats = [
                (r"^TOTAL CHOLESTEROL/HDL RATIO (\d+(?:\.\d+)?)$", "tc_hdl_ratio", "Total Cholesterol / HDL Ratio", ""),
                (r"^TRIGLYCERIDES/HDL RATIO (\d+(?:\.\d+)?)(?: (.*))?$", "tg_hdl_ratio", "Triglycerides / HDL Ratio", ""),
                (r"^TOTAL CHOLESTEROL (\d+(?:\.\d+)?) mg/dL(?: (.*))?$", "total_cholesterol", "Total Cholesterol", "mg/dL"),
                (r"^HDL CHOLESTEROL (\d+(?:\.\d+)?) mg/dL(?: (.*))?$", "hdl", "HDL Cholesterol", "mg/dL"),
                (r"^LDL CHOLESTEROL (\d+(?:\.\d+)?) mg/dL(?: (.*))?$", "ldl", "LDL Cholesterol", "mg/dL"),
                (r"^TRIGLYCERIDES (\d+(?:\.\d+)?) mg/dL(?: (.*))?$", "triglycerides", "Triglycerides", "mg/dL"),
                (r"^VLDL CHOLESTEROL (\d+(?:\.\d+)?) mg/dL(?: (.*))?$", "vldl", "VLDL Cholesterol", "mg/dL"),
                (r"^NON HDL CHOLESTEROL (\d+(?:\.\d+)?) mg/dL(?: (.*))?$", "non_hdl", "Non-HDL Cholesterol", "mg/dL"),
            ]
            for rx, k, n, u in pats:
                mm = re.match(rx, ln)
                if mm:
                    g = mm.groups()
                    labs.append(L(k, n, float(g[0]), u, "", (g[1] if len(g) > 1 and g[1] else "").strip()))
                    break
    # ---------- RENAL ----------
    elif suf == "702":
        for ln in lines:
            mm = re.match(r"^CREATININE - SERUM mg/dL (.+?) (NORMAL|LOW|HIGH|EQUIVOCAL)$", ln)
            if mm:
                tok, flag = mm.group(1), mm.group(2)
                v = None; ref = ""
                m2 = re.match(r"^(\d+(?:\.\d+)?) - (\d+(?:\.\d+)?) (\d+(?:\.\d+)?)$", tok)
                if m2:
                    v = float(m2.group(3)); ref = f"{m2.group(1)} - {m2.group(2)}"
                else:
                    m3 = re.match(r"^(\d+\.\d) - (\d+\.\d)(\d+\.\d{2})$", tok)
                    if m3:
                        v = float(m3.group(3)); ref = f"{m3.group(1)} - {m3.group(2)}"
                if v is None:
                    print("!! creatinine parse fail", fn, tok)
                else:
                    labs.append(L("creatinine", "Creatinine (Serum)", v, "mg/dL", ref, flag))
            mm = re.match(r"^ESTIMATED GFR .*?90 ?(Over 90|\d+\.\d{2})$", ln)
            if mm:
                val = mm.group(1)
                if val == "Over 90":
                    labs.append(L("egfr", "eGFR (CKD-EPI)", 90.0, "mL/min/1.73m²", "≥ 90", "NORMAL"))
                    labs[-1]["note"] = "Over 90"
                else:
                    v = float(val)
                    flag = "LOW" if v < 60 else ("BORDERLINE LOW" if v < 90 else "NORMAL")
                    labs.append(L("egfr", "eGFR (CKD-EPI)", v, "mL/min/1.73m²", "≥ 90", flag))
    # ---------- CBC ----------
    elif suf == "630":
        cbc = {
            "HAEMOGLOBIN": ("hemoglobin", "Haemoglobin", "g/dL"),
            "RBC": ("rbc", "RBC Count", "x10⁶/mm³"),
            "HCT": ("hct", "Haematocrit (HCT)", "%"),
            "MCV": ("mcv", "MCV", "fL"),
            "MCH": ("mch", "MCH", "pg"),
            "MCHC": ("mchc", "MCHC", "g/dL"),
            "RDW-CV": ("rdw", "RDW-CV", "%"),
            "PLATELET COUNT": ("platelets", "Platelet Count", "/mm³"),
            "MPV": ("mpv", "MPV", "fL"),
            "TOTAL LEUCOCYTE COUNT": ("wbc", "Total Leucocyte Count (WBC)", "/mm³"),
        }
        for ln in lines:
            for label, (k, n, u) in cbc.items():
                mm = re.match(r"^" + re.escape(label) + r" ([\d.]+) (\S+) ([\d.]+ ?- ?[\d.]+) (NORMAL|LOW|HIGH|EQUIVOCAL)$", ln)
                if mm:
                    labs.append(L(k, n, float(mm.group(1)), u, mm.group(3).replace(" ", ""), mm.group(4)))
                    break
            mm = re.match(r"^(NEUTROPHILS|LYMPHOCYTES|EOSINOPHILS|MONOCYTES|BASOPHILS) ([\d.]+) ([\d.]+)$", ln)
            if mm:
                key = {"NEUTROPHILS": "neutrophils", "LYMPHOCYTES": "lymphocytes", "EOSINOPHILS": "eosinophils", "MONOCYTES": "monocytes", "BASOPHILS": "basophils"}[mm.group(1)]
                disp = {"NEUTROPHILS": "Neutrophils", "LYMPHOCYTES": "Lymphocytes", "EOSINOPHILS": "Eosinophils", "MONOCYTES": "Monocytes", "BASOPHILS": "Basophils"}[mm.group(1)]
                labs.append(L(key, disp, float(mm.group(2)), "%", "", ""))
                labs[-1]["abs"] = float(mm.group(3))
    # ---------- HbA1c ----------
    elif suf == "211":
        for ln in lines:
            mm = re.match(r"^(?:GLYCOSYLATED|GLYCATED) HAEMOGLOBIN \(HBA1C\) ([\d.]+) %", ln)
            if mm:
                v = float(mm.group(1))
                flag = "HIGH" if v >= 6.5 else ("HIGH RISK" if v >= 5.7 else "NORMAL")
                labs.append(L("hba1c", "HbA1c", v, "%", "4.0 - 5.6", flag))
    # ---------- Fasting glucose ----------
    elif suf == "8":
        for ln in lines:
            mm = re.match(r"^PLASMA GLUCOSE VENOUS - FASTING ([\d.]+) mg/dL", ln)
            if mm:
                v = float(mm.group(1))
                flag = "HIGH" if v >= 126 else ("IMPAIRED" if v >= 110 else "NORMAL")
                labs.append(L("glucose", "Fasting Plasma Glucose", v, "mg/dL", "65 - 109", flag))
    # ---------- ALT / AST / ALP / calcium / GGT etc ----------
    elif suf in ("12", "13", "154", "71", "257", "186", "1", "162", "383", "1060", "241"):
        specs = {
            "12": [(r"^sGPT \( ALT \) ([\d.]+) U/L (?P<rest>.*)$", "alt", "ALT (SGPT)", "U/L")],
            "13": [(r"^sGOT \( AST \) ([\d.]+) U/L (?P<rest>.*)$", "ast", "AST (SGOT)", "U/L")],
            "154": [(r"^ALKALINE PHOSPHATASE - SERUM ([\d.]+) U/L (?P<rest>.*)$", "alp", "Alkaline Phosphatase", "U/L")],
            "71": [(r"^IONIZED CALCIUM ([\d.]+) mmol/L (?P<rest>.*)$", "ionized_calcium", "Ionized Calcium", "mmol/L")],
            "257": [(r"^ESR 1 HOUR ([\d.]+) mm/hr (?P<rest>.*)$", "esr", "ESR (1 hour)", "mm/hr")],
            "186": [
                (r"^SODIUM - SERUM ([\d.]+) mmol/L (?P<rest>.*)$", "sodium", "Sodium", "mmol/L"),
                (r"^POTASSIUM - SERUM ([\d.]+) mmol/L (?P<rest>.*)$", "potassium", "Potassium", "mmol/L"),
                (r"^CHLORIDE - SERUM ([\d.]+) mmol/L (?P<rest>.*)$", "chloride", "Chloride", "mmol/L"),
            ],
            "1": [(r"^TSH \(3rd generation \) ([\d.]+) \S+ (?P<rest>.*)$", "tsh", "TSH (3rd generation)", "µIU/mL")],
            "162": [(r"^C-REACTIVE PROTEIN ([\d.]+) mg/L$", "crp", "C-Reactive Protein (CRP)", "mg/L")],
            "383": [(r"^ULTRA SENSITIVE CRP ([\d.]+) mg/L$", "hscrp", "hs-CRP (Ultra Sensitive)", "mg/L")],
            "1060": [(r"^LP \(a\) ([\d.]+) mg/dL$", "lpa", "Lipoprotein(a)", "mg/dL")],
            "241": [(r"^TOTAL 25-HYDROXY VITAMIN D LEVEL ([\d.]+) ng/mL$", "vitamin_d", "Vitamin D (25-OH)", "ng/mL")],
        }[suf]
        for rx, key, disp, unit in specs:
            for ln in lines:
                mm = re.match(rx, ln)
                if mm:
                    gd = mm.groupdict()
                    v = float(gd.get("v") or mm.group(1)); rest = (gd.get("rest") or "").strip()
                    ref, flag = split_ref_flag(rest) if rest else ("", "")
                    if not flag:
                        if key == "crp":
                            flag = "HIGH" if v > 8 else "NORMAL"
                        elif key == "hscrp":
                            flag = "HIGH" if v > 3 else ("AVERAGE" if v >= 1 else "LOW RISK")
                        elif key == "lpa":
                            flag = "HIGH" if v >= 30 else "NORMAL"
                        elif key == "vitamin_d":
                            flag = "DEFICIENT" if v < 10 else ("INSUFFICIENT" if v < 30 else ("SUFFICIENT" if v <= 100 else "TOXIC"))
                    labs.append(L(key, disp, v, unit, ref, flag))
                    break
    # ---------- PT / INR ----------
    elif suf == "2676":
        for ln in lines:
            vals = {
                r"^PROTHROMBIN TIME ([\d.]+) seconds": ("pt", "Prothrombin Time", "seconds", "13.0 - 16.0"),
                r"^NORMAL CONTROL ([\d.]+) seconds": ("pt_control", "PT Control", "seconds", ""),
                r"^PROTHROMBIN RATIO ([\d.]+)": ("pt_ratio", "Prothrombin Ratio", "", ""),
                r"^INR ([\d.]+)": ("inr", "INR", "", "0.8 - 1.2"),
            }
            for rx, (k, n, u, ref) in vals.items():
                mm = re.match(rx, ln)
                if mm:
                    v = float(mm.group(1))
                    flag = ""
                    if k == "inr":
                        flag = "HIGH" if v > 1.2 else "NORMAL"
                    elif k == "pt":
                        flag = "HIGH" if v > 16 else "NORMAL"
                    labs.append(L(k, n, v, u, ref, flag)); break
    # ---------- Proteins (379) ----------
    elif suf == "379":
        for ln in lines:
            mm = re.match(r"^(PROTEIN TOTAL - SERUM|ALBUMIN - SERUM|GLOBULIN - SERUM|ALBUMIN/GLOBULIN RATIO) ([\d.]+)(?: (\S+))?(?: (.*))?$", ln)
            if mm:
                label, v, unit, rest = mm.group(1), float(mm.group(2)), mm.group(3), (mm.group(4) or "").strip()
                keymap = {"PROTEIN TOTAL - SERUM": ("total_protein", "Total Protein", "g/dL"), "ALBUMIN - SERUM": ("albumin", "Albumin", "g/dL"), "GLOBULIN - SERUM": ("globulin", "Globulin", "g/dL"), "ALBUMIN/GLOBULIN RATIO": ("ag_ratio", "Albumin / Globulin Ratio", "")}
                k, n, u = keymap[label]
                ref, flag = split_ref_flag(rest) if rest else ("", "")
                labs.append(L(k, n, v, unit if unit and not unit.isdigit() else u, ref, flag))
    # ---------- Liver profile (728) ----------
    elif suf == "728":
        mapping = {
            "PROTEIN TOTAL - SERUM": ("total_protein", "Total Protein", "g/dL"),
            "ALBUMIN - SERUM": ("albumin", "Albumin", "g/dL"),
            "GLOBULIN - SERUM": ("globulin", "Globulin", "g/dL"),
            "BILIRUBIN TOTAL - SERUM": ("total_bilirubin", "Total Bilirubin", "mg/dL"),
            "BILIRUBIN DIRECT - SERUM": ("direct_bilirubin", "Direct Bilirubin", "mg/dL"),
            "BILIRUBIN INDIRECT - SERUM": ("indirect_bilirubin", "Indirect Bilirubin", "mg/dL"),
            "ALKALINE PHOSPHATASE - SERUM": ("alp", "Alkaline Phosphatase", "U/L"),
            "sGPT ( ALT )": ("alt", "ALT (SGPT)", "U/L"),
            "GGT": ("ggt", "GGT", "U/L"),
            "sGOT ( AST )": ("ast", "AST (SGOT)", "U/L"),
            "ALBUMIN/GLOBULIN RATIO": ("ag_ratio", "Albumin / Globulin Ratio", ""),
        }
        for ln in lines:
            for label, (k, n, u) in mapping.items():
                mm = re.match(r"^" + re.escape(label) + r" ([\d.]+)(?: (\S+))?(?: (.*))?$", ln)
                if mm:
                    v = float(mm.group(1)); unit = mm.group(2) or ""; rest = (mm.group(3) or "").strip()
                    if k == "ag_ratio":
                        labs.append(L(k, n, v, "", "", "")); break
                    ref, flag = split_ref_flag(rest) if rest else ("", "")
                    labs.append(L(k, n, v, u, ref, flag)); break
    # ---------- Urine ----------
    elif suf == "435":
        keys = [
            ("COLOUR", "Colour"), ("APPEARANCE", "Appearance"), ("SPECIFIC GRAVITY", "Specific Gravity"),
            ("REACTION (pH)", "Reaction (pH)"), ("PROTEIN", "Protein"), ("SUGAR (GLUCOSE)", "Sugar (Glucose)"),
            ("KETONES", "Ketones"), ("UROBILINOGEN", "Urobilinogen"), ("BILE PIGMENT", "Bile Pigment"),
            ("NITRITE", "Nitrite"), ("PUS CELLS", "Pus Cells (per h.p.f.)"), ("RED CELLS", "Red Cells (per h.p.f.)"),
            ("EPITHELIAL CELLS", "Epithelial Cells"), ("CASTS", "Casts"), ("CRYSTALS", "Crystals"),
            ("ORGANISMS", "Organisms"), ("OTHERS", "Others"),
        ]
        for ln in lines:
            for k, disp in keys:
                if ln.startswith(k + " "):
                    val = ln[len(k):].strip()
                    if not val or val.startswith("|"): continue
                    if len(val) > 40: continue
                    # strip header garbage
                    if any(b in val for b in ["Laboratory Investigation", "CENTRIFUGED", "URINE FULL", "Reported"]): continue
                    quals.append({"k": k, "n": disp, "v": val})
                    break
    return {"report_no": report_no, "file": os.path.basename(fn).replace(".txt", ".pdf"), "member": member, "date": date, "panel": PANEL[suf], "labs": labs, "quals": quals, "referrer": extract_referrer(flat)}

records = {}
reports = []
files = sorted(glob.glob(os.path.join(LAYOUT, "*.txt")))
for p in files:
    fn = os.path.basename(p)
    if "(1)" in fn: continue
    r = parse_report(p, fn)
    if not r: continue
    reports.append({"id": r["report_no"], "memberId": r["member"], "date": r["date"], "title": r["panel"], "file": r["file"], "no": r["report_no"], "referrer": r["referrer"]})
    key = r["member"] + "|" + r["date"]
    rec = records.setdefault(key, {"id": key.replace("|", "_"), "memberId": r["member"], "date": r["date"], "labs": [], "quals": [], "reports": []})
    rec["labs"].extend(r["labs"])
    rec["quals"].extend(r["quals"])
    rec["reports"].append({"id": r["report_no"], "title": r["panel"], "file": r["file"], "no": r["report_no"]})

# order labs sensibly by key catalog order
ORDER = ["total_cholesterol","hdl","ldl","triglycerides","vldl","non_hdl","tc_hdl_ratio","tg_hdl_ratio","lpa",
         "glucose","hba1c","creatinine","egfr","alt","ast","ggt","alp","total_protein","albumin","globulin","ag_ratio",
         "total_bilirubin","direct_bilirubin","indirect_bilirubin","sodium","potassium","chloride","ionized_calcium",
         "tsh","vitamin_d","crp","hscrp","esr","pt","pt_control","pt_ratio","inr",
         "hemoglobin","rbc","hct","mcv","mch","mchc","rdw","platelets","mpv","wbc","neutrophils","lymphocytes","eosinophils","monocytes","basophils"]
for rec in records.values():
    rec["labs"].sort(key=lambda x: ORDER.index(x["k"]) if x["k"] in ORDER else 99)

members = [
    {"id": "father", "name": "Dinesh Kulasooriya", "relation": "Father", "role": "You", "sex": "M", "color": "#0d9488", "uhid": ["REG210447886", "REG210135163", "REG240714186"], "reportNames": ["MR DINESH KULASOORIYA", "MR D KULASOORIYA", "MR S D KULASOORIYA"], "dob": "", "heightCm": None, "bloodGroup": "", "conditions": [], "allergies": [], "notes": ""},
    {"id": "mother", "name": "Sakunthala Udangamuwa", "relation": "Mother", "role": "", "sex": "F", "color": "#db2777", "uhid": ["REG210302724", "REG230710551"], "reportNames": ["MRS SAKUNTHALA UDANGAMUWA"], "dob": "", "heightCm": None, "bloodGroup": "", "conditions": [], "allergies": [], "notes": ""},
    {"id": "grandmother", "name": "Sisilin Hewage", "relation": "Grandmother", "role": "", "sex": "F", "color": "#7c3aed", "uhid": ["REG210383502"], "reportNames": ["MRS S HEWAGE"], "dob": "", "heightCm": None, "bloodGroup": "", "conditions": [], "allergies": [], "notes": ""},
    {"id": "janidu", "name": "Janidu Chamath", "relation": "Elder brother", "role": "Son", "sex": "M", "color": "#2563eb", "uhid": ["REG230089834"], "reportNames": ["MASTER JANIDU CHAMATH"], "dob": "", "heightCm": None, "bloodGroup": "", "conditions": [], "allergies": ["Dust mites", "Milk"], "notes": ""},
    {"id": "osada", "name": "Osada Kulasooriya", "relation": "Younger brother", "role": "Son", "sex": "M", "color": "#ea580c", "uhid": ["REG230686591"], "reportNames": ["MASTER O H KULASOORIYA"], "dob": "", "heightCm": None, "bloodGroup": "", "conditions": [], "allergies": ["Dust mites", "Milk", "Meat (all except chicken)"], "notes": "Has only tried pork among meats."},
    {"id": "dinuli", "name": "Dinuli Imasha", "relation": "Sister", "role": "Daughter", "sex": "F", "color": "#e11d48", "uhid": ["REG230679517"], "reportNames": ["MISS DINULI IMASHA"], "dob": "", "heightCm": None, "bloodGroup": "", "conditions": [], "allergies": ["Meat", "Medicines"], "notes": ""},
]

recs = sorted(records.values(), key=lambda r: (r["date"], r["memberId"]))
data = {"version": 3, "generatedAt": datetime.datetime.now().isoformat(timespec="seconds"), "source": "Durdans Medical Center Anuradhapura laboratory reports", "members": members, "records": recs, "reports": sorted(reports, key=lambda r: (r["date"], r["id"]))}

# Repair glyphs the PDF font encoding turned into U+FFFD.
FIXES = {
    "mL/min/1.73m\ufffd": "mL/min/1.73m\u00b2",
    "\ufffdIU/mL": "\u00b5IU/mL",
    "x106/mm": "\u00d710\u2076/mm",
    "x10\u2076/mm": "\u00d710\u2076/mm",
    "/mm3": "/mm\u00b3",
}
FLAG_PREFIX = re.compile(r"^(NORMAL|HIGH|LOW|BORDERLINE HIGH|BORDERLINE LOW|DESIRABLE|UNDESIRABLE|OPTIMAL|EQUIVOCAL|POSITIVE|NEGATIVE)(?=\s*\d)")
def fix_txt(s):
    if not isinstance(s, str):
        return s
    for a, b in FIXES.items():
        s = s.replace(a, b)
    if s.startswith("\ufffd "):
        s = "up to " + s[2:]
    return s
for rec in data["records"]:
    for lab in rec["labs"]:
        for key in ("u", "r", "n", "note", "f"):
            if key in lab:
                lab[key] = fix_txt(lab[key])
        # PDF extraction sometimes glued the flag onto the reference range ("NORMAL6.6 - 8.3").
        if isinstance(lab.get("r"), str):
            lab["r"] = FLAG_PREFIX.sub("", lab["r"]).strip()
    for qual in rec["quals"]:
        qual["v"] = fix_txt(qual["v"])
    rec["date"] = rec["date"]
for rep in data["reports"]:
    rep["title"] = fix_txt(rep["title"])
for m in data["members"]:
    m["name"] = fix_txt(m["name"])

with open(OUT, "w", encoding="utf-8") as f:
    f.write("// Auto-generated from Durdans lab reports (see reports/ folder)\nwindow.FAMILY_DATA = ")
    json.dump(data, f, ensure_ascii=False, indent=1)
    f.write(";\n")
with open(r"C:\Users\DELL\Desktop\FamilyHealth\data.json", "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=1)

from collections import Counter
print("reports:", len(reports), "records:", len(recs), "members:", Counter(r["memberId"] for r in recs))
print("labs per member:", Counter({m["id"]: sum(len(r["labs"]) for r in recs if r["memberId"]==m["id"]) for m in members}))
print("panels:", Counter(r["title"] for r in reports))
print("referrers:", Counter(r["referrer"] or "(not printed)" for r in reports))
for r in recs:
    print(f'{r["date"]} {r["memberId"]:11s} labs={len(r["labs"]):2d} quals={len(r["quals"]):2d} panels={",".join(x["title"] for x in r["reports"])}')
