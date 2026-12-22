/** The main button starts to float again once the rest bar has gone: it slides in, not jumps. */

const DURATION_MS = 420;
const EASE = 'cubic-bezier(0.2, 0.7, 0.2, 1)';

/** How far below its floating place the button starts; nothing when it has not moved. */
export function slideDistance(inCard: number, floating: number, screen: number): number {
  return Math.max(0, Math.min(inCard, screen) - floating);
}

export function slideInMainButton(): void {
  // A new rest has begun or the bar was only drawn again: the button stays in its card.
  if (document.querySelector('.restbar')) return;
  if (window.matchMedia?.('(prefers-reduced-motion: reduce)').matches) return;
  for (const button of document.querySelectorAll<HTMLElement>('.screen button.log')) {
    const floating = button.getBoundingClientRect().top;
    button.style.position = 'static';
    const inCard = button.getBoundingClientRect().top;
    button.style.position = '';
    const distance = slideDistance(inCard, floating, window.innerHeight);
    if (distance < 1) continue;
    button.animate([{ transform: `translateY(${distance}px)` }, { transform: 'translateY(0)' }], {
      duration: DURATION_MS,
      easing: EASE,
    });
  }
}
