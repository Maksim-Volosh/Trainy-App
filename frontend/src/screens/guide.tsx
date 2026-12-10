/** What every screen, mark and word means: the first run tour and the "?" help. */
import { useState, type ReactNode } from 'react';

import { Cup, TabIcon } from '../components';
import { t, type TranslationKey } from '../i18n';

export type Topic = 'tabs' | 'today' | 'sets' | 'types' | 'rest' | 'hints' | 'records' | 'more';

function Legend({ rows }: { rows: [ReactNode, TranslationKey][] }) {
  return (
    <dl className="legend">
      {rows.map(([mark, text]) => (
        <div key={text}>
          <dt>{mark}</dt>
          <dd>{t(text)}</dd>
        </div>
      ))}
    </dl>
  );
}

const tabMark = (
  tab: 'today' | 'programs' | 'history' | 'list' | 'profile',
  label: TranslationKey,
) => (
  <span className="tab-mark">
    <TabIcon tab={tab} />
    {t(label)}
  </span>
);
const mark = (text: string) => <span className="mark">{text}</span>;
const badge = (key: TranslationKey) => <span className="badges">{<em>{t(key)}</em>}</span>;

/** A picture of the row a set is recorded with. */
function SampleRow() {
  return (
    <div className="set-grid" aria-hidden="true">
      <span className="set-type">1</span>
      <span className="stepper sample">
        <b>−</b>
        <span>50</span>
        <b>+</b>
      </span>
      <span className="stepper sample">
        <b>−</b>
        <span>10</span>
        <b>+</b>
      </span>
      <span className="mark check">✓</span>
    </div>
  );
}

const SECTIONS: Record<Topic, { title: TranslationKey; body: () => ReactNode }> = {
  tabs: {
    title: 'guide.tabs',
    body: () => (
      <>
        <p>{t('guide.tabs.intro')}</p>
        <Legend
          rows={[
            [tabMark('today', 'tab.today'), 'guide.tabs.today'],
            [tabMark('programs', 'tab.programs'), 'guide.tabs.programs'],
            [tabMark('history', 'tab.history'), 'guide.tabs.history'],
            [tabMark('list', 'tab.exercises'), 'guide.tabs.exercises'],
            [tabMark('profile', 'tab.profile'), 'guide.tabs.profile'],
          ]}
        />
      </>
    ),
  },
  today: {
    title: 'guide.today',
    body: () => (
      <>
        <p className="card">
          <strong>{t('guide.today.target')}</strong>
        </p>
        <p>{t('guide.today.targetText')}</p>
        <Legend
          rows={[
            [badge('badge.record'), 'guide.today.record'],
            [badge('badge.break'), 'guide.today.break'],
            [badge('badge.plateau'), 'guide.today.plateau'],
          ]}
        />
        <p>{t('guide.today.buttons')}</p>
        <p>{t('guide.today.bars')}</p>
      </>
    ),
  },
  sets: {
    title: 'guide.sets',
    body: () => (
      <>
        <p>{t('guide.sets.sample')}</p>
        <SampleRow />
        <Legend
          rows={[
            [mark('1'), 'guide.sets.number'],
            [mark('50'), 'guide.sets.weight'],
            [mark('10'), 'guide.sets.reps'],
            [<span className="mark check">✓</span>, 'guide.sets.check'],
          ]}
        />
        <p>{t('guide.sets.edit')}</p>
        <p>{t('guide.sets.menu')}</p>
        <p>{t('guide.sets.finish')}</p>
      </>
    ),
  },
  types: {
    title: 'guide.types',
    body: () => (
      <>
        <Legend
          rows={[
            [mark('1'), 'guide.types.work'],
            [mark('Р'), 'guide.types.warmup'],
            [mark('Д'), 'guide.types.drop'],
            [mark('О'), 'guide.types.failure'],
          ]}
        />
        <div className="chips" aria-hidden="true">
          {['0', '1', '2', '3', '4+'].map((value) => (
            <span key={value} className="mark">
              {value}
            </span>
          ))}
        </div>
        <p>{t('guide.types.reserve')}</p>
      </>
    ),
  },
  rest: {
    title: 'guide.rest',
    body: () => (
      <>
        <div className="chips" aria-hidden="true">
          {mark(t('rest.minus'))}
          <strong className="sample-time">1:30</strong>
          {mark(t('rest.plus'))}
          {mark(t('rest.skip'))}
        </div>
        <p>{t('guide.rest.timer')}</p>
        <p>{t('guide.rest.message')}</p>
      </>
    ),
  },
  hints: {
    title: 'guide.hints',
    body: () => (
      <>
        {(['up', 'hold', 'down', 'break'] as const).map((id) => (
          <p key={id}>{t(`guide.hints.${id}`)}</p>
        ))}
        <p>{t('guide.hints.why')}</p>
        <p>{t('guide.hints.schemes')}</p>
      </>
    ),
  },
  records: {
    title: 'guide.records',
    body: () => (
      <>
        <Legend
          rows={[
            [<Cup color="gold" />, 'guide.records.gold'],
            [<Cup color="blue" />, 'guide.records.blue'],
          ]}
        />
        <p>{t('guide.records.estimate')}</p>
        <p>{t('guide.records.status')}</p>
      </>
    ),
  },
  more: {
    title: 'guide.more',
    body: () => (
      <>
        <p>{t('guide.more.programs')}</p>
        <p>{t('guide.more.addons')}</p>
        <p>{t('guide.more.data')}</p>
        <p>{t('guide.more.again')}</p>
      </>
    ),
  },
};
const TOPICS = Object.keys(SECTIONS) as Topic[];

/** All topics folded, the one about the current screen open. */
export function Guide({ topic }: { topic: Topic }) {
  return (
    <>
      <h1>{t('guide.title')}</h1>
      {TOPICS.map((id) => (
        <details key={id} className="card" open={id === topic}>
          <summary>{t(SECTIONS[id].title)}</summary>
          {SECTIONS[id].body()}
        </details>
      ))}
    </>
  );
}

/** The same topics one by one, for the first run. */
export function Tour({ onDone }: { onDone: () => void }) {
  const [step, setStep] = useState(0);
  const section = SECTIONS[TOPICS[step]];
  const last = step === TOPICS.length - 1;
  const show = (next: number) => {
    setStep(next);
    window.scrollTo(0, 0);
  };

  return (
    <main className="screen" key={step}>
      <p className="hint">
        {t('guide.step', { number: `${step + 1}`, total: `${TOPICS.length}` })}
      </p>
      <h1>{t(section.title)}</h1>
      {section.body()}
      <button type="button" className="bottom" onClick={last ? onDone : () => show(step + 1)}>
        {t(last ? 'guide.finish' : 'guide.next')}
      </button>
      {step > 0 && (
        <button type="button" className="secondary" onClick={() => show(step - 1)}>
          {t('guide.back')}
        </button>
      )}
      {!last && (
        <button type="button" className="link" onClick={onDone}>
          {t('guide.skip')}
        </button>
      )}
    </main>
  );
}
