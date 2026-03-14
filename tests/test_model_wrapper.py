"""
A minimal test that ensures ModelWrapper routes to providers and returns normalized dict.
Run with: pytest tests/test_model_wrapper.py
"""
import os
import tempfile
import yaml
from src.model.wrapper import ModelWrapper

def _make_temp_cfg(tmpdir, key='sim_test'):
    cfg = {
        'models': {
            key: {
                'provider': 'simulated',
                'name': 'simulated-model'
            }
        }
    }
    cfg_path = tmpdir.join('model_config.yaml')
    cfg_path.write(yaml.dump(cfg))
    return str(cfg_path)

def test_simulated_model(tmp_path, monkeypatch):
    # create temp config file and point wrapper loader to it by overriding env/workdir
    cfg_dir = tmp_path / 'config'
    cfg_dir.mkdir()
    cfg_file = cfg_dir / 'model_config.yaml'
    cfg_file.write_text(yaml.dump({
        'models': {
            'test_sim': {'provider': 'simulated', 'name': 'test-sim-model'}
        }
    }))
    # monkeypatch current working dir to tmp_path so wrapper finds config at src/config
    monkeypatch.chdir(tmp_path)
    # create src/config path expected by loader
    (tmp_path / 'src' / 'config').mkdir(parents=True)
    (tmp_path / 'src' / 'config' / 'model_config.yaml').write_text(yaml.dump({
        'models': {
            'test_sim': {'provider': 'simulated', 'name': 'test-sim-model'}
        }
    }))
    mw = ModelWrapper('test_sim')
    out = mw.generate('Hello test')
    assert isinstance(out, dict)
    assert 'text' in out
    assert 'test-sim-model' in out['raw']['text'] or '[simulated' in out['raw']['text']
