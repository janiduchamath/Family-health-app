from pypdf import PdfReader
import sys
for fn in ["AHHH3740362-280124_630.pdf", "AHHH2748734-120523_2662.pdf", "AHHH3797373-120224_702.pdf"]:
    r = PdfReader(r"C:\Users\DELL\Desktop\FamilyHealth\reports\\" + fn)
    for mode in ["layout"]:
        t = r.pages[0].extract_text(extraction_mode=mode)
        print("=========", fn, mode, "chars", len(t))
        print(t[:2600])
