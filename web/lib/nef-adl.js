// The in-camera Active D-Lighting of a NEF: MakerNote tag 0x0022 (Nikon type 3 MakerNote: "Nikon\0" + version, then a
// TIFF header its offsets are relative to). Python twin: sweep.camera_adl. Camera codes: 0 Off, 1 Low, 3 Normal,
// 5 High, 7 Extra High, 65535 Auto (spec/np3-format.md "What is in a NEF").

/** NX's sidecar level for a camera code (sweep.ADL_LEVELS): 1 Off, 2 Low, 3 Normal, 4 High, 7 Extra high; null for
 *  Auto or an unknown code (the camera picked a level per shot: not known from the tag). */
export function adlLevelOfCamera(code) {
  return { 0: 1, 1: 2, 3: 3, 5: 4, 7: 7 }[code] ?? null;
}

/** The camera code from the first bytes of a NEF (an ArrayBuffer of at least the IFD0 / Exif / MakerNote area; 4 MB
 *  is plenty), or null when it is not a NEF with the tag (a DNG, a broken file). */
export function cameraAdl(buf) {
  try {
    const dv = new DataView(buf);
    const le0 = dv.getUint16(0) === 0x4949;
    const u16 = (o, le) => dv.getUint16(o, le), u32 = (o, le) => dv.getUint32(o, le);
    const ifd = (off, le, base = 0) => {
      const n = u16(base + off, le), out = new Map();
      for (let i = 0; i < n; i++) {
        const p = base + off + 2 + 12 * i;
        out.set(u16(p, le), p + 8);           // the value / offset field
      }
      return out;
    };
    const i0 = ifd(u32(4, le0), le0);
    if (!i0.has(0x8769)) return null;
    const ex = ifd(u32(i0.get(0x8769), le0), le0);
    if (!ex.has(0x927c)) return null;
    const mn = u32(ex.get(0x927c), le0);
    if (String.fromCharCode(...new Uint8Array(buf, mn, 5)) !== "Nikon") return null;
    const base = mn + 10, le = dv.getUint16(base) === 0x4949;
    const im = ifd(u32(base + 4, le), le, base);
    return im.has(0x22) ? u16(im.get(0x22), le) : null;
  } catch {
    return null;
  }
}

/** The camera code of a File (reads its first 4 MB). */
export async function cameraAdlOfFile(file) {
  try { return cameraAdl(await file.slice(0, 4 << 20).arrayBuffer()); } catch { return null; }
}
