// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, expect, test } from 'vitest';

import { ShareButton } from './ShareButton';

afterEach(cleanup);

test('says so when this Telegram cannot open a story', async () => {
  render(
    <ShareButton
      card={{ kind: 'record', exercise: 'Жим', weight: 100, reps: 5, day: '2026-12-15' }}
    />,
  );
  fireEvent.click(screen.getByRole('button', { name: 'Поделиться в сторис' }));
  expect(await screen.findByText(/новой версии Telegram/)).toBeTruthy();
});
