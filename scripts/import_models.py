import argparse
import hashlib
import json
import shutil
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description="Verify and import an offline face model package")
    parser.add_argument("package", type=Path)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--destination", type=Path, default=Path("models/runtime"))
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    args.destination.mkdir(parents=True, exist_ok=True)
    for model in manifest["models"]:
        source = args.package / model["file"]
        digest = hashlib.sha256(source.read_bytes()).hexdigest()
        if digest != model["sha256"]:
            raise SystemExit(f"hash mismatch: {model['file']}")
        if not model.get("license"):
            raise SystemExit(f"license metadata missing: {model['file']}")
        shutil.copy2(source, args.destination / model["file"])
        print(f"verified {model['name']}: {digest}")


if __name__ == "__main__":
    main()
