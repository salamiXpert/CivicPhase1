export default () => <claude.Visualize data-claude-component='leak-complaints-per-month' sources={{rows:{kind:'data', data:__ROWS__}}}>{({rows, datum}) => {
  const x0 = 60, x1 = 720, y0 = 90, y1 = 300, step = (x1 - x0) / rows.length, bw = step * 0.62;
  const peak = Math.max(...rows.map(r => r.n)), ymax = Math.ceil(peak / 250) * 250;
  const y = v => y1 - v / ymax * (y1 - y0);
  const ticks = Array.from({length: ymax / 250 + 1}, (_, i) => i * 250);
  const accent = 'var(--cds-chart-categorical-1)', grey = 'var(--cds-chart-muted)';
  return <svg viewBox='0 0 760 340' role='img' aria-label='__TITLE__' fontSize='12'>
    <text data-claude-text-id='title' x='20' y='28' fontSize='17' fontWeight='600' fill='var(--cds-text-primary)'>__TITLE__</text>
    <text data-claude-text-id='subtitle' x='20' y='50' fill='var(--cds-text-secondary)'>Leak complaints registered in each month.</text>
    <g data-claude-anchor='y-axis'>{ticks.map(t => <g key={t}><line x1={x0} x2={x1} y1={y(t)} y2={y(t)} stroke='var(--cds-chart-grid)' /><text x={x0 - 8} y={y(t) + 4} textAnchor='end' fill='var(--cds-text-secondary)'>{t.toLocaleString('en-US')}</text></g>)}</g>
    <g data-claude-anchor='bars'>{rows.map((r, i) => { const cx = x0 + step * i + step / 2, key = r.n === peak; return <g key={r.month}>
      <rect x={cx - bw / 2} y={y(r.n)} width={bw} height={y1 - y(r.n)} fill={key ? accent : grey} {...datum(r, 'n')}><title>{`${r.month}: ${r.n.toLocaleString('en-US')} leak complaints`}</title></rect>
      {(key || i === 0 || i === rows.length - 1) ? <text x={cx} y={y(r.n) - 6} textAnchor='middle' fontWeight='600' fill='var(--cds-text-primary)' {...datum(r, 'n')}>{r.n.toLocaleString('en-US')}</text> : null}
      <text x={cx} y={y1 + 18} textAnchor='middle' fontSize='11' fill='var(--cds-text-secondary)'>{r.month}</text>
    </g>; })}</g>
  </svg>;
}}</claude.Visualize>;
