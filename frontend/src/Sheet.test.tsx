// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, expect, test, vi } from 'vitest';

import { Sheet } from './components';

afterEach(cleanup);

test('the panel is modal, takes the focus, closes on Escape and gives the focus back', () => {
  const onClose = vi.fn();
  const opener = document.createElement('button');
  document.body.append(opener);
  opener.focus();

  const { unmount } = render(
    <Sheet title="Выбор" onClose={onClose}>
      <p>Текст</p>
    </Sheet>,
  );
  const dialog = screen.getByRole('dialog', { name: 'Выбор' });
  expect(dialog.getAttribute('aria-modal')).toBe('true');
  expect(document.activeElement).toBe(dialog);

  fireEvent.keyDown(window, { key: 'Escape' });
  expect(onClose).toHaveBeenCalledTimes(1);

  unmount();
  expect(document.activeElement).toBe(opener);
  opener.remove();
});
