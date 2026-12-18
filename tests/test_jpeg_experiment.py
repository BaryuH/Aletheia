"""Exercise threshold provenance and metrics in the JPEG experiment artifacts."""

import csv
import json

import pytest
import yaml
from PIL import Image

from aletheia.analyzers.jpeg_struct import experiment
from benchmarks.aggregate_results import rows


@pytest.mark.parametrize(('image', 'pixel', 'selection'), [(0, 1, 'validation'), (1, 0, None)])
def test_locked_variant_records_and_applies_each_threshold(tmp_path, image, pixel, selection):
    for folder in ('Au', 'Tp', 'masks'):
        (tmp_path / 'casia2' / folder).mkdir(parents=True)
    # Constant JPEG: ELA returns a zero score and zero heatmap. All pixels are labeled positive.
    Image.new('RGB', (32, 32)).save(tmp_path / 'casia2/Tp/edit.jpg')
    Image.new('L', (32, 32), 255).save(tmp_path / 'casia2/masks/edit.png')
    config = tmp_path / 'locked.yaml'
    config.write_text(yaml.safe_dump({'runtime': {'data_root': '.', 'output_dir': '.'},
                                      'thresholds': {'image': image, 'pixel': pixel}}), encoding='utf-8')
    out = tmp_path / 'outputs'
    argv = ['--dataset', 'casia2', '--variant', 'jpeg_ela', '--config', str(config),
            '--data-root', str(tmp_path), '--output-dir', str(out)]
    if selection:
        argv += ['--thresholds-chosen-on', selection]
    experiment.main(argv)
    report = json.loads(next(out.glob('*.json')).read_text(encoding='utf-8'))
    run_path, = out.glob('*/run.json')
    run = json.loads(run_path.read_text(encoding='utf-8'))
    assert report['thresholds'] == run['thresholds'] == {'image': image, 'pixel': pixel, 'chosen_on': selection}
    assert run['config'] == str(config) and run['variants'] == {'jpeg_ela': ['ela']}
    summary, = rows(out)
    assert (summary['analyzer'], summary['image_f1'], summary['pixel_f1']) == ('jpeg_ela', 1-image, 1-pixel)
    with run_path.with_name('samples.csv').open(encoding='utf-8', newline='') as stream:
        sample, = csv.DictReader(stream)
    assert sample['sample_id'] == 'casia2/Tp/edit.jpg' and float(sample['jpeg_ela.f1']) == 1-pixel
