export default () => <claude.Visualize data-claude-component='open-overdue-age' sources={{rows:{kind:'data', data:__ROWS__}}}>{({rows, datum}) => {
  const L = 170, R = 640, y0 = 96, rh = 44, bh = 26, n = rows.length, H = y0 + n * rh + 24;
  const max = Math.max(...rows.map(r => r.n)), x = v => L + v / max * (R - L);
  const cutoff = rows.at(0).cutoff_days;
  const accent = 'var(--cds-chart-categorical-1)', grey = 'var(--cds-chart-muted)';
  return <svg viewBox={`0 0 760 ${H}`} role='img' aria-label='__TITLE__' fontSize='12'>
    <text data-claude-text-id='title' x='20' y='28' fontSize='17' fontWeight='600' fill='var(--cds-text-primary)'>__TITLE__</text>
    <text x='20' y='50' fill='var(--cds-text-secondary)'>{`Age of these complaints when the files were exported. Blue bars are older than ${cutoff} days.`}</text>
    <line x1={L} x2={L} y1={y0 - 6} y2={y0 + n * rh - 8} stroke='var(--cds-chart-axis)' />
    <g data-claude-anchor='bars'>{rows.map((r, i) => { const cy = y0 + i * rh; return <g key={r.age_band}>
      <text x={L - 12} y={cy + bh / 2 + 4} textAnchor='end' fill='var(--cds-text-primary)'>{r.age_band}</text>
      <rect x={L} y={cy} width={Math.max(x(r.n) - L, 2)} height={bh} fill={r.over_cutoff ? accent : grey} {...datum(r, 'n')}><title>{`${r.age_band}: ${r.n.toLocaleString('en-US')} leak complaints still open past target`}</title></rect>
      <text x={x(r.n) + 8} y={cy + bh / 2 + 4} fontWeight='600' fill='var(--cds-text-primary)' {...datum(r, 'n')}>{r.n.toLocaleString('en-US')}</text>
    </g>; })}</g>
  </svg>;
}}</claude.Visualize>;
