// A soft blurred red glow that drifts across its parent on hover — the
// "vento rosso" (red wind) touch on the site's dark/red gradient blocks.
// Parent must be `group relative overflow-hidden`; invisible until hovered
// so it never fights the static gradient underneath at rest.
export const RedWindOverlay = () => (
  <div className="pointer-events-none absolute inset-0 opacity-0 transition-opacity duration-700 group-hover:opacity-100">
    <div className="absolute -inset-1/3 bg-[radial-gradient(ellipse_60%_35%_at_50%_50%,rgba(248,113,113,0.55),transparent_70%)] blur-3xl motion-reduce:animate-none group-hover:animate-wind-drift" />
  </div>
);
