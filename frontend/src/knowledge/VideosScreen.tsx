import { getLanguage, t } from '../i18n';
import { VIDEOS } from './videos';

export function VideosScreen() {
  return (
    <>
      <h1>{t('knowledge.videosTitle')}</h1>
      <p className="hint">{t('knowledge.videosIntro')}</p>
      <ul className="know-sources">
        {VIDEOS.map((video) => (
          <li key={video.id} className="know-source">
            <a href={video.url} target="_blank" rel="noreferrer">
              {video.title}
            </a>
            <p>{video.says[getLanguage()]}</p>
            <div className="know-source-meta">
              <small>
                {video.channel} · {t('knowledge.videoWatch')}
              </small>
            </div>
          </li>
        ))}
      </ul>
    </>
  );
}
