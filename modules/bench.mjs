const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;' }[c]));
export function benchSVG(state, selected = 'A1', hero = false) {
  const wells = state?.wells || {};
  let plate = '';
  for (let r = 0; r < 2; r++) for (let c = 0; c < 6; c++) {
    const id = `${r ? 'B' : 'A'}${c + 1}`, w = wells[id] || { volume: 0 };
    const x = 211 + c * 43 + r * 17, y = 227 + r * 37;
    const color = w.volume > 0 ? '#83b9ee' : '#d4e0ed';
    plate += `<g data-well="${id}" role="button" aria-label="Select well ${id}, ${w.volume} microliters" tabindex="0"><ellipse cx="${x}" cy="${y}" rx="15" ry="10" fill="#f6faff" stroke="#b7c8da"/><ellipse cx="${x}" cy="${y+1}" rx="11" ry="6.5" fill="${color}" opacity="${w.volume ? .5 + Math.min(w.volume / 600, .5) : .6}"/><ellipse class="${selected===id?'selected-well':''}" cx="${x}" cy="${y}" rx="15" ry="10" fill="transparent" stroke="transparent"/><text x="${x}" y="${y+22}" text-anchor="middle" font-size="8" fill="#7187a1">${id}</text></g>`;
  }
  const stock = (id,x,color,label) => `<g data-well="${id}" role="button" aria-label="Select ${id}" tabindex="0"><ellipse cx="${x}" cy="250" rx="27" ry="9" fill="#38506c" opacity=".08"/><path d="M${x-17} 170v60q0 14 34 0v-60z" fill="#d7e8f7" stroke="#a4bace"/><path d="M${x-16} 198v31q0 12 32 0v-31q-16 9-32 0z" fill="${color}" opacity=".8"/><ellipse cx="${x}" cy="170" rx="17" ry="6" fill="#e9f3fc" stroke="#9bb3cb"/><rect x="${x-19}" y="161" width="38" height="10" rx="3" fill="${id==='S1'?'#2f70b6':'#8ca6be'}"/><rect x="${x-14}" y="207" width="28" height="17" rx="2" fill="white" opacity=".9"/><text x="${x}" y="219" text-anchor="middle" font-size="9" font-weight="600" fill="#3c5b7d">${id}</text><text x="${x}" y="272" text-anchor="middle" font-size="9" fill="#6d839e">${label}</text><text x="${x}" y="285" text-anchor="middle" font-size="8" fill="#96a5b7">${wells[id]?.volume ?? 0} µL</text></g>`;
  const fault = state?.reader?.fault, suffix = hero ? 'h' : '';
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 780 365" role="img" aria-label="Laboratory workbench with sample tubes, a twelve-well plate, a pipette and an optical reader"><defs><linearGradient id="desk${suffix}" x2="0" y2="1"><stop stop-color="#f9fcff"/><stop offset="1" stop-color="#dde8f5"/></linearGradient><linearGradient id="body${suffix}" x2="1" y2="1"><stop stop-color="#eef4fb"/><stop offset="1" stop-color="#c5d6e9"/></linearGradient><filter id="shadow${suffix}"><feGaussianBlur stdDeviation="10"/></filter><pattern id="grid${suffix}" width="25" height="13" patternUnits="userSpaceOnUse" patternTransform="skewX(-35)"><path d="M25 0H0v13" fill="none" stroke="#b5c6da" stroke-width=".6" opacity=".2"/></pattern></defs>
    <ellipse cx="395" cy="303" rx="310" ry="32" fill="#7c94b0" opacity=".1" filter="url(#shadow${suffix})"/>
    <path d="M42 163 567 129 751 265 228 330Z" fill="url(#desk${suffix})" stroke="#d2ddeb"/><path d="M42 163 228 330 751 265v11L228 343 42 175Z" fill="#cbd9e9"/><path d="M42 163 567 129 751 265 228 330Z" fill="url(#grid${suffix})"/>
    <path d="M175 201 466 201 510 295 196 295Z" fill="#a9bed8"/><path d="M175 194 466 194 510 286 196 286Z" fill="#edf4fc" stroke="#9fb8d3"/><path d="M196 286v9h314v-9" fill="#b9cce1"/>
    ${plate}${stock('S1',90,'#72abe9','SAMPLE STOCK')}${stock('B0',142,'#c3e3f5','BUFFER')}
    <g><path d="M518 131 565 108 712 142 661 169Z" fill="#e3edf8" stroke="#afc3db"/><path d="M518 131v110l143 37V169Z" fill="url(#body${suffix})" stroke="#adbed3"/><path d="m661 169 51-27v110l-51 26Z" fill="#b6cbe3" stroke="#a5bad2"/><path d="m532 139 115 28v43l-115-28Z" fill="#142b48"/><path d="m541 148 96 23v25l-96-23Z" fill="#1e4a7d"/><path d="m540 152 22 5m-22 4 34 8m-34-2 19 5" stroke="#60a9ee" stroke-width="2"/><circle cx="637" cy="224" r="4" fill="${fault?'#eba646':'#43a68c'}"/><path d="m533 209 72 18v25l-72-18Z" fill="#adbfD5"/><path d="m540 219 57 14" stroke="#f0f6ff" stroke-width="2"/><text x="550" y="298" font-size="10" fill="#6a829f">OPTICAL READER</text><text x="550" y="312" font-size="8" fill="#96a5b7">0.05–0.95 AU</text></g>
    <g transform="translate(407 53) rotate(24)"><path d="M-9 2h18v57l-5 12h-8l-5-12Z" fill="#f4f8fd" stroke="#a0b8d1"/><rect x="-12" y="-1" width="24" height="10" rx="4" fill="#2c6bb6"/><rect x="-5" y="19" width="10" height="18" rx="2" fill="#bbd4ef"/><path d="m-4 71 2 43h4l2-43" fill="#abc7e6" stroke="#8da8c8"/><path d="m-1 114 1 12 1-12" fill="#78a5d1"/></g>
    <text x="235" y="327" font-size="9" fill="#8c9fb6">12-WELL ASSAY PLATE</text></svg>`;
}
export function chartSVG(readings) {
  const valid = readings.filter(r => r.status === 'VALID');
  const grid = [0,.5,1].map(v => `<path d="M34 ${72-v*56}H620" stroke="#e8eef5" stroke-dasharray="3 4"/><text x="25" y="${75-v*56}" text-anchor="end" fill="#94a2b5" font-size="9">${v.toFixed(1)}</text>`).join('');
  const points = valid.map((r,i) => {const x=65+i*52,y=72-r.absorbance*56;return `<circle cx="${x}" cy="${y}" r="4" fill="#125bea"/><text x="${x}" y="87" text-anchor="middle" fill="#94a2b5" font-size="9">${r.well}</text>`;}).join('');
  const path = valid.map((r,i)=>`${i?'L':'M'}${65+i*52} ${72-r.absorbance*56}`).join(' ');
  return `<svg viewBox="0 0 640 94" aria-label="Valid absorbance readings from zero to one AU">${grid}<path d="${esc(path)}" fill="none" stroke="#125bea" stroke-width="1.5" opacity=".5"/>${points}${!readings.length?'<text x="340" y="47" fill="#a5b1c1" font-size="10" text-anchor="middle">Waiting for the first measurement</text>':''}</svg>`;
}
