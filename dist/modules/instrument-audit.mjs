// Audited local output check. The original LabOSBench checker stays unchanged.
export function edsCompositeCheck({title,background,events}) {
  const clicked=events.some(e=>e.type==='click'&&e.target==='btn-composite');
  const displayed=title?.trim()==='Composite'&&/\/composite\.jpg(?:["')]|$)/.test(background||'');
  return {subtask_id:'A1',name:'Composite output displayed',success:clicked&&displayed,
    source:'SkydivetoLab eds-area-v1 local output check',
    evidence:{composite_control_clicked:clicked,map_title:title||'',background:background||''}};
}
