"""Phase LI — C: EKG geçici dosya güvenliği (ecg_af.py: tempfile.mkdtemp(prefix='hr_af_') + finally silme).

Her senaryodan sonra sistem temp dizininde hr_af_* klasörü KALMAMALI: (a) başarılı analiz, (b) bozuk/eksik .dat veya .hea,
(c) Octave zaman aşımı (gerçek süreç, düşürülmüş süre; ayrıca sahte TimeoutExpired), (d) beklenmeyen hata, (e) 1 MB üstü yükleme.
Testler klasörün gerçekten OLUŞTUĞUNU da doğrular (yoksa "kalmadı" denetimi boşuna geçerdi).
E: Ollama kapalıyken temel tahmin akışı (form -> /predict, EKG -> /ecg/af) çalışır."""
import logging
import subprocess
import tempfile
from pathlib import Path

import pytest

from conftest import AF_ENV, LABS, base_person
from healthrisk_api.paths import V2

SAMPLES = V2 / 'app/frontend/public/samples'                       # açık PTB-XL örnekleri (depoda)
STEM = '00691_hr'
af_env = pytest.mark.requires_research_tree(*AF_ENV)


def _left():
    return sorted(Path(tempfile.gettempdir()).glob('hr_af_*'))


def _files():
    return (SAMPLES / f'{STEM}.hea').read_bytes(), (SAMPLES / f'{STEM}.dat').read_bytes()


@pytest.fixture
def created(monkeypatch):
    """mkdtemp çağrılarını izler; test sonunda oluşturulan hiçbir klasör ve yeni hr_af_* kalmadığını doğrular."""
    from healthrisk_api import ecg_af
    before, made, real = set(_left()), [], ecg_af.tempfile.mkdtemp

    def spy(*a, **k):
        d = real(*a, **k)
        made.append(Path(d))
        return d
    monkeypatch.setattr(ecg_af.tempfile, 'mkdtemp', spy)
    yield made
    assert [p for p in made if p.exists()] == []
    assert set(_left()) - before == set()


def _post(client, hea, dat, stem=STEM, age='61.5'):
    return client.post('/ecg/af', files={'header_file': (f'{stem}.hea', hea), 'signal_file': (f'{stem}.dat', dat)},
                       data={'age_years': age, 'sex': 'male'})


# ------------------------------------------------------------------ (a) başarılı analiz
@af_env
@pytest.mark.slow
def test_temp_removed_after_success_and_no_values_in_logs(client, created, caplog, capsys):
    caplog.set_level(logging.DEBUG)
    r = _post(client, *_files())
    assert r.status_code == 200 and r.json()['result']['status'] == 'OK'
    assert len(created) == 1 and created[0].name.startswith('hr_af_')
    feats = r.json()['result']['pipeline']['features_ms']
    out = capsys.readouterr()
    text = caplog.text + out.out + out.err
    for m in ['61.5'] + [repr(v) for v in feats.values() if isinstance(v, float) and len(repr(v)) >= 5]:
        assert m not in text, m                                    # sağlık değerleri: DEBUG dahil hiçbir düzeyde yok
    # Yüklenen dosya ADI: yalnız DEBUG'da fsspec (wfdb'nin dosya açıcısı) yazar; sunucu INFO düzeyinde çalışır (run_server.py).
    prod = ' '.join(x.getMessage() for x in caplog.records if x.levelno >= logging.INFO) + out.out + out.err
    assert STEM not in prod


# ------------------------------------------------------------------ (b) bozuk / eksik dosya
def _bad(kind):
    hea, dat = _files()
    lines = hea.decode('ascii').splitlines()
    if kind == 'dat_kesik':
        return hea, dat[:1000]
    if kind == 'dat_bos':
        return hea, b''
    if kind == 'hea_bozuk_kazanc':                                 # ön kontrolden geçer, WFDB okurken bozulur
        return '\n'.join([lines[0]] + [x.replace('16', 'zz', 1) for x in lines[1:]]).encode(), dat
    if kind == 'hea_eksik_lead':                                   # 11 lead
        h = lines[0].split()
        h[1] = '11'
        return '\n'.join([' '.join(h)] + lines[1:12]).encode(), dat
    if kind == 'hea_sinyal_satiri_yok':
        return lines[0].encode(), dat
    if kind == 'hea_bos':
        return b'', dat
    raise KeyError(kind)


@af_env
@pytest.mark.parametrize('kind,makes_dir', [('dat_kesik', True), ('dat_bos', True), ('hea_bozuk_kazanc', True), ('hea_eksik_lead', True),
                                            ('hea_sinyal_satiri_yok', False), ('hea_bos', False)])
def test_temp_removed_after_bad_files(client, created, kind, makes_dir):
    r = _post(client, *_bad(kind))
    assert r.status_code == 200 and r.json()['result']['status'] == 'ABSTAIN', r.text[:300]
    assert len(created) == int(makes_dir)                          # başlık ön kontrolünde dönenler hiç klasör açmaz


