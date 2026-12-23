export default () => <claude.Visualize data-claude-component='late-and-open-by-month' sources={{rows:{kind:'data', data:__ROWS__}, halves:{kind:'data', data:__HALVES__}}}>{({rows, halves, datum}) => {
  const months = [...new Set(rows.map(r => r.month))], kinds = [...new Set(rows.map(r => r.kind))];
  const pick = (m, k) => rows.find(r => r.month === m && r.kind === k);
  const x0 = 60, x1 = 720, y0 = 150, y1 = 330, step = (x1 - x0) / months.length, bw = step * 0.62, mid = months.length / 2;
  const ymax = Math.ceil(Math.max(...months.map(m => pick(m, kinds.at(0)).pct + pick(m, kinds.at(1)).pct)) / 5) * 5;
  const y = v => y1 - v / ymax * (y1 - y0);
  const ticks = Array.from({length: ymax / 5 + 1}, (_, i) => i * 5);
  const accent = 'var(--cds-chart-categorical-1)', grey = 'var(--cds-chart-muted)';
  return <svg viewBox='0 0 760 380' role='img' aria-label='__TITLE__' fontSize='12'>
    <text data-claude-text-id='title' x='20' y='28' fontSize='17' fontWeight='600' fill='var(--cds-text-primary)'>__TITLE__</text>
    <text data-claude-text-id='subtitle' x='20' y='50' fill='var(--cds-text-secondary)'>Share of leak complaints in each month by what happened to them. Dashed line: average closed late in each half of the year.</text>
    <g data-claude-anchor='legend'>
      <rect x='20' y='64' width='12' height='12' fill={accent} /><text x='38' y='75' fill='var(--cds-text-primary)'>{kinds.at(0)}</text>
      <rect x='150' y='64' width='12' height='12' fill={grey} /><text x='168' y='75' fill='var(--cds-text-primary)'>{kinds.at(1)}</text>
    </g>
    <g data-claude-anchor='y-axis'>{ticks.map(t => <g key={t}><line x1={x0} x2={x1} y1={y(t)} y2={y(t)} stroke='var(--cds-chart-grid)' /><text x={x0 - 8} y={y(t) + 4} textAnchor='end' fill='var(--cds-text-secondary)'>{`${t}%`}</text></g>)}</g>
    <g data-claude-anchor='bars'>{months.map((m, i) => { const a = pick(m, kinds.at(0)), b = pick(m, kinds.at(1)), cx = x0 + step * i + step / 2; return <g key={m}>
      <rect x={cx - bw / 2} y={y(a.pct)} width={bw} height={y1 - y(a.pct)} fill={accent} {...datum(a, 'pct')}><title>{`${m}: ${a.kind} ${a.pct.toFixed(1)}% of leak complaints`}</title></rect>
      <rect x={cx - bw / 2} y={y(a.pct + b.pct)} width={bw} height={y(a.pct) - y(a.pct + b.pct)} fill={grey} {...datum(b, 'pct')}><title>{`${m}: ${b.kind} ${b.pct.toFixed(1)}% of leak complaints`}</title></rect>
      <text x={cx} y={y1 + 18} textAnchor='middle' fontSize='11' fill='var(--cds-text-secondary)'>{m}</text>
    </g>; })}</g>
    <g data-claude-anchor='half-year-averages'>{halves.map((h, hi) => { const xa = x0 + step * mid * hi + 6, xb = x0 + step * mid * (hi + 1) - 6; return <g key={h.half}>
      <line x1={xa} x2={xb} y1={y(h.late_pct)} y2={y(h.late_pct)} stroke='var(--cds-text-primary)' strokeWidth='1.75' strokeDasharray='5 3' {...datum(h, 'late_pct')}><title>{`${h.from} to ${h.to}: closed late ${h.late_pct.toFixed(1)}% on average`}</title></line>
      <text x={(xa + xb) / 2} y={y0 - 28} textAnchor='middle' fontWeight='600' fill='var(--cds-text-primary)'>{`${h.from} to ${h.to}`}</text>
      <text x={(xa + xb) / 2} y={y0 - 12} textAnchor='middle' fill='var(--cds-text-primary)' {...datum(h, 'late_pct')}>{`closed late: ${h.late_pct.toFixed(1)}% on average`}</text>
    </g>; })}</g>
    <line x1={x0 + step * mid} x2={x0 + step * mid} y1={y0 - 40} y2={y1} stroke='var(--cds-chart-axis)' strokeDasharray='2 3' />
  </svg>;
}}</claude.Visualize>;
