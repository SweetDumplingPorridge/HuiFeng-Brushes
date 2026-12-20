"""Build a self-contained EXTRA release and a source archive per host."""

import io
import subprocess
from argparse import ArgumentParser
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from zipfile import ZipFile

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from build import ROOT, TARGETS
from huifeng import footprint, write_member

EXTRA = ROOT / "extra"
VERSION = "1.2.0"
HOSTS = {"krita": "Krita", "photoshop": "Photoshop", "sketchbook": "Sketchbook"}
BASE = [
    "build.py",
    "build_extra.py",
    "huifeng.py",
    "requirements.txt",
    "data/run.csv",
    "data/ku.csv",
    "extra/README.md",
    "extra/engine.js",
    "extra/samples.cjs",
]
FILES = {
    "krita": [
        "extra/worker.cjs",
        "extra/krita_plugin.py",
        "extra/init_plugin.py",
        "extra/huifeng_extra.desktop",
    ],
    "photoshop": ["extra/photoshop.js", "photoshop/requirements.txt"],
    "sketchbook": [],
}
LABELS = [
    "Ink",
    "Sheen",
    "Diffusion",
    "Diffusion + sheen",
    "Bristles",
    "Bristles + sheen",
    "Bristles + diffusion",
    "All effects",
]


def samples():
    raw = subprocess.check_output(["node", str(EXTRA / "samples.cjs"), "--raw"])
    size = 320 * 320 * 4
    if len(raw) != size * 11 + 512 * 512:
        raise ValueError("Unexpected sample size")
    frames = [
        Image.frombytes("RGBA", (320, 320), raw[i * size : (i + 1) * size])
        for i in range(11)
    ]
    tip = np.frombuffer(raw[size * 11 :], np.uint8).reshape(512, 512) / 255.0
    return frames, tip


