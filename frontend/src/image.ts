/** The longest side of a picture of an own exercise: enough for a phone, small to store. */
export const IMAGE_SIDE = 800;
const QUALITY = 0.8;

/** The size to draw a picture at: never bigger than the original, the long side at most `side`. */
export function fitSize(width: number, height: number, side = IMAGE_SIDE) {
  const scale = Math.min(1, side / Math.max(width, height));
  return {
    width: Math.max(1, Math.round(width * scale)),
    height: Math.max(1, Math.round(height * scale)),
  };
}

/** Makes a chosen photo small on the device, so a phone camera shot is not sent whole. */
export async function compressImage(file: Blob): Promise<Blob> {
  const bitmap = await createImageBitmap(file, { imageOrientation: 'from-image' });
  const { width, height } = fitSize(bitmap.width, bitmap.height);
  const canvas = document.createElement('canvas');
  canvas.width = width;
  canvas.height = height;
  const context = canvas.getContext('2d');
  if (!context) throw new Error('no canvas');
  context.drawImage(bitmap, 0, 0, width, height);
  bitmap.close();
  return new Promise((resolve, reject) =>
    canvas.toBlob(
      (blob) => (blob ? resolve(blob) : reject(new Error('no image'))),
      'image/jpeg',
      QUALITY,
    ),
  );
}
