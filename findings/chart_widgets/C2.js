export default () => <claude.Visualize data-claude-component='worst-vs-rest-monthly' sources={{rows:{kind:'data', data:__ROWS__}}}>{({rows, datum}) => {
  const months = [...new Set(rows.map(r => r.month))], groups = [...new Set(rows.map(r => r.group))];
  const ser = g => rows.filter(r => r.group === g);
  const x0 = 60, x1 = 552, y0 = 96, y1 = 316;
  const ymax = Math.ceil(Math.max(...rows.map(r => r.miss_pct)) / 5) * 5;
  const x = i => x0 + i * (x1 - x0) / (months.length - 1), y = v => y1 - v / ymax * (y1 - y0);
  const ticks = Array.from({length: Math.floor(ymax / 10) + 1}, (_, i) => i * 10);
  const accent = 'var(--cds-chart-categorical-1)', grey = 'var(--cds-chart-muted)';
  const colour = g => g === groups.at(0) ? accent : grey;
  return <svg viewBox='0 0 760 360' role='img' aria-label='__TITLE__' fontSize='12'>
    <text data-claude-text-id='title' x='20' y='28' fontSize='17' fontWeight='600' fill='var(--cds-text-primary)'>__TITLE__</text>
    <text data-claude-text-id='subtitle' x='20' y='50' fill='var(--cds-text-secondary)'>Share of leak complaints that missed the target, by month registered.</text>
    <g data-claude-anchor='y-axis'>{ticks.map(t => <g key={t}><line x1={x0} x2={x1} y1={y(t)} y2={y(t)} stroke='var(--cds-chart-grid)' /><text x={x0 - 8} y={y(t) + 4} textAnchor='end' fill='var(--cds-text-secondary)'>{`${t}%`}</text></g>)}</g>
    <g data-claude-anchor='x-axis'>{months.map((m, i) => <text key={m} x={x(i)} y={y1 + 20} textAnchor='middle' fontSize='11' fill='var(--cds-text-secondary)'>{m}</text>)}</g>
    {groups.map(g => <g key={g} data-claude-anchor={g === groups.at(0) ? 'series-worst-zones' : 'series-other-zones'}>
      <path d={ser(g).map((r, i) => `${i ? 'L' : 'M'}${x(i)},${y(r.miss_pct)}`).join(' ')} fill='none' stroke={colour(g)} strokeWidth={g === groups.at(0) ? 3 : 2.5} />
      {ser(g).map((r, i) => <circle key={r.month} cx={x(i)} cy={y(r.miss_pct)} r='3.5' fill={colour(g)} {...datum(r, 'miss_pct')}><title>{`${r.group}, ${r.month}: ${r.miss_pct.toFixed(1)}% of ${r.n} leak complaints missed the target`}</title></circle>)}
      <text x={x(months.length - 1) + 12} y={y(ser(g).at(-1).miss_pct) + 4} fontWeight='600' fill='var(--cds-text-primary)'>{`${g} ${ser(g).at(-1).miss_pct.toFixed(1)}%`}</text>
    </g>)}
  </svg>;
}}</claude.Visualize>;
