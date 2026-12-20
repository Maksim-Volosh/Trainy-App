import { useCallback, useEffect, useRef, useState, type CSSProperties } from 'react';

import {
  getCurrentWorkout,
  restSeen,
  type Exercise,
  type ExerciseSummary,
  type User,
} from './api/client';
import { t, type TranslationKey } from './i18n';
import { ExerciseCard } from './screens/ExerciseCard';
import { ExerciseForm } from './screens/ExerciseForm';
import { ExerciseHistory } from './screens/ExerciseHistory';
import { ExerciseList } from './screens/ExerciseList';
import { TabIcon } from './components';
import { Guide, type Topic } from './screens/guide';
import { ImportScreen } from './screens/ImportScreen';
import { ProfileScreen, SettingsScreen, type SettingsSection } from './screens/ProfileScreen';
import { Toasts } from './screens/Toasts';
import { ProgramEditor } from './screens/ProgramEditor';
import { ArticleScreen } from './knowledge/ArticleScreen';
import { setArticleOpener, setKnowledgeOpener } from './knowledge/open';
import { SourcesScreen } from './knowledge/SourcesScreen';
import { VideosScreen } from './knowledge/VideosScreen';
import type { ApplyTarget } from './knowledge/types';
import { ProgramList } from './screens/ProgramList';
import { ImproveProgram } from './screens/ImproveProgram';
import { ProgramView } from './screens/ProgramView';
import { ProgressTab, type ProgressSection } from './screens/ProgressTab';
import { Admin } from './screens/Admin';
import { DeleteData } from './screens/DeleteData';
import { BodyWeightScreen } from './screens/BodyWeight';
import { Feedback } from './screens/Feedback';
import { Legal, type LegalDoc } from './screens/Legal';
import { SummaryScreen } from './screens/SummaryScreen';
import { TodayScreen } from './screens/TodayScreen';
import { WorkoutScreen } from './screens/WorkoutScreen';
import { confirm } from './telegram';

type Tab = 'today' | 'progress' | 'programs' | 'profile';

type Route =
  | { name: Exclude<Tab, 'progress' | 'programs'> }
  | { name: 'programs'; section?: 'programs' | 'knowledge' }
  | { name: 'progress'; section?: ProgressSection }
  | { name: 'list' }
  | { name: 'import' }
  | { name: 'feedback' }
  | { name: 'bodyWeight' }
  | { name: 'deleteData' }
  | { name: 'legal'; doc: LegalDoc }
  | { name: 'admin' }
  | { name: 'settings'; section: SettingsSection }
  | { name: 'program'; id: number | null }
  | { name: 'view'; id: number }
  | { name: 'improve'; id: number }
  | { name: 'pick'; onPick: (exercise: ExerciseSummary) => void }
  | { name: 'card'; id: number; preview?: boolean }
  | { name: 'exerciseHistory'; id: number }
  | { name: 'form'; exercise?: Exercise }
  | { name: 'workout'; id: number }
  | { name: 'summary'; id: number }
  | { name: 'help'; topic: Topic }
  | { name: 'article'; id: string }
  | { name: 'sources' }
  | { name: 'videos' };

const TABS: { tab: Tab; label: TranslationKey }[] = [
  { tab: 'today', label: 'tab.today' },
  { tab: 'progress', label: 'tab.progress' },
  { tab: 'programs', label: 'tab.programs' },
  { tab: 'profile', label: 'tab.profile' },
];

function TabBar({ current, onSelect }: { current: Tab; onSelect: (tab: Tab) => void }) {
  return (
    <nav
      className="tabbar"
      style={{ '--tab': TABS.findIndex((item) => item.tab === current) } as CSSProperties}
    >
      <i className="tab-thumb" aria-hidden="true" />
      {TABS.map(({ tab, label }) => (
        <button
          key={tab}
          type="button"
          aria-current={current === tab ? 'page' : undefined}
          onClick={() => onSelect(tab)}
        >
          <TabIcon tab={tab} />
          <span>{t(label)}</span>
        </button>
      ))}
    </nav>
  );
}

interface Props {
  user: User;
  /** Set after the first run, when the user chose to make a program. */
  newProgram?: boolean;
  onReplayHints?: () => void;
}

