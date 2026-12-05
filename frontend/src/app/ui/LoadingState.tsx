export function LoadingState({ label = "Loading…" }: { label?: string }) {
  return <main className="centered" aria-live="polite"><p>{label}</p></main>;
}
