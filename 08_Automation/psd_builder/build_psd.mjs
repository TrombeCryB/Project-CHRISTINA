import fs from 'node:fs';
import path from 'node:path';
import { writePsdBuffer } from 'ag-psd';
import { PNG } from 'pngjs';

function readPng(filePath) {
  const buf = fs.readFileSync(filePath);
  const png = PNG.sync.read(buf);
  return {
    width: png.width,
    height: png.height,
    data: new Uint8ClampedArray(png.data.buffer, png.data.byteOffset, png.data.byteLength),
  };
}

function resizeNearestOrBilinear(src, dstW, dstH) {
  if (src.width === dstW && src.height === dstH) return src;
  const out = new Uint8ClampedArray(dstW * dstH * 4);
  const sx = src.width / dstW;
  const sy = src.height / dstH;
  for (let y = 0; y < dstH; y++) {
    const fy = (y + 0.5) * sy - 0.5;
    const y0 = Math.max(0, Math.min(src.height - 1, Math.floor(fy)));
    const y1 = Math.max(0, Math.min(src.height - 1, y0 + 1));
    const wy = Math.max(0, Math.min(1, fy - y0));
    for (let x = 0; x < dstW; x++) {
      const fx = (x + 0.5) * sx - 0.5;
      const x0 = Math.max(0, Math.min(src.width - 1, Math.floor(fx)));
      const x1 = Math.max(0, Math.min(src.width - 1, x0 + 1));
      const wx = Math.max(0, Math.min(1, fx - x0));
      const i00 = (y0 * src.width + x0) * 4;
      const i10 = (y0 * src.width + x1) * 4;
      const i01 = (y1 * src.width + x0) * 4;
      const i11 = (y1 * src.width + x1) * 4;
      const w00 = (1 - wx) * (1 - wy);
      const w10 = wx * (1 - wy);
      const w01 = (1 - wx) * wy;
      const w11 = wx * wy;
      const a = src.data[i00 + 3] * w00 + src.data[i10 + 3] * w10 + src.data[i01 + 3] * w01 + src.data[i11 + 3] * w11;
      const di = (y * dstW + x) * 4;
      if (a > 0.5) {
        for (let c = 0; c < 3; c++) {
          const p =
            src.data[i00 + c] * src.data[i00 + 3] * w00 +
            src.data[i10 + c] * src.data[i10 + 3] * w10 +
            src.data[i01 + c] * src.data[i01 + 3] * w01 +
            src.data[i11 + c] * src.data[i11 + 3] * w11;
          out[di + c] = Math.max(0, Math.min(255, Math.round(p / a)));
        }
        out[di + 3] = Math.max(0, Math.min(255, Math.round(a)));
      }
    }
  }
  return { width: dstW, height: dstH, data: out };
}

function cropNonEmpty(img) {
  let minX = img.width, minY = img.height, maxX = -1, maxY = -1;
  for (let y = 0; y < img.height; y++) {
    for (let x = 0; x < img.width; x++) {
      if (img.data[(y * img.width + x) * 4 + 3] > 0) {
        if (x < minX) minX = x;
        if (y < minY) minY = y;
        if (x > maxX) maxX = x;
        if (y > maxY) maxY = y;
      }
    }
  }
  if (maxX < minX) {
    return { dx: 0, dy: 0, width: 1, height: 1, data: new Uint8ClampedArray(4) };
  }
  const w = maxX - minX + 1;
  const h = maxY - minY + 1;
  const out = new Uint8ClampedArray(w * h * 4);
  for (let y = 0; y < h; y++) {
    const srcOff = ((y + minY) * img.width + minX) * 4;
    out.set(img.data.subarray(srcOff, srcOff + w * 4), y * w * 4);
  }
  return { dx: minX, dy: minY, width: w, height: h, data: out };
}

