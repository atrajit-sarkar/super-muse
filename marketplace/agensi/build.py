"""Build the offline Agensi pilot. No upload or network."""
import argparse
from pathlib import Path
import subprocess
import sys
import zipfile

BASE = Path(__file__).resolve().parent
SKILL = BASE / "super-muse-token-aware-scheduler"
EXPECTED = {"SKILL.md", "LICENSE", "references/input.md", "scripts/recommend.py"}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=BASE / "dist")
    args = parser.parse_args()
    paths = [p for p in SKILL.rglob("*") if p.is_file()]
    if any(p.is_symlink() for p in SKILL.rglob("*")):
        raise SystemExit("symlink not permitted")
    names = {p.relative_to(SKILL).as_posix() for p in paths}
    if names != EXPECTED:
        raise SystemExit("unexpected file set: " + repr(names))
    skill = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    if not skill.startswith("---\nname: super-muse-token-aware-scheduler\ndescription:"):
        raise SystemExit("skill frontmatter missing")
    if not (SKILL / "LICENSE").read_text().startswith("MIT License"):
        raise SystemExit("license missing")
    for path in paths:
        path.read_text(encoding="utf-8")
        if path.suffix == ".py" and path.stat().st_size >= 20000:
            raise SystemExit("script exceeds 20 KB")
    subprocess.run([sys.executable, str(SKILL / "scripts/recommend.py"), "--self-test"], check=True)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    target = args.output_dir / "super-muse-token-aware-scheduler-v1.0.0.zip"
    with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for name in sorted(names):
            # Fixed timestamps, reproducible ZIP bytes; no host metadata.
            entry = zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0))
            entry.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(entry, (SKILL / name).read_bytes())
    with zipfile.ZipFile(target) as z:
        assert set(z.namelist()) == EXPECTED and z.testzip() is None
        for name in EXPECTED:
            assert z.read(name) == (SKILL / name).read_bytes()
    print(f"Verified ZIP: {target} ({target.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
