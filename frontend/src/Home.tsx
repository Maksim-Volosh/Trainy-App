import { useCallback, useEffect, useRef, useState } from 'react';

import type { Exercise, ExerciseSummary, User } from './api/client';
import { t } from './i18n';
import { ExerciseCard } from './screens/ExerciseCard';
import { ExerciseForm } from './screens/ExerciseForm';
import { ExerciseList } from './screens/ExerciseList';
import { ImportScreen } from './screens/ImportScreen';
import { ProgramEditor } from './screens/ProgramEditor';
import { ProgramList } from './screens/ProgramList';
import { confirm } from './telegram';

type Route =
  | { name: 'home' }
  | { name: 'list' }
  | { name: 'import' }
  | { name: 'programs' }
  | { name: 'program'; id: number | null }
  | { name: 'pick'; onPick: (exercise: ExerciseSummary) => void }
  | { name: 'card'; id: number }
  | { name: 'form'; exercise?: Exercise };

/** Screens form a stack; lower ones stay mounted, so going back keeps their state. */
export function Home({ user }: { user: User }) {
  const [stack, setStack] = useState<Route[]>([{ name: 'home' }]);
  const [version, setVersion] = useState(0);
  const scrolls = useRef<number[]>([]);
  const depth = stack.length;
  // Set while the top screen has changes that leaving would lose.
  const unsaved = useRef(false);

  const push = (route: Route) => {
    scrolls.current[depth - 1] = window.scrollY;
    setStack([...stack, route]);
  };
  const pop = useCallback(() => setStack((current) => current.slice(0, -1)), []);
  const guarded = stack.at(-1)?.name === 'program';
  const back = useCallback(() => {
    if (!guarded || !unsaved.current) return pop();
    void confirm(t('program.leaveConfirm')).then((leave) => {
      if (!leave) return;
      unsaved.current = false;
      pop();
    });
  }, [guarded, pop]);

  useEffect(() => {
    window.scrollTo(0, scrolls.current[depth - 1] ?? 0);
    scrolls.current.length = depth - 1;
  }, [depth]);

  useEffect(() => {
    const button = window.Telegram?.WebApp.BackButton;
    if (!button || depth === 1) return;
    button.onClick(back);
    button.show();
    return () => {
      button.offClick(back);
      button.hide();
    };
  }, [depth, back]);

  const saved = (id: number) => {
    setVersion(version + 1);
    // A new card replaces the form; after editing, the card is already below it.
    setStack((current) => {
      const below = current.slice(0, -1);
      return below.at(-1)?.name === 'card' ? below : [...below, { name: 'card', id }];
    });
  };

  const deleted = () => {
    setVersion((value) => value + 1);
    unsaved.current = false;
    pop();
  };

  const render = (route: Route) => {
    switch (route.name) {
      case 'home':
        return (
          <>
            <h1>{t('home.greeting', { name: user.first_name })}</h1>
            <p className="hint">{t('home.subtitle')}</p>
            <button type="button" onClick={() => push({ name: 'list' })}>
              {t('home.exercises')}
            </button>
            <button type="button" onClick={() => push({ name: 'programs' })}>
              {t('programs.title')}
            </button>
            <button type="button" className="secondary" onClick={() => push({ name: 'import' })}>
              {t('import.open')}
            </button>
          </>
        );
      case 'programs':
        return <ProgramList version={version} onOpen={(id) => push({ name: 'program', id })} />;
      case 'program':
        return (
          <ProgramEditor
            id={route.id}
            onUnsaved={(value) => (unsaved.current = value)}
            onPick={(onPick) => push({ name: 'pick', onPick })}
            onChanged={() => setVersion((value) => value + 1)}
            onDeleted={deleted}
          />
        );
      case 'pick':
        return (
          <ExerciseList
            version={version}
            onOpen={(exercise) => {
              route.onPick(exercise);
              pop();
            }}
          />
        );
      case 'import':
        return <ImportScreen onImported={() => setVersion((value) => value + 1)} />;
      case 'list':
        return (
          <ExerciseList
            version={version}
            onOpen={({ id }) => push({ name: 'card', id })}
            onCreate={() => push({ name: 'form' })}
          />
        );
      case 'card':
        return (
          <ExerciseCard
            id={route.id}
            version={version}
            onEdit={(exercise) => push({ name: 'form', exercise })}
            onDeleted={deleted}
          />
        );
      case 'form':
        return <ExerciseForm exercise={route.exercise} onSaved={saved} />;
    }
  };

  return stack.map((route, index) => (
    <main key={`${index}-${route.name}`} className="screen" hidden={index !== depth - 1}>
      {render(route)}
    </main>
  ));
}
