import { useEffect, useRef, useState, type KeyboardEvent, type PointerEvent } from 'react';

import { Sheet } from '../components';
import { t } from '../i18n';
import { CENTERED, FRAME, MAX_ZOOM, cropImage, cropRegion, type Framing } from '../image';

const STEP = 0.05;

/** Frames a picture of an own exercise: one frame for the card, its centre is the list thumbnail. */
export function CropSheet(props: {
  source: Blob;
  onDone: (picture: Blob) => void;
  onClose: () => void;
}) {
  const [url, setUrl] = useState<string>();
  const [size, setSize] = useState<{ width: number; height: number }>();
  const [framing, setFraming] = useState<Framing>(CENTERED);
  const [saving, setSaving] = useState(false);
  const [failed, setFailed] = useState(false);
  const drag = useRef<{ x: number; y: number; framing: Framing }>(undefined);
  const frame = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const objectUrl = URL.createObjectURL(props.source);
    const image = new Image();
    image.onload = () => {
      setUrl(objectUrl);
      setSize({ width: image.naturalWidth, height: image.naturalHeight });
    };
    image.src = objectUrl;
    return () => URL.revokeObjectURL(objectUrl);
  }, [props.source]);

  const move = (dx: number, dy: number, from: Framing) => {
    if (!size) return;
    const { sw, sh } = cropRegion(size.width, size.height, from);
    const box = frame.current?.getBoundingClientRect();
    if (!box) return;
    // A drag by the whole frame width moves the picture by the width of the visible part.
    setFraming({
      ...from,
      cx: Math.min(1, Math.max(0, from.cx - (dx / box.width) * (sw / size.width))),
      cy: Math.min(1, Math.max(0, from.cy - (dy / box.height) * (sh / size.height))),
    });
  };

  const onPointerDown = (event: PointerEvent<HTMLDivElement>) => {
    event.currentTarget.setPointerCapture(event.pointerId);
    drag.current = { x: event.clientX, y: event.clientY, framing };
  };
  const onPointerMove = (event: PointerEvent<HTMLDivElement>) => {
    const start = drag.current;
    if (start) move(event.clientX - start.x, event.clientY - start.y, start.framing);
  };
  const onKeyDown = (event: KeyboardEvent<HTMLDivElement>) => {
    const arrows: Record<string, [number, number]> = {
      ArrowLeft: [-1, 0],
      ArrowRight: [1, 0],
      ArrowUp: [0, -1],
      ArrowDown: [0, 1],
    };
    const arrow = arrows[event.key];
    if (!arrow || !size) return;
    event.preventDefault();
    const box = frame.current?.getBoundingClientRect();
    if (box) move(arrow[0] * box.width * STEP, arrow[1] * box.height * STEP, framing);
  };

  const done = async () => {
    setSaving(true);
    setFailed(false);
    try {
      props.onDone(await cropImage(props.source, framing));
    } catch {
      setFailed(true);
      setSaving(false);
    }
  };

  // Where the visible part sits inside the frame, in shares of the frame.
  const region = size ? cropRegion(size.width, size.height, framing) : undefined;
  const picture =
    size && region
      ? {
          width: `${(size.width / region.sw) * 100}%`,
          left: `${-(region.sx / region.sw) * 100}%`,
          top: `${-(region.sy / region.sh) * 100}%`,
        }
      : undefined;

  return (
    <Sheet title={t('crop.title')} onClose={props.onClose}>
      <p className="hint">{t('crop.hint')}</p>
      <div
        ref={frame}
        className="crop-frame"
        style={{ aspectRatio: `${FRAME.width} / ${FRAME.height}` }}
        role="group"
        tabIndex={0}
        aria-label={t('crop.frame')}
        onPointerDown={onPointerDown}
        onPointerMove={onPointerMove}
        onPointerUp={() => (drag.current = undefined)}
        onPointerCancel={() => (drag.current = undefined)}
        onKeyDown={onKeyDown}
      >
        {url && picture && <img src={url} alt="" draggable={false} style={picture} />}
        <span className="crop-thumb" aria-hidden="true">
          {t('crop.thumb')}
        </span>
      </div>
      <label className="crop-zoom">
        <span>{t('crop.zoom')}</span>
        <input
          type="range"
          min={1}
          max={MAX_ZOOM}
          step={0.05}
          value={framing.zoom}
          onChange={(event) => setFraming({ ...framing, zoom: Number(event.target.value) })}
        />
      </label>
      {failed && <p className="error">{t('notSaved')}</p>}
      <button type="button" disabled={!size || saving} onClick={() => void done()}>
        {t('crop.done')}
      </button>
    </Sheet>
  );
}
