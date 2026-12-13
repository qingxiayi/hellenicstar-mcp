"""Build once and pin the same portable wheel in independent product checkouts."""
import argparse
import hashlib
from pathlib import Path
import re
import shutil
import subprocess
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
PIN = re.compile(r"^\./vendor/hellenicstar_core-[0-9.]+-py3-none-any\.whl$", re.M)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("products", nargs="+", type=Path)
    parser.add_argument("--check", action="store_true", help="Compare only, without updating products")
    args = parser.parse_args()
    version = re.search(r'^version = "([0-9.]+)"', (ROOT / "pyproject.toml").read_text(), re.M)[1]
    subprocess.run(["uv", "build", "--wheel", "--offline"], cwd=ROOT, check=True)
    source = ROOT / "dist" / f"hellenicstar_core-{version}-py3-none-any.whl"
    with ZipFile(source) as archive:
        assert f'__version__ = "{version}"' in archive.read("hellenicstar_core/__init__.py").decode()
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    template = (ROOT / "tools/core_release.py.in").read_text()
    module = template.replace("@VERSION@", version).replace("@DIGEST@", digest)
    for product in args.products:
        product = product.resolve()
        requirements = product / "requirements.txt"
        if not requirements.is_file() or not (product / "services/core_host.py").is_file():
            raise SystemExit(f"Unknown product: {product}")
        wheel = product / "vendor" / source.name
        pin = "./vendor/" + wheel.name
        release = product / "core_release.py"
        if args.check:
            if not wheel.is_file() or hashlib.sha256(wheel.read_bytes()).hexdigest() != digest or release.read_text() != module:
                raise SystemExit(f"Stale core: {product}")
        else:
            wheel.parent.mkdir(exist_ok=True)
            shutil.copyfile(source, wheel)
            release.write_text(module)
        for f in (requirements, product / "requirements.lock", product / "requirements-dev.lock"):
            if not f.exists():
                continue
            old = f.read_text()
            if args.check:
                if PIN.findall(old) != [pin]:
                    raise SystemExit(f"Stale requirement: {f}")
            else:
                f.write_text(PIN.sub(pin, old) if PIN.search(old) else old.rstrip() + "\n" + pin + "\n")
        print(product.name, version, digest)


if __name__ == "__main__":
    main()
