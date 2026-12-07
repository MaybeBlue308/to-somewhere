"""Run with LibreOffice's bundled Python (it carries the UNO bridge):

    <lo>/program/python uno_export.py <soffice> <profile_dir> <pdf_dir> file1.docx [file2.docx ...]

Opens each .docx hidden, updates every index (TOC, list of figures/tables) and field, then exports
PDF. The .docx itself is not modified. Prints one `OK <pdf>` or `FAIL <docx> <reason>` per file.
"""
import os
import subprocess
import sys
import time
import uuid

import uno
from com.sun.star.beans import PropertyValue


def prop(name, value):
    p = PropertyValue()
    p.Name, p.Value = name, value
    return p


def main():
    soffice, profile, pdf_dir, files = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]
    pipe = "techdocs_" + uuid.uuid4().hex[:8]
    proc = subprocess.Popen([soffice, "--headless", "--invisible", "--nologo", "--norestore", "--nodefault",
                             "--nolockcheck", f"-env:UserInstallation={uno.systemPathToFileUrl(profile)}",
                             f"--accept=pipe,name={pipe};urp;StarOffice.ComponentContext"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    local = uno.getComponentContext()
    resolver = local.ServiceManager.createInstanceWithContext("com.sun.star.bridge.UnoUrlResolver", local)
    ctx = None
    for _ in range(240):
        try:
            ctx = resolver.resolve(f"uno:pipe,name={pipe};urp;StarOffice.ComponentContext")
            break
        except Exception:
            time.sleep(0.5)
    if ctx is None:
        proc.kill()
        print("FAIL - LibreOffice did not start")
        return 2
    desktop = ctx.ServiceManager.createInstanceWithContext("com.sun.star.frame.Desktop", ctx)
    rc = 0
    for f in files:
        try:
            url = uno.systemPathToFileUrl(os.path.abspath(f))
            doc = desktop.loadComponentFromURL(url, "_blank", 0, (prop("Hidden", True),))
            indexes = doc.getDocumentIndexes()
            for _ in range(2):           # second pass: page numbers move once the TOC is filled
                for i in range(indexes.getCount()):
                    indexes.getByIndex(i).update()
                doc.getTextFields().refresh()
            pdf = os.path.join(pdf_dir, os.path.splitext(os.path.basename(f))[0] + ".pdf")
            doc.storeToURL(uno.systemPathToFileUrl(pdf), (prop("FilterName", "writer_pdf_Export"),))
            doc.close(True)
            print("OK", pdf, flush=True)
        except Exception as e:  # report and continue with the next file
            rc = 1
            print("FAIL", f, str(e).replace("\n", " ")[:300], flush=True)
    try:
        desktop.terminate()
    except Exception:
        pass
    try:
        proc.wait(timeout=60)
    except subprocess.TimeoutExpired:
        proc.kill()
    return rc


if __name__ == "__main__":
    sys.exit(main())
