import test from 'node:test';
import assert from 'node:assert/strict';
import {edsCompositeCheck} from '../dist/modules/instrument-audit.mjs';

test('EDS composite requires both the actual output and a control click in this document',()=>{
 const output={title:'Composite',background:'url("/static/simulator/eds_simulator/images/simulator/microanalysis/composite.jpg")'};
 const clicked=[{type:'click',target:'btn-composite'}];
 assert.equal(edsCompositeCheck({...output,events:clicked}).success,true);
 assert.equal(edsCompositeCheck({...output,events:[]}).success,false);
 assert.equal(edsCompositeCheck({title:'BSE Image',background:'',events:clicked}).success,false);
 assert.equal(edsCompositeCheck({...output,background:'url("/Si-map.jpg")',events:clicked}).success,false);
});
