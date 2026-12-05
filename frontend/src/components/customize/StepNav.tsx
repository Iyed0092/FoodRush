// Barre des étapes de personnalisation. On peut revenir à n'importe quelle étape
// sans perdre ses choix (ils sont gardés par la page CustomizePage).

type StepNavProps = {
  steps: string[];
  current: number;
  onSelect: (index: number) => void;
};

export default function StepNav({ steps, current, onSelect }: StepNavProps) {
  return (
    <ol className="step-nav">
      {steps.map((label, index) => (
        <li key={label}>
          <button
            type="button"
            className={index === current ? "step-nav__item step-nav__item--current" : "step-nav__item"}
            aria-current={index === current ? "step" : undefined}
            onClick={() => onSelect(index)}
          >
            <span className="step-nav__number">{index + 1}</span>
            {label}
          </button>
        </li>
      ))}
    </ol>
  );
}
