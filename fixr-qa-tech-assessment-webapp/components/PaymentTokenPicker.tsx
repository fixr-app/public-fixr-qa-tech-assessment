const PRESETS = ["tok_success", "tok_decline", "tok_timeout"];

export function PaymentTokenPicker({
  value, onChange,
}: { value: string; onChange: (v: string) => void; }) {
  return (
    <div className="row" data-testid="token-picker">
      {PRESETS.map((t) => (
        <button key={t} data-testid={`token-${t}`} onClick={() => onChange(t)}>{t}</button>
      ))}
      <input data-testid="token-input" value={value} onChange={(e) => onChange(e.target.value)} />
    </div>
  );
}