def test_missing_signal_file_rejected_without_temp(client, created):
    r = client.post('/ecg/af', files={'header_file': (f'{STEM}.hea', _files()[0])}, data={'age_years': '61', 'sex': 'male'})
    assert r.status_code == 422 and created == []


# ------------------------------------------------------------------ (c) zaman aşımı
def _octave_pids():
    out = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq octave-cli.exe', '/FO', 'CSV', '/NH'], capture_output=True, text=True).stdout
    return {x.split('","')[1] for x in out.splitlines() if x.startswith('"octave-cli')}


@af_env
@pytest.mark.slow
def test_temp_removed_after_real_octave_timeout(client, service, created, monkeypatch):
    """Gerçek Octave süreci 60 sn yerine 3 sn'de kesilir; süreç de klasör de kalmaz."""
    real, seen, pids = service.af.module.run_ecgdeli, [], _octave_pids()

    def short(sig, workdir, tag, timeout):
        st = real(sig, workdir, tag, timeout=3)
        seen.append((st, (Path(workdir) / f'{tag}.log').read_bytes(), (Path(workdir) / f'{tag}_input.mat').exists()))
        return st
    monkeypatch.setattr(service.af.module, 'run_ecgdeli', short)
    r = _post(client, *_files())
    assert r.json()['result']['status'] == 'ABSTAIN'
    (st, log, had_input), = seen
    assert not st['delineation_completed'] and log.endswith(b'TIMEOUT') and had_input   # Octave gerçekten başladı ve kesildi
    assert len(created) == 1
    assert _octave_pids() - pids == set()


@af_env
def test_temp_removed_after_mocked_timeout(client, service, created, monkeypatch):
    def boom(cmd, **k):
        raise subprocess.TimeoutExpired(cmd, k.get('timeout'))
    monkeypatch.setattr(service.af.module.subprocess, 'run', boom)
    r = _post(client, *_files())
    assert r.json()['result']['status'] == 'ABSTAIN' and len(created) == 1


# ------------------------------------------------------------------ (d) beklenmeyen hata, (e) büyük yükleme
@af_env
def test_temp_removed_after_unexpected_error(client, service, created, monkeypatch, caplog):
    def boom(*a, **k):
        raise RuntimeError('GIZLI_DEGER_61.5')
    monkeypatch.setattr(service.af.module, 'run_ecgdeli', boom)
    r = _post(client, *_files())
    assert r.status_code == 500 and len(created) == 1
    assert 'GIZLI_DEGER' not in caplog.text and 'GIZLI_DEGER' not in r.text


def test_large_upload_leaves_nothing(client, created, monkeypatch, tmp_path):
    """> 1 MB yüklemede Starlette gövdeyi anonim geçici dosyaya taşır (SpooledTemporaryFile); istek bitince dosya kalmaz."""
    monkeypatch.setattr(tempfile, 'tempdir', str(tmp_path))
    r = _post(client, _files()[0], b'\x00' * (3 * 1024 * 1024))
    assert r.status_code == 413
    assert list(tmp_path.iterdir()) == []


# ------------------------------------------------------------------ E: asistan kapalıyken temel akış
@pytest.fixture
def ollama_down(monkeypatch):
    """Gerçek asistan nesnesi, dinlenmeyen bir porta yönlendirilir (Ollama çalışmıyor durumu)."""
    import socket
    from healthrisk_api import main
    s = socket.socket()
    s.bind(('127.0.0.1', 0))
    port = s.getsockname()[1]
    s.close()
    monkeypatch.setattr(main, '_ASSISTANT', None)
    a = main.get_assistant()
    monkeypatch.setattr(a.ollama, 'url', f'http://127.0.0.1:{port}')
    by = dict(main.STATS.by)                        # genel istek sayacı sonraki testlere sızmasın
    yield a
    main.STATS.by = by


def test_form_flow_works_with_assistant_down(client, ollama_down):
    h = client.get('/health').json()
    assert h['assistant']['enabled'] is False
    assert client.post('/assistant/ask', json={'question': 'HbA1c nedir?'}).status_code == 503
    f = base_person(**LABS, hba1c_pct=5.4)
    e = {m['model_id']: m['state'] for m in client.post('/eligibility', json={'fields': f}).json()['models']}
    assert e['fibrosis_final'] == e['osteo_final'] == 'READY'
    r = client.post('/predict', json={'fields': f})
    res = {x['model_id']: x for x in r.json()['results']}
    for m in ('fibrosis_final', 'osteo_final'):
        assert res[m]['status'] == 'OK' and res[m]['decision']['research_class'] in ('ESIK_USTU', 'ESIK_ALTI')


@af_env
@pytest.mark.slow
def test_ecg_flow_works_with_assistant_down(client, ollama_down, created):
    assert client.get('/health').json()['assistant']['enabled'] is False
    res = _post(client, *_files()).json()['result']
    assert res['status'] == 'OK' and res['decision']['research_class'] in ('ESIK_USTU', 'ESIK_ALTI')
