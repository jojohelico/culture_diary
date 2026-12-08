"""Run the pinned Tailwind CSS standalone CLI, downloading and verifying it first if needed.

Usage (from backend/):
    python scripts/tailwind.py -i assets/app.css -o app/static/css/app.css --minify

Standard library only, so it also runs in the Docker build stage and in CI.
The binary is cached in backend/.tools/ (or $TAILWIND_TOOLS_DIR) and is only
executed after its SHA-256 matches the official sha256sums.txt of the release.

To upgrade: change VERSION and copy the new hashes from
https://github.com/tailwindlabs/tailwindcss/releases/download/<VERSION>/sha256sums.txt
"""

import hashlib
import os
import platform
import stat
import subprocess
import sys
import urllib.request
from pathlib import Path

VERSION = "v4.3.5"
SHA256 = {
    "tailwindcss-linux-arm64": "ffcd0d21dbd7c605dc12743ff0c0b47debc963c86b399674084c1c8f2c96ecad",
    "tailwindcss-linux-arm64-musl": "564dad3028c029b0c69042c66a7a79873ed7289b73fcb7b37973fbf79cb9a32f",
    "tailwindcss-linux-x64": "e47695cee3f0d90623a91f3939b08bdee610eb5ad99340adff9d4145b284d6cc",
    "tailwindcss-linux-x64-musl": "bb050edd13f15006d872a9bb1772b908618a8df6806d30bf095cba26a09e640b",
    "tailwindcss-macos-arm64": "f3f4f5d1727e2b693b8f1c9a1492b5dd87008c86ea286bee1589cb458e6235fc",
    "tailwindcss-macos-x64": "a63702686a3ed048b3135d84a73be49ea9d47f880c9b20e54b3ef60934ad8cdf",
    "tailwindcss-windows-x64.exe": "2803583268c53f4713e89943e211081fddb186c0a4a7d07b5c342c6ae853ec95",
}
DOWNLOAD_URL = "https://github.com/tailwindlabs/tailwindcss/releases/download/{version}/{asset}"
TOOLS_DIR = Path(
    os.environ.get("TAILWIND_TOOLS_DIR") or Path(__file__).resolve().parents[1] / ".tools"
)


def asset_name() -> str:
    machine = platform.machine().lower()
    arch = {"x86_64": "x64", "amd64": "x64", "arm64": "arm64", "aarch64": "arm64"}.get(machine)
    system = platform.system()
    if arch is None:
        raise SystemExit(f"tailwind: unsupported CPU architecture {machine!r}")
    if system == "Windows" and arch == "x64":
        return "tailwindcss-windows-x64.exe"
    if system == "Darwin":
        return f"tailwindcss-macos-{arch}"
    if system == "Linux":
        musl = platform.libc_ver()[0] != "glibc"
        return f"tailwindcss-linux-{arch}" + ("-musl" if musl else "")
    raise SystemExit(f"tailwind: unsupported platform {system}/{arch}")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def ensure_binary() -> Path:
    asset = asset_name()
    expected = SHA256[asset]
    binary = TOOLS_DIR / f"{VERSION}-{asset}"
    if binary.exists() and sha256(binary) == expected:
        return binary

    TOOLS_DIR.mkdir(parents=True, exist_ok=True)
    partial = binary.with_suffix(binary.suffix + ".part")
    url = DOWNLOAD_URL.format(version=VERSION, asset=asset)
    print(f"tailwind: downloading {asset} {VERSION}", file=sys.stderr)
    with urllib.request.urlopen(url, timeout=120) as response, partial.open("wb") as out:
        while chunk := response.read(1 << 20):
            out.write(chunk)

    actual = sha256(partial)
    if actual != expected:
        partial.unlink()
        raise SystemExit(
            f"tailwind: checksum mismatch for {asset}\n  expected {expected}\n  got      {actual}"
        )
    partial.replace(binary)
    binary.chmod(binary.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return binary


def main() -> int:
    binary = ensure_binary()
    try:
        return subprocess.call([str(binary), *sys.argv[1:]])
    except KeyboardInterrupt:  # Ctrl+C in watch mode
        return 0


if __name__ == "__main__":
    sys.exit(main())
