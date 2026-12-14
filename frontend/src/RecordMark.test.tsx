// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, test } from 'vitest';

import { RecordMark } from './RecordMark';

afterEach(cleanup);

test('the check mark says why it was given, with the numbers of its own set', () => {
  render(
    <RecordMark
      set={{ weight: 60, reps: 12 }}
      record={{
        color: 'form',
        kinds: [],
        form_returned: true,
        break_days: 35,
        returned_on: '2026-12-14',
        last_before: '2026-11-09',
        best_weight: 60,
        best_reps: 12,
      }}
    />,
  );
  fireEvent.click(screen.getByRole('button', { name: 'Форма вернулась' }));
  screen.getByText(/Ты снова на своём прежнем лучшем уровне: 60 кг × 12\./);
  screen.getByText(/Перед этим ты 35 дн\. не делал это упражнение: последний раз 9 ноября\./);
});

test('a gold cup names what was beaten, with numbers, and says nothing about breaks', () => {
  render(
    <RecordMark
      set={{ weight: 60, reps: 12 }}
      record={{
        color: 'gold',
        kinds: ['weight', 'estimate'],
        form_returned: false,
        break_days: 17,
        returned_on: '2026-10-26',
        before_weight: 57.5,
        before_estimate: 80,
      }}
    />,
  );
  fireEvent.click(screen.getByRole('button', { name: 'Рекорд за всё время' }));
  screen.getByText(/Ты поднял 60 кг: тяжелее любого прежнего подхода\. Раньше .* 57,5 кг\./);
  screen.getByText(/на одно повторение ты мог бы поднять 84 кг\. Раньше .* 80 кг\./);
  if (screen.queryByText(/Перед этим ты/)) throw new Error('a break is no part of a record');
});

test('a blue cup names the result and why it is not gold', () => {
  render(
    <RecordMark
      set={{ weight: 50, reps: 10 }}
      record={{
        color: 'blue',
        kinds: ['reps'],
        form_returned: false,
        break_days: 20,
        returned_on: '2026-10-26',
      }}
    />,
  );
  fireEvent.click(screen.getByRole('button', { name: 'Лучшее после перерыва' }));
  screen.getByText(/Подход 50 кг × 10 лучший с тех пор/);
});

test('inside a row that opens a workout, a tap shows the note and closes it without opening', () => {
  let opened = 0;
  render(
    <button type="button" onClick={() => (opened += 1)}>
      <RecordMark
        set={{ weight: 60, reps: 12 }}
        record={{
          color: 'gold',
          kinds: ['weight'],
          form_returned: false,
          before_weight: 57.5,
        }}
      />
    </button>,
  );
  fireEvent.click(document.querySelector('.record-mark')!);
  screen.getByText(/Ты поднял 60 кг/);
  fireEvent.click(screen.getByRole('button', { name: 'Закрыть' }));
  if (screen.queryByText(/Ты поднял 60 кг/)) throw new Error('still open');
  if (opened !== 0) throw new Error('the row was opened');
});
