"""Download Pyodide into vendor/pyodide/ so the code runner works without a CDN.

FYP2 code runner trial. Run once:  python get_pyodide.py

Without this folder, the code runner loads Pyodide from the jsDelivr CDN
instead. The folder is about 14 MB and is not committed (see .gitignore).
"""

import io
import os
import shutil
import sys
import tarfile
import urllib.request

VERSION = "314.0.8"   # keep in step with PYODIDE_VERSION in app.py
URL = f"https://registry.npmjs.org/pyodide/-/pyodide-{VERSION}.tgz"
HERE = os.path.dirname(os.path.abspath(__file__))
TARGET = os.path.join(HERE, "vendor", "pyodide")
NEEDED = {"pyodide.mjs", "pyodide.asm.mjs", "pyodide.asm.wasm",
          "python_stdlib.zip", "pyodide-lock.json", "package.json"}


def main() -> int:
    print(f"Downloading Pyodide {VERSION} from the npm registry...")
    with urllib.request.urlopen(URL, timeout=120) as res:
        data = res.read()
    shutil.rmtree(TARGET, ignore_errors=True)
    os.makedirs(TARGET)
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tar:
        for member in tar.getmembers():
            name = member.name.removeprefix("package/")
            if member.isfile() and name in NEEDED:
                with tar.extractfile(member) as src, open(os.path.join(TARGET, name), "wb") as dst:
                    shutil.copyfileobj(src, dst)
    missing = NEEDED - set(os.listdir(TARGET))
    if missing:
        print("Missing from the download:", ", ".join(sorted(missing)))
        return 1
    print(f"Done: {TARGET}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
