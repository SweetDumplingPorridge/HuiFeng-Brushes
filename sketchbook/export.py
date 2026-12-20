import copy
import xml.etree.ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile

from PIL import Image

from huifeng import brushes, encode, md, write_member


def sk(group, skfiles, name, tip, icon, diam, sp, dry, cid):
    uid = md(tip.tobytes()).upper() + ".tif"
    iid = md(icon.tobytes()).upper()
    rgba = Image.new("RGBA", tip.size, (0, 0, 0, 0))
    rgba.putalpha(tip)
    skfiles[uid] = encode(rgba, "TIFF", compression="raw")
    for suffix, sz in [("", 40), ("@2x", 80)]:
        skfiles[iid + suffix + ".png"] = encode(
            icon.resize((sz, sz), Image.Resampling.LANCZOS)
        )
    cid = str(cid)
    b = ET.SubElement(group, "brush", name="Custom " + cid)
    ET.SubElement(
        b,
        "strokeParameters",
        spacingBias=str(sp / 100),
        spacingNoise="0.000000",
        opacityJitter="0.000000",
        strokeOpacityJitter="0.000000",
        radiusJitter="0.000000",
        rotationJitter="0.000000",
        useMarkerBlend="false",
        useStrokeTimer="false",
        rotateToStroke="true",
        tiltType="0",
        scaleSaturation="false",
        profile="sharp",
        hardness="1.000000",
        stampBlendStyle="normal",
        subImageOpacity="1.000000",
        strokeBlendMode="StrokeBlendNormal",
        autoCleanStrokeTip="false",
        tiltFactor="1.000000",
        minStrokeOpacity="0.92",
        maxStrokeOpacity="1.000000",
    )
    ET.SubElement(
        b,
        "brushParameters",
        minRadius="0.65",
        maxRadius=str(diam / 2),
        minOpacity="0.46" if dry else "0.62",
        maxOpacity="0.84" if dry else "1.0",
        squish="1.0",
        angle="0.0",
        smear="false",
        wetness="0.01",
        strength="0",
        blending="0",
        dilution="0",
    )
    ET.SubElement(b, "mediaType", value="custom", cmdId=cid)
    ET.SubElement(
        b,
        "personalized",
        name=name,
        icon=iid,
        iconType="custom",
        useTextureIcon="false",
    )
    ET.SubElement(
        b,
        "customBrush",
        type="shape",
        textureImageType="texture",
        name=uid,
        hardnessEdge="true",
    )
    ET.SubElement(
        b,
        "paperTexture",
        paperTextureEnabled="false",
        paperTextureScale="1.0",
        paperTextureEachTip="true",
        paperTextureInvert="false",
        paperTextureDepthMin="1",
        paperTextureDepthMax="1",
        paperTextureOffsetJitter="false",
        paperTextureBrightness="0",
        paperTextureContrast="0",
    )
    default = ET.Element("default")
    default.extend(copy.deepcopy(list(b)))
    b.append(default)


def export(
    out, presets=None, title="MoJing HuiFeng", file="HuiFeng.skbrushes", first_id=14372
):
    skfiles = {}
    root = ET.Element("brushPresets", version="2.0")
    group = ET.SubElement(
        root,
        "group",
        name="Set 08",
        displayName=title,
        collapsed="false",
        maxCount="18",
    )
    for idx, (name, tip, icon, diam, sp, dry) in enumerate(
        brushes() if presets is None else presets
    ):
        sk(group, skfiles, name, tip, icon, diam, sp, dry, first_id + idx)
    ET.indent(root)
    with ZipFile(out / file, "w", ZIP_DEFLATED) as z:
        write_member(
            z,
            title + ".xml",
            ET.tostring(root, encoding="utf-8", xml_declaration=True),
        )
        for k, b in skfiles.items():
            write_member(z, k, b)
