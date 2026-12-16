import { t } from '../i18n';
import { SOURCES } from './sources';
import { SourceItem } from './SourceItem';

export function SourcesScreen() {
  return (
    <>
      <h1>{t('knowledge.sourcesTitle')}</h1>
      <p className="hint">{t('knowledge.sourcesIntro')}</p>
      <ul className="know-sources">
        {SOURCES.map((source) => (
          <SourceItem key={source.id} source={source} />
        ))}
      </ul>
    </>
  );
}
