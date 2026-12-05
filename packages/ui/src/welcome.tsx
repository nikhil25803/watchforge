type WelcomeProps = {
  compact?: boolean;
};

export function Welcome({ compact = false }: WelcomeProps) {
  return (
    <header className={`welcome${compact ? ' welcome--compact' : ''}`}>
      <h1>WatchForge</h1>
      <p className="welcome__tagline">Connect. Create. Customize.</p>
    </header>
  );
}
