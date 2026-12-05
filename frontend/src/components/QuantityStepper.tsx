// Sélecteur de quantité : [ − ]  2  [ + ], borné entre min et max.

type QuantityStepperProps = {
  value: number;
  min: number;
  max: number;
  label: string; // pour les lecteurs d'écran : "Cheddar"
  onChange: (value: number) => void;
};

export default function QuantityStepper({ value, min, max, label, onChange }: QuantityStepperProps) {
  return (
    <div className="qty-stepper">
      <button type="button" onClick={() => onChange(value - 1)} disabled={value <= min} aria-label={`Moins : ${label}`}>
        −
      </button>
      <span aria-live="polite">{value}</span>
      <button type="button" onClick={() => onChange(value + 1)} disabled={value >= max} aria-label={`Plus : ${label}`}>
        +
      </button>
    </div>
  );
}
