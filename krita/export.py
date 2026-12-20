import xml.etree.ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile

import numpy as np
from PIL import Image, PngImagePlugin

from huifeng import brushes, encode, md, write_member


def make_kpp(name, icon, fn, diam, sp, dry, control="Path"):
    # Krita stores Tilt Direction under its historical name, ascension.
    rotation = {
        "Path": 'id="drawingangle" lockedAngleMode="0" angleOffset="0" fanCornersEnabled="1" fanCornersStep="20"',
        "Tilt": 'id="ascension"',
        "Roll": 'id="rotation"',
    }[control]
    angle = "1.570796326794897" if control == "Tilt" else "0"
    root = ET.Element("Preset", name=name, paintopid="paintbrush")
    params = {
        "CompositeOp": "normal",
        "PaintOpAction": 1,
        "ColorSource/Type": "plain",
        "PressureSize": "true",
        "PressureRotation": "true",
        "PressureRatio": "false",
        "PressureScatter": "false",
        "PressureSpacing": "false",
        "Spacing/Isotropic": "true",
        "requiredBrushFile": fn,
        "requiredBrushFilesList": fn,
        "brush_definition": f'<Brush scale="{diam / 512}" type="png_brush" useAutoSpacing="0" autoSpacingCoeff="1" angle="{angle}" spacing="{sp / 100}" BrushVersion="2" filename="{fn}" />',
    }
    for k in ["Rotation", "Size", "Flow", "Opacity"]:
        sensor = rotation if k == "Rotation" else 'id="pressure"'
        curve = {
            "Size": "0,0.012;0.14,0.11;0.4,0.45;0.76,0.85;1,1;",
            "Flow": "0,0.50;0.5,0.87;1,1;",
        }.get(k, "0,0;1,1;")
        params[k + "Sensor"] = (
            f"<!DOCTYPE params> <params {sensor}><curve>{curve}</curve></params>"
        )
        params[k + "Value"] = 0.83 if k == "Flow" and dry else 1
        params[k + "UseCurve"] = "false" if k == "Opacity" else "true"
        params[k + "UseSameCurve"] = "true"
        params[k + "curveMode"] = 0
    for k, v in params.items():
        ET.SubElement(
            root, "param", name=k, type="string" if type(v) == str else "internal"
        ).text = str(v)
    info = PngImagePlugin.PngInfo()
    info.add_text("preset", ET.tostring(root, encoding="unicode"), zip=True)
    info.add_text("version", "2.2")
    return encode(icon.resize((200, 200), Image.Resampling.LANCZOS), pnginfo=info)


def export(
    out,
    presets=None,
    title="MoJing HuiFeng",
    file="HuiFeng.bundle",
    description="HuiFeng 01 Run / 02 Ku",
    control="Path",
):
    kfiles = {}
    for idx, (name, tip, icon, diam, sp, dry) in enumerate(
        brushes() if presets is None else presets
    ):
        fn = name.replace(" ", "_") + ".png"
        kfiles["brushes/" + fn] = encode(Image.fromarray(255 - np.array(tip)))
        kfiles["paintoppresets/" + name.replace(" ", "_") + ".kpp"] = make_kpp(
            name, icon, fn, diam, sp, dry, control
        )
        if idx == 0:
            preview = encode(icon.resize((256, 256)))
    with ZipFile(out / file, "w", ZIP_DEFLATED) as z:
        mani = '<manifest:manifest xmlns:manifest="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0" manifest:version="1.2"><manifest:file-entry manifest:media-type="application/x-krita-resourcebundle" manifest:full-path="/"/>'
        for k, b in kfiles.items():
            write_member(z, k, b)
            mani += f'<manifest:file-entry manifest:media-type="{k.split("/")[0]}" manifest:full-path="{k}" manifest:md5sum="{md(b)}"/>'
        write_member(z, "META-INF/manifest.xml", mani + "</manifest:manifest>")
        write_member(
            z,
            "meta.xml",
            f"""<?xml version="1.0" encoding="UTF-8"?>
<meta:meta xmlns:meta="urn:oasis:names:tc:opendocument:xmlns:meta:1.0" xmlns:dc="http://purl.org/dc/elements/1.1/">
<meta:generator>HuiFeng</meta:generator><meta:bundle-version>1</meta:bundle-version>
<dc:author>MoJing</dc:author><dc:title>{title}</dc:title><dc:description>{description}</dc:description><meta:initial-creator>MoJing</meta:initial-creator><dc:creator>MoJing</dc:creator></meta:meta>""",
        )
        write_member(z, "preview.png", preview)
