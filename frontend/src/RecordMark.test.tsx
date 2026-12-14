// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, test } from 'vitest';

import { RecordMark } from './RecordMark';

afterEach(cleanup);

test('the check mark says why it was given', () => {
  render(
    <RecordMark
      record={{
        color: 'form',
        kinds: [],
        form_returned: true,
        break_days: 29,
        break_from: '2026-11-09',
        best_weight: 60,
        best_reps: 12,
      }}
    />,
  );
  fireEvent.click(screen.getByRole('button', { name: 'Форма вернулась' }));
  screen.getByText(/не было 29 дн\./);
  screen.getByText('Прежний лучший результат: 60 кг × 12.');
});

test('a gold cup names what was beaten', () => {
  render(<RecordMark record={{ color: 'gold', kinds: ['reps'], form_returned: false }} />);
  fireEvent.click(screen.getByRole('button', { name: 'Рекорд за всё время' }));
  screen.getByText('Больше повторений, чем ты делал с этим весом раньше.');
});

test('inside a row that opens a workout, a tap shows the note and closes it without opening', () => {
  let opened = 0;
  render(
    <button type="button" onClick={() => (opened += 1)}>
      <RecordMark record={{ color: 'gold', kinds: ['weight'], form_returned: false }} />
    </button>,
  );
  fireEvent.click(document.querySelector('.record-mark')!);
  screen.getByText('Вес больше любого прежнего.');
  fireEvent.click(screen.getByRole('button', { name: 'Закрыть' }));
  if (screen.queryByText('Вес больше любого прежнего.')) throw new Error('still open');
  if (opened !== 0) throw new Error('the row was opened');
});
