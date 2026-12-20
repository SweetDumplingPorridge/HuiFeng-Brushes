import struct
import uuid

from psd_tools.compression import compress
from psd_tools.constants import Compression
from psd_tools.psd.descriptor import (
    Bool,
    Descriptor,
    DescriptorBlock,
    Integer,
    List,
    String,
    Unit,
    UnitFloat,
)

from huifeng import brushes


def ident(s):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "mojing-huifeng-2026/" + s))


def desc(cid, **kw):
    return Descriptor(
        name="\0", classID=cid.encode(), items=[(k.encode(), v) for k, v in kw.items()]
    )


def string(v):
    return String(v + "\0")


def percent(v):
    return UnitFloat(unit=Unit.Percent, value=v)


def dyn(ctrl, minimum=0):
    a = desc("brVr", bVTy=Integer(ctrl), fStp=Integer(25), jitter=percent(0))
    a[b"Mnm "] = percent(minimum)
    return a


def block(key, b):
    return b"8BIM" + key + struct.pack(">I", len(b)) + pad(b)


def pad(b):
    return b + b"\0" * (-len(b) % 4)


# Action Manager control IDs, independent of the dropdown's display order.
ANGLE_CONTROLS = {"Path": 6, "Tilt": 3, "Roll": 8}


def ps(name, tip, diam, sp, dry, control="Path"):
    uid = ident(name)
    t = desc(
        "sampledBrush",
        Dmtr=UnitFloat(unit=Unit.Pixels, value=diam),
        Angl=UnitFloat(unit=Unit.Angle, value=0),
        Rndn=percent(100),
    )
    t[b"Nm  "] = string(name)
    t[b"Spcn"] = percent(sp)
    t[b"Intr"] = Bool(True)
    t[b"flipX"] = Bool(False)
    t[b"flipY"] = Bool(False)
    t[b"sampledData"] = string(uid)
    p = desc("brushPreset")
    p[b"Nm  "] = string(name)
    p[b"Brsh"] = t
    for key, v in {
        "useTipDynamics": Bool(True),
        "flipX": Bool(False),
        "flipY": Bool(False),
        "brushProjection": Bool(False),
        "minimumDiameter": percent(1),
        "minimumRoundness": percent(25),
        "tiltScale": percent(200),
        "szVr": dyn(2),
        "angleDynamics": dyn(ANGLE_CONTROLS[control]),
        "roundnessDynamics": dyn(0),
        "useScatter": Bool(False),
        "dualBrush": desc("dualBrush", useDualBrush=Bool(False)),
        "brushGroup": desc("brushGroup", useBrushGroup=Bool(False)),
        "useTexture": Bool(False),
        "usePaintDynamics": Bool(True),
        "prVr": dyn(2, 40 if dry else 58),
        "opVr": dyn(0),
        "wtVr": dyn(0),
        "mxVr": dyn(0),
        "useColorDynamics": Bool(False),
        "Wtdg": Bool(False),
        "Nose": Bool(False),
        "useBrushSize": Bool(True),
        "useBrushPose": Bool(False),
    }.items():
        p[key.encode()] = v
    p[b"Rpt "] = Bool(False)
    # ABR 6.2 virtual memory array with one active PackBits channel.
    rect = struct.pack(">4I", 0, 0, 512, 512)
    ch = (
        struct.pack(">I", 8)
        + rect
        + b"\0\x08\x01"
        + compress(tip.tobytes(), Compression.RLE, 512, 512, 8)
    )
    arr = (
        rect
        + struct.pack(">I", 56)
        + bytes(55 * 4)
        + struct.pack(">II", 1, len(ch))
        + ch
        + bytes(8)
    )
    blob = b"$" + uid.encode() + struct.pack(">HHII", 1, 0, 3, len(arr)) + arr
    return p, struct.pack(">I", len(blob)) + pad(blob)


def blockdesc(k, seq):
    b = DescriptorBlock(name="\0", classID=b"null")
    b[k] = List(seq)
    raw = b.tobytes(padding=1)
    # Photoshop uses a zero length for legacy four-character IDs.
    for key in b"mxVr bVTy wtVr prVr fStp szVr opVr brVr".split():
        raw = raw.replace(bytes([0, 0, 0, 4]) + key, bytes(4) + key)
    return raw


def export(
    out, presets=None, title="MoJing HuiFeng", file="HuiFeng.abr", control="Path"
):
    source = brushes() if presets is None else presets
    presets = []
    samples = b""
    for name, tip, icon, diam, sp, i in source:
        item, sample = ps(name, tip, diam, sp, i, control)
        presets.append(item)
        samples += sample
    gr = desc("Grup")
    gr[b"Nm  "] = string(title)
    hier = [gr] + [desc("preset") for p in presets] + [desc("groupEnd")]
    abr = (
        b"\0\x06\0\x02"
        + block(b"samp", samples)
        + block(b"patt", b"")
        + block(b"desc", blockdesc(b"Brsh", presets))
        + block(b"phry", blockdesc(b"hierarchy", hier))
    )
    (out / file).write_bytes(abr)
