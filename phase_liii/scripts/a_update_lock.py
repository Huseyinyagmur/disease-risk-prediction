"""Phase LIII-a — assistant_lock.json kb_index'i v3 olarak yeniden kilitler (gerekçeli). Sohbet modeli, gömme modeli,
seçenekler ve ollama_version alanı DEĞİŞMEZ. İdempotent."""
import hashlib, json
from pathlib import Path

V2 = Path(__file__).resolve().parents[2]
L = V2 / 'app/backend/assistant/assistant_lock.json'
M = V2 / 'app/backend/assistant/kb/index/manifest.json'
raw = L.read_bytes()
crlf = b'\r\n' in raw
s = raw.decode('utf8').replace('\r\n', '\n')
lock = json.loads(s)
assert json.dumps(lock, ensure_ascii=False, indent=1) + '\n' == s, 'biçim farklı'
new = hashlib.sha256(M.read_bytes()).hexdigest()
k = lock['kb_index']
if k['manifest_sha256'] != new:
    assert k['version'] == 'v2'
    k['v2_manifest_sha256'] = k['manifest_sha256']
    k['manifest_sha256'] = new
    k['version'] = 'v3'
    k['v3_reason'] = ('Phase LIII (2026-12-17, kullanıcı kararı): yalnız arayüz ad değişikliği "Karaciğer fibrozisi (sertleşme)" -> '
                      '"Karaciğer sertliği (LSM ≥ 8 kPa)" ve 8–12 kPa notu. 4 iç belge değişti; 5 parça yeniden gömüldü '
                      '(int_about bölümü 1.200 karakteri aşıp 2 parçaya bölündü). Metni değişmeyen 471 parçanın vektörü v2 '
                      'indeksten bayt düzeyinde korundu (phase_liii/scripts/a_build_kb_minimal.py). Sohbet/gömme modeli ve '
                      'seçenekler DEĞİŞMEDİ. İki kez üretildi, manifest SHA aynı.')
    k['v3_locked_utc'] = '2026-12-17'
    k['v3_embed_ollama_version'] = '0.40.22 (yalnız yeni 5 parça)'
out = json.dumps(lock, ensure_ascii=False, indent=1) + '\n'
L.write_bytes((out.replace('\n', '\r\n') if crlf else out).encode('utf8'))
print(json.dumps(k, ensure_ascii=False, indent=1))
