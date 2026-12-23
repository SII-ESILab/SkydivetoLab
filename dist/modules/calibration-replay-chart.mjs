// Draw only a replayed public observation, without unknown masses/true coefficients.
export function calibrationChartSVG(state){
 const standards=state.standards||{},fit=state.calibration;
 const x=c=>45+c/45*540,y=a=>180-a*160;
 const grid=[0,.5,1].map(a=>`<path d="M45 ${y(a)}H590" stroke="#e1e8f0"/><text x="35" y="${y(a)+4}" text-anchor="end" font-size="11" fill="#63758a">${a}</text>`).join('');
 const ticks=[0,10,20,30,40].map(c=>`<text x="${x(c)}" y="198" text-anchor="middle" font-size="11" fill="#63758a">${c}</text>`).join('');
 const line=fit?`<path d="M${x(5)} ${y(fit.intercept+fit.slope*5)}L${x(40)} ${y(fit.intercept+fit.slope*40)}" stroke="#278d7a" stroke-width="2"/>`:'';
 const dots=state.readings.filter(r=>Object.hasOwn(standards,r.well)&&r.status==='VALID')
  .map(r=>`<circle cx="${x(standards[r.well])}" cy="${y(r.absorbance)}" r="3" fill="#1260cf" opacity=".65"/>`).join('');
 return `<svg viewBox="0 0 640 225" role="img" style="height:190px" aria-label="Recorded reference concentration versus absorbance; fitted line includes intercept">${grid}${ticks}${line}${dots}<text x="315" y="220" text-anchor="middle" font-size="11" fill="#63758a">Reference concentration (µM)</text><text x="10" y="12" font-size="11" fill="#63758a">Absorbance (AU)</text></svg>`;
}
