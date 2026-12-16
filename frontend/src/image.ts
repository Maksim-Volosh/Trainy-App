const QUALITY = 0.8;

/** The frame of a picture of an own exercise: one size, like the animations; the list shows its centre. */
export const FRAME = { width: 800, height: 600 };
export const MAX_ZOOM = 4;

/** Which part of the photo is in the frame: the zoom and the centre as shares of the photo. */
export interface Framing {
  zoom: number;
  cx: number;
  cy: number;
}

export const CENTERED: Framing = { zoom: 1, cx: 0.5, cy: 0.5 };

/** The part of the photo (in its own pixels) that the frame shows; it never leaves the photo. */
export function cropRegion(width: number, height: number, framing: Framing) {
  const zoom = Math.min(MAX_ZOOM, Math.max(1, framing.zoom));
  const cover = Math.max(FRAME.width / width, FRAME.height / height);
  const sw = Math.min(width, FRAME.width / (cover * zoom));
  const sh = Math.min(height, FRAME.height / (cover * zoom));
  const clamp = (value: number, size: number, total: number) =>
    Math.min(total - size, Math.max(0, value - size / 2));
  return {
    sx: clamp(framing.cx * width, sw, width),
    sy: clamp(framing.cy * height, sh, height),
    sw,
    sh,
  };
}

/** Cuts the chosen part out of the photo at the size of the frame, as a small JPEG. */
export async function cropImage(file: Blob, framing: Framing): Promise<Blob> {
  const bitmap = await createImageBitmap(file, { imageOrientation: 'from-image' });
  const { sx, sy, sw, sh } = cropRegion(bitmap.width, bitmap.height, framing);
  const canvas = document.createElement('canvas');
  canvas.width = FRAME.width;
  canvas.height = FRAME.height;
  const context = canvas.getContext('2d');
  if (!context) throw new Error('no canvas');
  context.drawImage(bitmap, sx, sy, sw, sh, 0, 0, FRAME.width, FRAME.height);
  bitmap.close();
  return new Promise((resolve, reject) =>
    canvas.toBlob(
      (blob) => (blob ? resolve(blob) : reject(new Error('no image'))),
      'image/jpeg',
      QUALITY,
    ),
  );
}
