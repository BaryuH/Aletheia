import csv
import sqlite3

from benchmarks import fusion_robustness as bench


def test_validation_threshold_is_inclusive_and_ties_prefer_higher_cut():
    # Predicting one true positive or all four samples gives the same F1 (2/3).
    assert bench.threshold([(0.9, 1), (0.7, 0), (0.6, 0), (0.4, 1), (None, 1)]) == 0.9
    assert bench.threshold([(0.4, 1), (0.4, 0)]) == 0.4
    assert bench.threshold([(None, 1), (0.7, 0)]) is None


def test_robustness_keeps_abstentions_separate_from_paired_performance(tmp_path, monkeypatch):
    monkeypatch.setattr(bench, 'DATASETS', ['ds'])
    monkeypatch.setattr(bench, 'manifest', lambda ds, split: (None, dict.fromkeys(['a','b','c'])))
    monkeypatch.setattr(bench, 'list_profiles', lambda: ('none','jpeg_recompress'))
    with sqlite3.connect(':memory:') as db:
        db.execute('create table scores(dataset,split,profile,sid,label,j,c,a)')
        for profile, scores in [('none', (None, 0.2, 0.7)), ('jpeg_recompress',(0.1, None, 0.4))]:
            db.executemany('insert into scores values (?,?,?,?,?,?,?,?)', [('ds','test',profile,sid,l,s,0.5,0.6) for sid,l,s in zip('abc',[0,0,1],scores)])
        assert bench.summarize(db,tmp_path,{'ds':{m:{'threshold':0.5,'origin':'validation'} for m in bench.METHODS}})==(5,5)
    with (tmp_path/'robustness.csv').open() as f: row=next(r for r in csv.DictReader(f) if r['method']=='jpeg_struct')
    assert (row['scored'],row['abstained'],row['paired_n'],row['delta_scored'])==('2','1','1','0')
    assert row['paired_delta_auc']=='' and float(row['paired_delta_accuracy'])==-1
