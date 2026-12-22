// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, expect, test, vi } from 'vitest';

import { NoteMark } from './NoteMark';

afterEach(cleanup);

test('the note opens over the row and does not open the workout behind it', () => {
  const opened = vi.fn();
  render(
    <button type="button" onClick={opened}>
      <NoteMark note="болит плечо" />
    </button>,
  );
  expect(screen.queryByText('болит плечо')).toBeNull();
  fireEvent.click(document.querySelector('.note-mark')!);
  screen.getByText('болит плечо');
  fireEvent.click(screen.getByRole('button', { name: 'Закрыть' }));
  expect(screen.queryByText('болит плечо')).toBeNull();
  expect(opened).not.toHaveBeenCalled();
});