def gallery(frames):
    ink, accent, base = "#1E2625", "#9E3B29", "#F6F3EC"
    page = Image.new("RGB", (1320, 1176), base)
    d = ImageDraw.Draw(page)

    def title(pt, s, size, color=ink):
        d.text(pt, s, font=ImageFont.load_default(size=size), fill=color)

    title((38, 23), "HuiFeng   /   EXTRA", 36)
    title(
        (746, 35),
        "1    BRISTLES           2    DIFFUSION           3    SHEEN",
        18,
        accent,
    )
    for i, frame in enumerate(frames[:8]):
        x, y = 38 + 314 * (i % 4), 92 + 338 * (i // 4)
        d.line((x, y, x + 298, y), fill="#C7C3B8", width=2)
        title((x, y + 12), f"{i:03b}", 24, accent)
        title((x + 61, y + 16), LABELS[i], 19)
        tile = frame.resize((288, 288), Image.Resampling.LANCZOS)
        page.paste(tile, (x + 3, y + 41), tile)
    d.line((38, 783, 1280, 783), fill="#C7C3B8", width=2)
    title((38, 804), "111    /    Ink drying", 25, accent)
    for j, name in enumerate(["WET", "DAMP", "DRY"]):
        x = 38 + 421 * j
        tile = (
            frames[8 + j]
            .crop((74, 193, 306, 319))
            .resize((400, 217), Image.Resampling.LANCZOS)
        )
        page.paste(tile, (x, 854), tile)
        title((x, 1081), name, 20)
    title(
        (38, 1131),
        "Simulation with a synthetic pressure stroke    /    Wet frames shown above    /    Native preset appearance varies by app",
        17,
        "#58605E",
    )
    return page


def presets(frames, contact):
    """Bake approximate variants. No runtime code inside a native tip."""
    y, x = np.mgrid[-256:256, -256:256]
    rho = ((x - 0.085 * y) / 153) ** 2 + (y / 236) ** 2
    rng = np.random.default_rng(6923)
    grain = rng.uniform(0.72, 1.18, rho.shape)
    run = np.asarray(footprint("run", False)) / 255.0
    ku = np.asarray(footprint("ku", True)) / 255.0
    contact = cv2.resize(contact, (350, 512))
    tuft = np.zeros_like(rho)
    tuft[:, 81:431] = contact
    for i in range(8):
        if i & 4:
            tip = ku * (0.84 + 0.65 * tuft) + 0.12 * tuft
        else:
            tip = 0.78 * np.clip((1 - rho) * 6, 0, 1) + 0.36 * run
        if i & 2:
            # Diffuse the perimeter but retain the fine channels in the core.
            wet = cv2.GaussianBlur(tip, (0, 0), 10) * grain
            mix = np.clip((rho - 0.42) * 1.8, 0, 1)
            tip = (1 - 0.70 * mix) * tip + 0.88 * mix * wet
        if i & 1:
            # Reserve two fine lighter furrows along the stroke. A static brush
            # cannot change its specular response after it has touched paper.
            band = np.exp(-0.5 * ((y + 107) / 6.7) ** 2) + 0.72 * np.exp(
                -0.5 * ((y + 86) / 2.1) ** 2
            )
            tip *= np.clip(1 - band * 1.01, 0.018, 1) * (0.71 + 0.18 * grain)
        tip = Image.fromarray(np.uint8(255 * np.clip(tip, 0, 1)))
        icon = Image.new("RGBA", (320, 320), "#F7F4ED")
        icon.alpha_composite(frames[i])
        d = ImageDraw.Draw(icon)
        d.rounded_rectangle((163, 16, 305, 80), radius=7, fill="#923D2D")
        d.text(
            (182, 19), f"{i:03b}", font=ImageFont.load_default(size=50), fill="#FFFDF5"
        )
        yield f"HuiFeng EXTRA {i:03b}", tip, icon, 128, 4, bool(i & 4)


def pack(data):
    dest = io.BytesIO()
    with ZipFile(dest, "w") as z:
        for name, body in data.items():
            write_member(z, name, body)
    return dest.getvalue()


def plugin():
    # Krita 5.2 looks for an explicit ZIP directory entry before __init__.py.
    files = {
        "huifeng_extra/": b"",
        "huifeng_extra.desktop": (EXTRA / "huifeng_extra.desktop").read_bytes(),
        "huifeng_extra/__init__.py": (EXTRA / "init_plugin.py").read_bytes(),
    }
    for name in ["krita_plugin.py", "engine.js", "worker.cjs"]:
        files["huifeng_extra/" + name] = (EXTRA / name).read_bytes()
    return pack(files)


def scripts():
    src = (
        (EXTRA / "engine.js").read_text(encoding="utf8")
        + "\n"
        + (EXTRA / "photoshop.js").read_text(encoding="utf8")
    )
    result = {"HuiFeng-EXTRA.psjs": src.replace("/*OPTIONS*/", "").encode()}
    for i in range(8):
        opts = f"{{mode:{i},stages:true,hairs:192}}"
        result[f"Quick/HF-{i:03b}.psjs"] = src.replace("/*OPTIONS*/", opts).encode()
    return result


def variant(brushes, control):
    """Preserve the base Krita bundle. Mark optional presets in small icon views."""
    for i, (name, tip, icon, diam, spacing, dry) in enumerate(brushes):
        marked = icon.copy()
        if control != "Path":
            draw = ImageDraw.Draw(marked)
            draw.rounded_rectangle(
                (15, 16, 78, 80),
                radius=7,
                fill="#225B56" if control == "Tilt" else "#364A79",
            )
            draw.text(
                (27, 19), control[0], font=ImageFont.load_default(size=50), fill="white"
            )
        yield f"HuiFeng EXTRA {control} {i:03b}", tip, marked, diam, spacing, dry


def build(target, out, brushes):
    folder = out / "native"
    folder.mkdir(parents=True, exist_ok=True)
    binaries = {"README.md": (EXTRA / "README.md").read_bytes()}
    exporter = import_module(target + ".export")
    for control in ["Path"] if target == "sketchbook" else ["Path", "Tilt", "Roll"]:
        base = control == "Path" and target != "photoshop"
        title = "HuiFeng EXTRA" if base else "HuiFeng EXTRA " + control
        name = title.replace(" ", "-") + "." + TARGETS[target]
        kwargs = {"first_id": 15780} if target == "sketchbook" else {"control": control}
        if target == "krita":
            kwargs["description"] = title + " 000-111"
        exporter.export(
            folder,
            presets=brushes if base else variant(brushes, control),
            title=title,
            file=name,
            **kwargs,
        )
        binaries[name] = (folder / name).read_bytes()
    if target == "krita":
        binaries["HuiFeng-EXTRA-Krita-Plugin.zip"] = plugin()
    elif target == "photoshop":
        binaries.update(scripts())
    members = BASE + FILES[target] + [target + "/__init__.py", target + "/export.py"]
    source = {key: (ROOT / key).read_bytes() for key in members}
    prefix = "HuiFeng-EXTRA-" + HOSTS[target]
    return {
        f"{prefix}-{VERSION}.zip": pack(binaries),
        f"{prefix}-Source-{VERSION}.zip": pack(source),
    }


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument("target", choices=[*TARGETS, "all"], default="all", nargs="?")
    p.add_argument("--out", type=Path, default=ROOT / "dist" / "extra")
    p.add_argument(
        "--gallery", action="store_true", help="Regenerate extra/preview.png"
    )
    args = p.parse_args()
    frames, contact = samples()
    if args.gallery:
        gallery(frames).save(EXTRA / "preview.png")
    brushes = list(presets(frames, contact))
    if len({b[1].tobytes() for b in brushes}) != 8:
        raise ValueError("Duplicate brush tips")
    sums = []
    for target in TARGETS if args.target == "all" else [args.target]:
        for name, data in build(target, args.out, brushes).items():
            (args.out / name).write_bytes(data)
            sums.append(f"{sha256(data).hexdigest()}  {name}\n")
            print(sums[-1], end="")
    (args.out / "SHA256SUMS.txt").write_bytes("".join(sums).encode())


if __name__ == "__main__":
    main()
