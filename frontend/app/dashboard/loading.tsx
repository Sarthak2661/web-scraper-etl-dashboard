export default function DashboardLoading() {
  return (
    <div className="loading-shell" role="status" aria-live="polite">
      <span className="sr-only">Loading market intelligence</span>
      <div className="skeleton skeleton-kicker" />
      <div className="skeleton skeleton-title" />
      <div className="skeleton skeleton-copy" />
      <div className="skeleton-metrics">{Array.from({ length: 4 }, (_, index) => <div className="skeleton skeleton-card" key={index} />)}</div>
      <div className="skeleton skeleton-panel" />
    </div>
  );
}
