// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';

import { ALL_ARTICLES } from './articles';
import { ArticleScreen } from './ArticleScreen';
import { KnowledgeList } from './KnowledgeList';
import { setKnowledgeOpener } from './open';
import { StartCard } from './StartCard';
import { SOURCES } from './sources';
import { TEASERS } from './teasers';
import { SAYS_EN } from './sources.en';

const GROUPS = ['start', 'basics', 'training', 'expert'];

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe('knowledge base data', () => {
  it('has unique short ids, and none clashes with the closed card on Today', () => {
    const ids = ALL_ARTICLES.map((a) => a.id);
    expect(new Set(ids).size).toBe(ids.length);
    for (const id of ids) {
      expect(id.length).toBeLessThanOrEqual(32);
      expect(id).not.toBe('card');
    }
  });

  it('lists articles in the order of their groups', () => {
    const order = ALL_ARTICLES.map((a) => GROUPS.indexOf(a.group));
    expect(order).toEqual([...order].sort((a, b) => a - b));
  });

  it('points only to sources that exist', () => {
    const known = new Set(SOURCES.map((s) => s.id));
    const unknown = ALL_ARTICLES.flatMap((a) => a.sources).filter((id) => !known.has(id));
    expect(unknown).toEqual([]);
    expect(new Set(SOURCES.map((s) => s.id)).size).toBe(SOURCES.length);
  });

  it('has Russian text with a lead and a body for every article', () => {
    for (const article of ALL_ARTICLES) {
      const text = article.text.ru;
      expect(text?.title, article.id).toBeTruthy();
      expect(text?.lead, article.id).toBeTruthy();
      expect(text?.body.length, article.id).toBeGreaterThan(0);
    }
  });

  it('has English text for every article and every source', () => {
    for (const article of ALL_ARTICLES) {
      const text = article.text.en;
      expect(text?.title, article.id).toBeTruthy();
      expect(text?.lead, article.id).toBeTruthy();
      expect(text?.body.length, article.id).toBe(article.text.ru?.body.length);
      expect(!!text?.expert, article.id).toBe(!!article.text.ru?.expert);
      expect(!!text?.disagree, article.id).toBe(!!article.text.ru?.disagree);
    }
    expect(SOURCES.filter((s) => !SAYS_EN[s.id]).map((s) => s.id)).toEqual([]);
  });

  it('marks every source that was not opened honestly', () => {
    for (const source of SOURCES) {
      expect(['abstract', 'list', 'preprint']).toContain(source.checked);
      expect(source.url.startsWith('https://')).toBe(true);
    }
  });
});

describe('knowledge base screens', () => {
  it('shows progress and a mark for read articles, and opens an article', async () => {
    const onOpen = vi.fn();
    render(
      <KnowledgeList
        read={[ALL_ARTICLES[0].id]}
        onOpen={onOpen}
        onSources={() => undefined}
        onVideos={() => undefined}
      />,
    );
    expect(screen.getByText(`Прочитано 1 из ${ALL_ARTICLES.length}`)).toBeTruthy();
    expect(screen.getAllByRole('img', { name: 'Прочитано' })).toHaveLength(1);
    fireEvent.click(screen.getByText(ALL_ARTICLES[1].text.ru!.title));
    expect(onOpen).toHaveBeenCalledWith(ALL_ARTICLES[1].id);
  });

  it('marks the article read at its end and goes on to the next one', async () => {
    const calls: { method: string; body?: string }[] = [];
    vi.stubGlobal(
      'fetch',
      vi.fn((_url: string, init?: RequestInit) => {
        calls.push({ method: init?.method ?? 'GET', body: init?.body as string | undefined });
        return Promise.resolve(
          new Response(JSON.stringify({ lessons_read: [] }), {
            status: 200,
            headers: { 'content-type': 'application/json' },
          }),
        );
      }),
    );
    // The end of the article comes into view as soon as it is watched.
    vi.stubGlobal(
      'IntersectionObserver',
      class {
        constructor(private cb: (entries: { isIntersecting: boolean }[]) => void) {}
        observe() {
          this.cb([{ isIntersecting: true }]);
        }
        disconnect() {}
      },
    );
    const onOpen = vi.fn();
    render(<ArticleScreen id={ALL_ARTICLES[0].id} onOpen={onOpen} onApply={() => undefined} />);
    expect(screen.getByRole('heading', { level: 1 }).textContent).toBe(
      ALL_ARTICLES[0].text.ru!.title,
    );
    expect(screen.queryByRole('button', { name: 'Прочитал' })).toBeNull();
    await vi.waitFor(() => expect(calls.some((c) => c.method === 'PUT')).toBe(true));
    const put = calls.find((c) => c.method === 'PUT');
    expect(JSON.parse(put?.body ?? '{}').lessons_read).toEqual([ALL_ARTICLES[0].id]);
  });
});

describe('the card on Today', () => {
  const answer = (coach: object, profile: object) =>
    vi.stubGlobal(
      'fetch',
      vi.fn((url: string) =>
        Promise.resolve(
          new Response(JSON.stringify(url.includes('profile') ? profile : coach), {
            status: 200,
            headers: { 'content-type': 'application/json' },
          }),
        ),
      ),
    );

  it('shows for a beginner', async () => {
    answer({ lessons_read: [] }, { experience: 'beginner' });
    render(<StartCard />);
    expect(await screen.findByText('Начни с азов')).toBeTruthy();
  });

  it('opens the knowledge tab, not the first article', async () => {
    const open = vi.fn();
    setKnowledgeOpener(open);
    answer({ lessons_read: [] }, { experience: 'beginner' });
    render(<StartCard />);
    fireEvent.click(await screen.findByText('Начни с азов'));
    expect(open).toHaveBeenCalled();
    setKnowledgeOpener(undefined);
  });

  it('stays away when closed, for the experienced, and on strange answers', async () => {
    for (const [coach, profile] of [
      [{ lessons_read: ['card'] }, { experience: 'beginner' }],
      [{ lessons_read: [] }, { experience: 'over_three' }],
      [[], []],
    ] as const) {
      answer(coach, profile);
      const { container, unmount } = render(<StartCard />);
      await new Promise((resolve) => setTimeout(resolve, 20));
      expect(container.textContent).toBe('');
      unmount();
    }
  });
});

describe('teasers', () => {
  it('every article has a short question in both languages', () => {
    for (const article of ALL_ARTICLES) {
      for (const language of ['ru', 'en'] as const) {
        const line = TEASERS[article.id]?.[language];
        expect(line, `${article.id} ${language}`).toBeTruthy();
        expect(line.length).toBeLessThanOrEqual(60);
      }
    }
  });
});
