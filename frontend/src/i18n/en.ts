import type { TranslationKey } from './index';
import { enPart1 } from './en.part1';
import { enPart2 } from './en.part2';
import { enPart3 } from './en.part3';
import { enPart4 } from './en.part4';
import { enPart5 } from './en.part5';
import { enPart6 } from './en.part6';
import { enPart7 } from './en.part7';

/** The English texts. A key that is missing here shows in Russian until it is translated. */
export const en: Partial<Record<TranslationKey, string>> = {
  ...enPart1,
  ...enPart2,
  ...enPart3,
  ...enPart4,
  ...enPart5,
  ...enPart6,
  ...enPart7,
};
