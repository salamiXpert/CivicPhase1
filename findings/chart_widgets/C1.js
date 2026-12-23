export default () => <claude.Visualize data-claude-component='zone-miss-rates' sources={{rows:{kind:'data', data:__ROWS__}}}>{({rows, datum}) => {
  const L = 120, R = 690, y0 = 100, rh = 25, n = rows.length, H = y0 + n * rh + 58;
  const lo = Math.floor(Math.min(...rows.map(r => r.lo)) / 5) * 5, hi = Math.ceil(Math.max(...rows.map(r => r.hi)) / 5) * 5;
  const x = v => L + (v - lo) / (hi - lo) * (R - L);
  const overall = rows.at(0).all_zones_pct;
  const ticks = Array.from({length: (hi - lo) / 5 + 1}, (_, i) => lo + i * 5);
  const accent = 'var(--cds-chart-categorical-1)', grey = 'var(--cds-chart-muted)';
  return <svg viewBox={`0 0 760 ${H}`} role='img' aria-label='__TITLE__' fontSize='12'>
    <text data-claude-text-id='title' x='20' y='28' fontSize='17' fontWeight='600' fill='var(--cds-text-primary)'>__TITLE__</text>
    <text data-claude-text-id='subtitle' x='20' y='50' fill='var(--cds-text-secondary)'>Share of leak complaints that missed the target, by zone. Each line is the likely range.</text>
    <g data-claude-anchor='x-axis'>{ticks.map(t => <g key={t}><line x1={x(t)} x2={x(t)} y1={y0 - 8} y2={y0 + n * rh} stroke='var(--cds-chart-grid)' /><text x={x(t)} y={y0 + n * rh + 18} textAnchor='middle' fill='var(--cds-text-secondary)'>{`${t}%`}</text></g>)}</g>
    <g data-claude-anchor='reference-all-zones'><line x1={x(overall)} x2={x(overall)} y1={y0 - 8} y2={y0 + n * rh} stroke='var(--cds-chart-reference)' strokeDasharray='4 3' /><text x={x(overall)} y={y0 - 16} textAnchor='middle' fill='var(--cds-text-secondary)'>{`All zones ${overall.toFixed(1)}%`}</text></g>
    <g data-claude-anchor='zones'>{rows.map((r, i) => { const cy = y0 + i * rh + rh / 2, c = r.worst ? accent : grey; return <g key={r.zone}>
      <text x={L - 12} y={cy + 4} textAnchor='end' fontWeight={r.worst ? '600' : '400'} fill='var(--cds-text-primary)'>{r.zone}</text>
      <line x1={x(r.lo)} x2={x(r.hi)} y1={cy} y2={cy} stroke={c} strokeWidth='2.5' strokeLinecap='round' />
      <circle cx={x(r.miss_pct)} cy={cy} r='5.5' fill={c} {...datum(r, 'miss_pct')}><title>{`${r.zone}: ${r.miss_pct.toFixed(1)}% of ${r.n} leak complaints missed the target (likely range ${r.lo.toFixed(1)} to ${r.hi.toFixed(1)})`}</title></circle>
      {r.worst ? <text x={x(r.hi) + 9} y={cy + 4} fontWeight='600' fill='var(--cds-text-primary)' {...datum(r, 'miss_pct')}>{`${r.miss_pct.toFixed(1)}%`}</text> : null}
    </g>; })}</g>
  </svg>;
}}</claude.Visualize>;
