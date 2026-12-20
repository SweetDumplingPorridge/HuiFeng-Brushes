"""Build one or more HuiFeng brush packs without touching any app profile."""

from argparse import ArgumentParser
from hashlib import sha256
from importlib import import_module
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TARGETS = {
    key: ext
    for key, ext in {
        "krita": "bundle",
        "photoshop": "abr",
        "sketchbook": "skbrushes",
    }.items()
    if (ROOT / key / "export.py").is_file()
}


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("target", choices=[*TARGETS, "all"], default="all", nargs="?")
    parser.add_argument("--out", type=Path, default=ROOT / "dist")
    args = parser.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)
    for target in TARGETS if args.target == "all" else [args.target]:
        module = import_module(target + ".export")
        module.export(args.out)
        file = args.out / ("HuiFeng." + TARGETS[target])
        print(sha256(file.read_bytes()).hexdigest(), file.name)


if __name__ == "__main__":
    main()
