type ChoiceButtonsProps<T extends string> = {
  options: readonly { value: T; label: string }[];
  value: T;
  onChange: (value: T) => void;
  ariaLabel: string;
};

export function ChoiceButtons<T extends string>({
  options,
  value,
  onChange,
  ariaLabel,
}: ChoiceButtonsProps<T>) {
  return (
    <div className="choice-buttons" role="radiogroup" aria-label={ariaLabel}>
      {options.map((option) => (
        <button
          key={option.value}
          type="button"
          role="radio"
          aria-checked={value === option.value}
          className={`choice-btn${value === option.value ? " choice-btn--active" : ""}`}
          onClick={() => onChange(option.value)}
        >
          {option.label}
        </button>
      ))}
    </div>
  );
}

type ToggleButtonsProps = {
  options: readonly { key: string; label: string }[];
  values: Record<string, boolean>;
  onToggle: (key: string) => void;
  ariaLabel: string;
};

export function ToggleButtons({
  options,
  values,
  onToggle,
  ariaLabel,
}: ToggleButtonsProps) {
  return (
    <div className="choice-buttons" role="group" aria-label={ariaLabel}>
      {options.map((option) => (
        <button
          key={option.key}
          type="button"
          aria-pressed={values[option.key] ?? false}
          className={`choice-btn${values[option.key] ? " choice-btn--active" : ""}`}
          onClick={() => onToggle(option.key)}
        >
          {option.label}
        </button>
      ))}
    </div>
  );
}
