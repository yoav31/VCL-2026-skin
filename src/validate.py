import os
OUT_ROOT = os.environ.get("VLC_SKIN_OUT", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "build"))
import sys
from lxml import etree
dtd = etree.DTD(open(sys.argv[1]))
for f in sys.argv[2:]:
    doc = etree.parse(f)
    ok = dtd.validate(doc)
    print(f, ok)
    for e in list(dtd.error_log.filter_from_errors())[:30]: print("  ", e.line, e.message)
