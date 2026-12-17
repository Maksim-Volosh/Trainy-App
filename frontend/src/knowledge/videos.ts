import type { Language } from '../i18n';

export interface Video {
  id: string;
  url: string;
  /** The title as the author gave it. */
  title: string;
  /** The channel of the author. */
  channel: string;
  /** Why it is here, in the language of the app. */
  says: Record<Language, string>;
}

/** Videos worth watching; the first is the one the knowledge base was built from. */
export const VIDEOS: Video[] = [
  {
    id: 'UNk-fMh1c60',
    url: 'https://www.youtube.com/watch?v=UNk-fMh1c60',
    title:
      'МЫШЦЫ: ФИНАЛ. Это видео сэкономит годы тренировок. Почему 90% людей не могут «накачаться» | Фильм #3',
    channel: 'BIOMACHINE',
    says: {
      ru: 'Из этого видео мы сделали основу базы знаний: расшифровали его, разобрали по темам, а утверждения сверили с исследованиями (не всё удалось проверить, это видно в источниках).',
      en: 'We built the base of the knowledge base from this video: transcribed it, split it into topics and checked the claims against studies (not everything could be checked; see the sources). The video is in Russian.',
    },
  },
];
