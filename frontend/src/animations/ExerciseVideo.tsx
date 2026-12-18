import { useEffect, useState } from 'react';

// Exercise animation videos from tools/animation_videos, served by the web container at /exercise-videos.
let available: Promise<Set<string>> | null = null;

const loadAvailable = (): Promise<Set<string>> => {
  available ??= fetch('/exercise-videos/index.json')
    .then((r) => (r.ok ? (r.json() as Promise<string[]>) : []))
    .then((list) => new Set(list))
    .catch(() => new Set<string>());
  return available;
};

/** Whether an animation video exists for the slug. */
export function useHasVideo(slug: string | null): boolean {
  const [has, setHas] = useState(false);
  useEffect(() => {
    let alive = true;
    if (slug === null) return;
    void loadAvailable().then((set) => alive && setHas(set.has(slug)));
    return () => {
      alive = false;
    };
  }, [slug]);
  return slug !== null && has;
}

export function ExerciseVideo({ slug }: { slug: string }) {
  return (
    <div className="animation-frame">
      <video
        src={`/exercise-videos/${slug}.mp4`}
        autoPlay
        muted
        loop
        playsInline
        style={{ width: '100%', display: 'block', borderRadius: 'inherit' }}
      />
    </div>
  );
}

/** List thumbnail: a still frame of the video, else the exercise photo, else an empty square. */
export function Thumb({ slug, image }: { slug: string | null; image: string | null }) {
  const hasVideo = useHasVideo(slug);
  if (hasVideo && slug !== null) {
    return <img className="thumb" src={`/exercise-videos/${slug}.jpg`} alt="" loading="lazy" />;
  }
  return image ? (
    <img className="thumb" src={image} alt="" loading="lazy" />
  ) : (
    <span className="thumb" />
  );
}