/** Screens form a stack; lower ones stay mounted, so going back keeps their state. */
export function Home({ user, newProgram, onReplayHints }: Props) {
  const [stack, setStack] = useState<Route[]>(
    newProgram ? [{ name: 'programs' }, { name: 'program', id: null }] : [{ name: 'today' }],
  );
  // Grows whenever the user moves back or between tabs: screens then load fresh data.
  const [version, setVersion] = useState(0);
  const scrolls = useRef<number[]>([]);
  const depth = stack.length;
  // Set while the top screen has changes that leaving would lose.
  const unsaved = useRef(false);
  // Set by a screen with steps: it takes Telegram's back button one step first.
  const stepBack = useRef<(() => boolean) | null>(null);

  const refresh = useCallback(() => setVersion((value) => value + 1), []);
  const push = useCallback((route: Route) => {
    setStack((current) => {
      scrolls.current[current.length - 1] = window.scrollY;
      return [...current, route];
    });
  }, []);
  const pop = useCallback(() => {
    refresh();
    setStack((current) => current.slice(0, -1));
  }, [refresh]);
  const toRoot = useCallback(
    (tab: Tab) => {
      refresh();
      scrolls.current = [];
      setStack([{ name: tab }]);
    },
    [refresh],
  );

  const guarded = stack.at(-1)?.name === 'program';
  const back = useCallback(() => {
    // Telegram's button leaves the field focused: leaving it is what saves it.
    (document.activeElement as HTMLElement | null)?.blur?.();
    if (guarded && stepBack.current?.()) return;
    if (!guarded || !unsaved.current) return pop();
    void confirm(t('program.leaveConfirm')).then((leave) => {
      if (!leave) return;
      unsaved.current = false;
      pop();
    });
  }, [guarded, pop]);

  // A workout in progress is opened at once; a sent rest message is no longer needed.
  useEffect(() => {
    restSeen().catch(() => undefined);
    getCurrentWorkout().then(
      (workout) => {
        if (!workout) return;
        setStack((current) =>
          current.length === 1 ? [...current, { name: 'workout', id: workout.id }] : current,
        );
      },
      () => undefined,
    );
  }, []);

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
    refresh();
    // A new card replaces the form; after editing, the card is already below it.
    setStack((current) => {
      const below = current.slice(0, -1);
      return below.at(-1)?.name === 'card' ? below : [...below, { name: 'card', id }];
    });
  };

  const deleted = () => {
    unsaved.current = false;
    // The screen below may be the view of what was just deleted.
    if (stack.at(-1)?.name === 'program') toRoot('programs');
    else pop();
  };

  const finished = (id: number | null) => {
    if (id === null) return pop();
    refresh();
    setStack((current) => [...current.slice(0, -1), { name: 'summary', id }]);
  };

  const openWeek = () => {
    refresh();
    scrolls.current = [];
    setStack([{ name: 'progress', section: 'week' }]);
  };
  const applyArticle = (target: ApplyTarget) => {
    if (target.to === 'settings') push({ name: 'settings', section: target.section });
    else if (target.to === 'library') push({ name: 'list' });
    else {
      // The article may have been opened from the lessons: the list must show the programs.
      refresh();
      scrolls.current = [];
      setStack([{ name: 'programs', section: 'programs' }]);
    }
  };
  const openKnowledge = useCallback(() => {
    scrolls.current = [];
    setStack([{ name: 'programs', section: 'knowledge' }]);
  }, []);
  const openArticleRoute = useCallback((id: string) => push({ name: 'article', id }), [push]);
  useEffect(() => {
    setArticleOpener(openArticleRoute);
    setKnowledgeOpener(openKnowledge);
    return () => {
      setArticleOpener(undefined);
      setKnowledgeOpener(undefined);
    };
  }, [openArticleRoute, openKnowledge]);
  const openExercise = (id: number) => push({ name: 'card', id });
  const openWorkout = (id: number) => push({ name: 'workout', id });
  const openHistory = (id: number) => push({ name: 'exerciseHistory', id });
  const pick = (onPick: (exercise: ExerciseSummary) => void) => push({ name: 'pick', onPick });

  const render = (route: Route) => {
    switch (route.name) {
      case 'today':
        return (
          <TodayScreen
            name={user.first_name}
            version={version}
            onWorkout={openWorkout}
            onOpenExercise={openExercise}
            onPrograms={() => toRoot('programs')}
            onWeek={openWeek}
            onBodyWeight={() => push({ name: 'bodyWeight' })}
          />
        );
      case 'workout':
        return (
          <WorkoutScreen
            id={route.id}
            version={version}
            onPick={pick}
            onOpenExercise={openExercise}
            onOpenHistory={openHistory}
            onFinished={finished}
            onDeleted={deleted}
          />
        );
      case 'help':
        return (
          <Guide
            topic={route.topic}
            onReplay={
              onReplayHints &&
              (() => {
                onReplayHints();
                toRoot('today');
              })
            }
          />
        );
      case 'summary':
        return <SummaryScreen id={route.id} onClose={() => toRoot('today')} />;
      case 'progress':
        return (
          <ProgressTab
            version={version}
            initial={route.section}
            onOpenExercise={openExercise}
            onOpenWorkout={openWorkout}
          />
        );
      case 'profile':
        return (
          <ProfileScreen
            version={version}
            onSection={(section) => push({ name: 'settings', section })}
            onImport={() => push({ name: 'import' })}
            isAdmin={user.is_admin}
            onPage={(page) =>
              push(
                page === 'privacy' || page === 'terms'
                  ? { name: 'legal', doc: page }
                  : { name: page },
              )
            }
            onReplayHints={
              onReplayHints &&
              (() => {
                onReplayHints();
                toRoot('today');
              })
            }
          />
        );
      case 'settings':
        return <SettingsScreen section={route.section} onSaved={pop} />;
      case 'programs':
        return (
          <ProgramList
            key={route.section}
            initial={route.section}
            version={version}
            onOpen={(id) => push(id === null ? { name: 'program', id } : { name: 'view', id })}
            onLibrary={() => push({ name: 'list' })}
            onOpenArticle={(id) => push({ name: 'article', id })}
            onSources={() => push({ name: 'sources' })}
            onVideos={() => push({ name: 'videos' })}
            onOpenExercise={(id) => push({ name: 'card', id, preview: true })}
            onTaken={(program) => {
              refresh();
              push({ name: 'view', id: program.id });
            }}
          />
        );
      case 'article':
        return (
          <ArticleScreen
            key={route.id}
            id={route.id}
            onOpen={(id) => {
              setStack((current) => [...current.slice(0, -1), { name: 'article', id }]);
              // The next article opens at its top, not where the last one ended.
              window.scrollTo(0, 0);
            }}
            onApply={applyArticle}
          />
        );
      case 'sources':
        return <SourcesScreen />;
      case 'videos':
        return <VideosScreen />;
      case 'view':
        return (
          <ProgramView
            id={route.id}
            version={version}
            onEdit={() => push({ name: 'program', id: route.id })}
            onOpenExercise={openExercise}
            onChanged={refresh}
          />
        );
      case 'improve':
        return (
          <ImproveProgram
            id={route.id}
            version={version}
            onPick={pick}
            onCreated={(program) => {
              refresh();
              push({ name: 'view', id: program.id });
            }}
          />
        );
      case 'program':
        return (
          <ProgramEditor
            id={route.id}
            onUnsaved={(value) => (unsaved.current = value)}
            onStepBack={(handler) => (stepBack.current = handler)}
            onPick={pick}
            onChanged={refresh}
            onSaved={() => {
              unsaved.current = false;
              pop();
            }}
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
        return <ImportScreen onImported={refresh} />;
      case 'feedback':
        return <Feedback onDone={pop} />;
      case 'bodyWeight':
        return <BodyWeightScreen />;
      case 'deleteData':
        return <DeleteData />;
      case 'legal':
        return <Legal doc={route.doc} />;
      case 'admin':
        return <Admin version={version} />;
      case 'list':
        return (
          <ExerciseList
            version={version}
            onOpen={({ id }) => openExercise(id)}
            onCreate={() => push({ name: 'form' })}
          />
        );
      case 'card':
        return (
          <ExerciseCard
            id={route.id}
            version={version}
            preview={route.preview}
            onEdit={(exercise) => push({ name: 'form', exercise })}
            onDeleted={deleted}
            onHistory={() => openHistory(route.id)}
            onSaved={pop}
          />
        );
      case 'exerciseHistory':
        return <ExerciseHistory id={route.id} version={version} onOpen={openWorkout} />;
      case 'form':
        return <ExerciseForm exercise={route.exercise} onSaved={saved} />;
    }
  };

  return (
    <>
      {stack.map((route, index) => (
        <main
          key={`${index}-${route.name}`}
          className={`screen${depth === 1 ? ' with-tabs' : ''}${route.name === 'today' ? ' today' : ''}`}
          hidden={index !== depth - 1}
        >
          {/* The help lives on Today only: one place to look for it. */}
          {route.name === 'today' && (
            <button
              type="button"
              className="help"
              aria-label={t('guide.title')}
              data-coach="today-help"
              onClick={() => push({ name: 'help', topic: 'today' })}
            >
              ?
            </button>
          )}
          {render(route)}
        </main>
      ))}
      <Toasts />
      {depth === 1 && <TabBar current={stack[0].name as Tab} onSelect={toRoot} />}
    </>
  );
}