function compositeOver(dst, dstW, dstH, layerImg, left, top, opacity = 1, blendMode = 'normal') {
  for (let y = 0; y < layerImg.height; y++) {
    const dy = top + y;
    if (dy < 0 || dy >= dstH) continue;
    for (let x = 0; x < layerImg.width; x++) {
      const dx = left + x;
      if (dx < 0 || dx >= dstW) continue;
      const si = (y * layerImg.width + x) * 4;
      const sa = (layerImg.data[si + 3] / 255) * opacity;
      if (sa <= 0) continue;
      const di = (dy * dstW + dx) * 4;
      const da = dst[di + 3] / 255;
      const outA = sa + da * (1 - sa);
      if (outA <= 0) continue;
      for (let c = 0; c < 3; c++) {
        let sc = layerImg.data[si + c] / 255;
        const dc = dst[di + c] / 255;
        if (blendMode === 'multiply' && da > 0) {
          sc = sc * dc;
        }
        const outC = (sc * sa + dc * da * (1 - sa)) / outA;
        dst[di + c] = Math.max(0, Math.min(255, Math.round(outC * 255)));
      }
      dst[di + 3] = Math.max(0, Math.min(255, Math.round(outA * 255)));
    }
  }
}

function buildPsdFromManifest(manifestPath, outputPsdPath) {
  const manifestDir = path.dirname(manifestPath);
  const manifest = JSON.parse(fs.readFileSync(manifestPath, 'utf-8'));
  const canvasW = manifest.canvas.width;
  const canvasH = manifest.canvas.height;

  // Build hierarchical folder tree in bottom-to-top order (ag-psd children array is bottom-to-top!)
  const rootChildren = [];
  const groupMap = new Map();

  function getOrCreateGroup(groupPath) {
    if (!groupPath) return rootChildren;
    if (groupMap.has(groupPath)) return groupMap.get(groupPath).children;
    const parts = groupPath.split('/');
    const parentPath = parts.slice(0, -1).join('/');
    const parentChildren = getOrCreateGroup(parentPath);
    const groupNode = {
      name: parts[parts.length - 1],
      opened: true,
      children: [],
    };
    parentChildren.push(groupNode);
    groupMap.set(groupPath, groupNode);
    return groupNode.children;
  }

  const compositeData = new Uint8ClampedArray(canvasW * canvasH * 4);
  let layerCount = 0;

  for (const layer of manifest.layers) {
    if (layer.reference) continue; // Keep reference layers out of Cubism-ready PSD
    const imgPath = path.resolve(manifestDir, layer.image.path);
    const raw = readPng(imgPath);
    const targetW = Math.max(1, Math.round(layer.rect.width));
    const targetH = Math.max(1, Math.round(layer.rect.height));
    const left = Math.round(layer.rect.left);
    const top = Math.round(layer.rect.top);
    const scaled = resizeNearestOrBilinear(raw, targetW, targetH);
    const cropped = cropNonEmpty(scaled);
    const finalLeft = left + cropped.dx;
    const finalTop = top + cropped.dy;
    const opacity = layer.opacity ?? 1.0;
    const isToggle = layer.variant && layer.variant.type === 'toggle';
    const visible = !isToggle && layer.visible !== false;
    const blendMode = layer.blendMode || 'normal';

    const targetList = getOrCreateGroup(layer.group || '');
    targetList.push({
      name: layer.name,
      left: finalLeft,
      top: finalTop,
      right: finalLeft + cropped.width,
      bottom: finalTop + cropped.height,
      opacity,
      hidden: !visible,
      blendMode,
      imageData: {
        width: cropped.width,
        height: cropped.height,
        data: cropped.data,
      },
    });
    layerCount++;

    if (visible) {
      compositeOver(compositeData, canvasW, canvasH, cropped, finalLeft, finalTop, opacity, blendMode);
    }
  }

  const psd = {
    width: canvasW,
    height: canvasH,
    channels: 4,
    bitsPerChannel: 8,
    colorMode: 3, // RGB
    imageData: {
      width: canvasW,
      height: canvasH,
      data: compositeData,
    },
    children: rootChildren,
  };

  fs.mkdirSync(path.dirname(outputPsdPath), { recursive: true });
  const buffer = writePsdBuffer(psd, { generateThumbnail: false });
  fs.writeFileSync(outputPsdPath, buffer);
  console.log(`WROTE_PSD ${outputPsdPath} (${canvasW}x${canvasH}, ${layerCount} layers, ${(buffer.length / 1024 / 1024).toFixed(2)} MB)`);
}

const [, , manifestPath, outputPsdPath] = process.argv;
if (!manifestPath || !outputPsdPath) {
  console.error('Usage: node build_psd.mjs <layout.json> <output.psd>');
  process.exit(1);
}
buildPsdFromManifest(manifestPath, outputPsdPath);
