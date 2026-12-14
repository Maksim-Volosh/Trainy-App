import { t } from '../i18n';

interface Props {
  steps: string[];
  mistakes: string[];
  tips: string[];
}

function Part(props: {
  kind: 'steps' | 'mistakes' | 'tips';
  title: string;
  lines: string[];
  open?: boolean;
}) {
  if (props.lines.length === 0) return null;
  const List = props.kind === 'steps' ? 'ol' : 'ul';
  return (
    <details className={`tech tech-${props.kind}`} open={props.open}>
      <summary>
        <span>{props.title}</span>
      </summary>
      <List>
        {props.lines.map((line) => (
          <li key={line}>{line}</li>
        ))}
      </List>
    </details>
  );
}

/** The technique of an exercise: steps first, then common mistakes and tips, each can be folded. */
export function Technique({ steps, mistakes, tips }: Props) {
  return (
    <div className="technique-parts">
      <Part kind="steps" title={t('technique.steps')} lines={steps} open />
      <Part kind="mistakes" title={t('technique.mistakes')} lines={mistakes} />
      <Part kind="tips" title={t('technique.tips')} lines={tips} />
    </div>
  );
}
