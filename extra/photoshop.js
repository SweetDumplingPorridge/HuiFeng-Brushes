// Appended to engine.js by build_extra.py. Standalone .psjs files run in a UXP
// script execution context, which is already modal.
const { app, imaging, constants } = require("photoshop");

async function chooseMode() {
  const dialog = document.createElement("dialog");
  dialog.style.width = "390px";
  dialog.style.padding = "24px";
  dialog.innerHTML =
    '<sp-heading size="M">回锋　EXTRA</sp-heading>' +
    "<sp-body>选用透明底的深色笔迹图层。结果将写入新图层。</sp-body>" +
    '<sp-checkbox id="h" checked>逐毫重建　根据墨迹估算走向</sp-checkbox>' +
    '<sp-checkbox id="d" checked>宣纸扩散　水与游离墨迁移</sp-checkbox>' +
    '<sp-checkbox id="l" checked>干湿反光　按水膜表面计算</sp-checkbox>' +
    '<hr/><sp-checkbox id="s" checked>保留初落、半干、干透三个阶段</sp-checkbox>' +
    '<sp-checkbox id="f">精细笔毫　384 根，计算较慢</sp-checkbox>' +
    '<footer><sp-button id="cancel" variant="secondary">取消</sp-button>' +
    '<sp-button id="ok" variant="cta">生成墨层</sp-button></footer>';
  document.body.appendChild(dialog);
  let settings;
  const get = (id) => dialog.querySelector("#" + id);
  for (const id of ["h", "d", "l", "s", "f"]) {
    get(id).style.display = "flex";
    get(id).style.margin = "8px 0";
    get(id).checked = id !== "f";
  }
  get("cancel").addEventListener("click", () => dialog.close());
  get("ok").addEventListener("click", () => {
    settings = {
      mode: (get("h").checked ? 4 : 0) + (get("d").checked ? 2 : 0) + (get("l").checked ? 1 : 0),
      stages: get("s").checked,
      hairs: get("f").checked ? 384 : 192,
    };
    dialog.close();
  });
  try {
    await dialog.showModal();
  } finally {
    dialog.remove();
  }
  return settings;
}

async function runPaper(settings) {
  if (!app.documents.length) throw Error("请先打开 RGB 文档。");
  const doc = app.activeDocument;
  const src = doc.activeLayers[0];
  if (
    !src ||
    doc.activeLayers.length !== 1 ||
    src.isBackgroundLayer ||
    src.kind !== constants.LayerKind.NORMAL ||
    !src.visible
  )
    throw Error("请只选中一个可见的普通像素图层，使用透明底的深色笔迹。");
  if (doc.mode !== constants.DocumentMode.RGB) throw Error("请使用 RGB 文档。");
  settings = settings || (await chooseMode());
  if (!settings) return;
  const b = src.boundsNoEffects;
  const left = Math.max(0, Math.floor(b.left) - 24),
    top = Math.max(0, Math.floor(b.top) - 24);
  const right = Math.min(doc.width, Math.ceil(b.right) + 24);
  const bottom = Math.min(doc.height, Math.ceil(b.bottom) + 24);
  const w = right - left,
    h = bottom - top;
  if (w <= 0 || h <= 0 || w * h > 16777216) throw Error("墨迹区域为空或超过 1600 万像素。请分层处理。");
  const snap = await imaging.getPixels({
    documentID: doc.id,
    layerID: src.id,
    sourceBounds: { left, top, right, bottom },
    colorSpace: "RGB",
    componentSize: 8,
    applyAlpha: false,
  });
  let sheet;
  try {
    const image = snap.imageData;
    const bytes = await image.getData({ chunky: true });
    const bounds = snap.sourceBounds;
    sheet = HuiFeng.raster(
      bytes,
      image.width,
      image.height,
      image.components,
      w,
      h,
      bounds.left - left,
      bounds.top - top,
      settings.mode,
      settings,
    );
  } finally {
    snap.imageData.dispose();
  }
  const code = ("000" + settings.mode.toString(2)).slice(-3);
  const frames =
    settings.mode & 3
      ? settings.stages
        ? [
            [5, "Wet"],
            [23, "Damp"],
            [65, "Dry"],
          ]
        : [[10, "Ink"]]
      : [[0, "Ink"]];
  const context = require("uxp").script.executionContext;
  const history = await context.hostControl.suspendHistory({
    documentID: doc.id,
    name: "HuiFeng EXTRA " + code,
  });
  let done = false,
    first;
  try {
    for (let i = 0; i < frames.length; i++) {
      const frame = frames[i];
      const px = sheet.advance(frame[0]).render();
      const buf = await imaging.createImageDataFromBuffer(px, {
        width: w,
        height: h,
        components: 4,
        chunky: true,
        colorSpace: "RGB",
        colorProfile: "sRGB IEC61966-2.1",
      });
      try {
        const layer = await doc.createLayer({ name: "HF " + code + " - " + frame[1] });
        if (i === 0) first = layer.id;
        await imaging.putPixels({
          documentID: doc.id,
          layerID: layer.id,
          imageData: buf,
          replace: true,
          targetBounds: { left, top },
          commandName: "HuiFeng " + frame[1],
        });
        layer.visible = i === 0;
      } finally {
        buf.dispose();
      }
    }
    await require("photoshop").action.batchPlay(
      [
        {
          _obj: "select",
          _target: [{ _ref: "layer", _id: first }],
          makeVisible: false,
        },
      ],
      {},
    );
    src.visible = false;
    done = true;
  } finally {
    await context.hostControl.resumeHistory(history, done);
  }
}
try {
  await runPaper(/*OPTIONS*/);
} catch (error) {
  await app.showAlert("HuiFeng EXTRA\n" + String(error));
}
