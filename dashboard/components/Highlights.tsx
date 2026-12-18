type Stat = {
  label: string;
  value: string;
  sub: string;
  accent?: string;
};

export default function Highlights({ stats }: { stats: Stat[] }) {
  return (
    <div className="stat-grid">
      {stats.map((s) => (
        <div className="stat-card" key={s.label} style={s.accent ? { borderLeftColor: s.accent } : undefined}>
          <div className="stat-card-label">{s.label}</div>
          <div className="stat-card-value">{s.value}</div>
          <div className="stat-card-sub">{s.sub}</div>
        </div>
      ))}
    </div>
  );
}
