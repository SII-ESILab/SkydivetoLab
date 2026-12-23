"""Recompute the best possible table agreement from grouped coordinate counts."""
from pathlib import Path
import json

root = Path(__file__).resolve().parents[1]/'dist/research'
counts = json.loads((root/'eds-grid-20261220.json').read_bytes())['counts']
audit = json.loads((root/'eds-ambiguity-20261220.json').read_bytes())
assert len(counts)==len(audit)==12
for raw, row in zip(counts,audit):
    assert all(row[k]==v for k,v in raw.items())
    total = classes = mixed = ambiguous = minimum = observed = avoidable = 0
    for size, best, actual, tables, groups in row['hist']:
        assert 0<=actual<=best<=size and 1<=tables<=min(7,size)
        assert best+tables-1<=size<=best*tables and groups>0
        classes += groups
        total += size*groups
        observed += (size-actual)*groups
        minimum += (size-best)*groups
        avoidable += (best-actual)*groups
        if tables>1:
            mixed += groups
            ambiguous += size*groups
            if row['scale']==1000:
                assert size==2 and best==actual==1 and tables==2
    assert total==row['mappedInside'] and classes==row['classes']
    assert mixed==row['mixed'] and ambiguous==row['ambiguous']
    assert minimum==row['minimum'] and avoidable==row['avoidable']
    assert observed==row['loss']+row['change']==minimum+avoidable
    if row['scale']==1000:
        assert mixed==minimum==row['change'] and avoidable==row['loss']
    if row['scale']>=2000:
        assert classes==total and observed==0
    print(row['width'], row['scale'], 'pixels',total,'observed',observed,'minimum',minimum,'excess',avoidable)

