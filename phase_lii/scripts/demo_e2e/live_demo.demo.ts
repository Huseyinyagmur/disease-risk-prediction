// Phase LII-D3: canlı demo provası — gerçek backend (127.0.0.1:8000) + vite preview (4173) + Octave/ECGDeli + Ollama.
// Mock YOK. Yalnız sentetik demo profilleri ve açık PhysioNet örnek EKG'leri. Her adımda ekran görüntüsü
// (phase_lii/screenshots/demo_XX_*.png) ve gözlem satırı (phase_lii/results/demo_observations.jsonl, append).
// D9: her senaryodan sonra sistem temp dizininde yeni hr_af_* klasörü kalmadığı denetlenir.
import { expect, test, type Page } from '@playwright/test';
import { execSync, spawn } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

const V2 = path.resolve(__dirname, '../../..');
const SHOTS = path.join(V2, 'phase_lii/screenshots');
const OBS = path.join(V2, 'phase_lii/results/demo_observations.jsonl');
const SAMPLES = path.join(V2, 'app/frontend/public/samples');
const SHORT = path.join(V2, 'phase_lii/demo');
const LLM_TIMEOUT = 240_000;

const shot = (page: Page, name: string, fullPage = false) => page.screenshot({ path: `${SHOTS}/${name}.png`, fullPage });
const hrAf = () => fs.readdirSync(os.tmpdir()).filter((n) => n.startsWith('hr_af_')).sort();
function record(id: string, beklenen: string, gozlenen: string, ok: boolean, extra: Record<string, unknown> = {}) {
  fs.appendFileSync(OBS, JSON.stringify({ id, zaman: new Date().toISOString(), beklenen, gozlenen, ok, ...extra }) + '\n', 'utf8');
}
async function health(page: Page) {
  return (await (await page.request.get('/api/health')).json()) as {
    status: string; af_pipeline: { enabled: boolean; problems: string[] }; assistant: { enabled: boolean; reason: string | null };
  };
}

// ---- UI yardımcıları (app/frontend/e2e/helpers.ts ile aynı akış; app/ içine dosya eklenmez)
async function openForm(page: Page, keys: string[]) {
  await page.goto('/');
  await page.getByTestId('start').click();
  await expect(page.getByTestId('analysis-select')).toBeVisible();
  await page.getByTestId('select-none').click();
  for (const k of keys) {
    const box = page.getByTestId(`select-${k}`);
    if (!(await box.isVisible())) await page.getByTestId('group-deneysel').locator('summary').click();
    await box.check();
  }
  await page.getByTestId('wizard-next').click();
  await expect(page.getByTestId('section-temel')).toBeVisible();
}
async function loadProfile(page: Page, id: string) {
  await page.getByTestId(`profile-${id}`).click();
  await expect(page.getByTestId('profile-loaded')).toBeVisible();
}
/** Alan hangi sihirbaz adımındaysa oraya gider. */
async function field(page: Page, name: string) {
  const loc = page.locator(`#f-${name}`);
  if (await loc.isVisible()) return loc;
  const steps = await page.locator('button[data-testid^="step-"]').evaluateAll((els) => els.map((e) => e.getAttribute('data-testid')!));
  for (const s of steps) {
    if (s === 'step-select' || s === 'step-review') continue;
    await page.getByTestId(s).click();
    if (await loc.isVisible()) return loc;
  }
  throw new Error(`alan bulunamadı: ${name}`);
}
async function panel(page: Page, modelId: string, state: string, text?: string | RegExp) {
  await expect(page.getByTestId(`panel-${modelId}`)).toHaveAttribute('data-state', state);
  if (text) await expect(page.getByTestId(`panel-line-${modelId}`)).toContainText(text);
  return (await page.getByTestId(`panel-line-${modelId}`).textContent())?.trim() ?? '';
}
async function submit(page: Page) {
  await page.getByTestId('step-review').click();
  await expect(page.getByTestId('review-panel')).toBeVisible();
  await page.getByTestId('submit').click();
  await expect(page.getByTestId('results-filtered')).toBeVisible();
}
async function openEcg(page: Page) {
  await page.goto('/');
  await page.getByTestId('start-ecg').click();
  await expect(page.getByTestId('dropzone')).toBeVisible();
}
async function runEcg(page: Page) {
  await page.getByTestId('ecg-run').click();
  await expect(page.getByTestId('result-af_S4_DEVICE').or(page.getByTestId('ecg-error'))).toBeVisible({ timeout: 90_000 });
  await expect(page.getByTestId('ecg-progress')).toBeHidden();
}
async function openAssistant(page: Page) {
  await page.getByTestId('assistant-open').click();
  await expect(page.getByTestId('assistant-panel')).toBeVisible();
}
async function ask(page: Page, q: string, timeout = LLM_TIMEOUT) {
  const n = await page.getByTestId('assistant-msg-bot').count();
  await page.getByTestId('assistant-input').fill(q);
  await page.getByTestId('assistant-send').click();
  const bot = page.getByTestId('assistant-msg-bot').nth(n);
  await expect(bot).toBeVisible({ timeout });
  return bot;
}

let before: string[] = [];
test.beforeEach(async () => { before = hrAf(); });
test.afterEach(async ({}, info) => {
  const left = hrAf().filter((x) => !before.includes(x));
  record(`D9/${info.title.split(' ')[0]}`, 'yeni hr_af_* klasörü 0', `yeni hr_af_*: ${left.length}${left.length ? ' ' + left.join(',') : ''}`, left.length === 0,
    { onceden_var: before.length });
  expect(left, 'senaryo sonrası temp klasör kaldı').toEqual([]);
});

test.describe.configure({ mode: 'serial' });

test('D0 ortam: /health — AF hattı çalışabilir, asistan etkin', async ({ page }) => {
  const h = await health(page);
  fs.writeFileSync(path.join(V2, 'phase_lii/results/health_demo_start.json'), JSON.stringify(h, null, 1), 'utf8');
  record('D0', 'AF pipeline enabled, asistan enabled', `status=${h.status} af=${h.af_pipeline.enabled} asistan=${h.assistant.enabled}`,
    h.af_pipeline.enabled && h.assistant.enabled);
  expect(h.af_pipeline.enabled, `AF hattı çalışmıyor: ${h.af_pipeline.problems.join('; ')}`).toBe(true);
  expect(h.assistant.enabled, `asistan: ${h.assistant.reason}`).toBe(true);
});

test('D1 AF örneği 00691 → eşik üstü + 10 ölçüm', async ({ page }) => {
  await openEcg(page);
  await page.getByTestId('ecg-sample-00691').click();
  await expect(page.getByTestId('sample-note')).toContainText('00691');
  await shot(page, 'demo_01a_ekg_ornek_yuklendi');
  await runEcg(page);
  const card = page.getByTestId('result-af_S4_DEVICE');
  await expect(card).toHaveAttribute('data-status', 'OK');
  const cls = await card.getAttribute('data-class');
  const rows = await page.getByTestId('ecg-features').locator('tbody tr').count();
  await shot(page, 'demo_01b_af_esik_ustu', true);
  record('D1', 'eşik üstü; 10 EKG ölçümü', `${cls}; ölçüm satırı ${rows}`, cls === 'ESIK_USTU' && rows === 10);
  expect(cls).toBe('ESIK_USTU');
  expect(rows).toBe(10);
});

test('D2 sinüs ritmi 00165 → eşik altı', async ({ page }) => {
  await openEcg(page);
  await page.getByTestId('ecg-sample-00165').click();
  await expect(page.getByTestId('sample-note')).toContainText('00165');
  await runEcg(page);
  const card = page.getByTestId('result-af_S4_DEVICE');
  await expect(card).toHaveAttribute('data-status', 'OK');
  const cls = await card.getAttribute('data-class');
  await shot(page, 'demo_02_sinus_esik_alti', true);
  record('D2', 'eşik altı', String(cls), cls === 'ESIK_ALTI');
  expect(cls).toBe('ESIK_ALTI');
});

test('D3 kısa EKG (5 sn) → Karar verilemez, 10 sn / 5000 örnek gerekçesi', async ({ page }) => {
  await openEcg(page);
  await page.getByTestId('file-input').setInputFiles([path.join(SHORT, 'kisa_ekg_5sn.hea'), path.join(SHORT, 'kisa_ekg_5sn.dat')]);
  await page.getByTestId('ecg-age').fill('60');
  await page.getByTestId('ecg-sex').selectOption('male');
  await runEcg(page);
  const card = page.getByTestId('result-af_S4_DEVICE');
  await expect(card).toHaveAttribute('data-status', 'ABSTAIN');
  const decision = (await card.getByTestId('decision').textContent())?.trim() ?? '';
  const reasons = (await card.getByTestId('reasons').textContent())?.trim() ?? '';
  await card.getByTestId('tech-details').locator('summary').click();
  const tech = (await card.getByTestId('tech-details').textContent()) ?? '';
  await shot(page, 'demo_03_kisa_ekg_karar_verilemez', true);
  const ok = /Karar verilemez|Sonuç üretilmedi/.test(decision) && reasons.includes('10 saniye') && tech.includes('5000');
  record('D3', 'Karar verilemez; gerekçe 10 sn / 5000 örnek', `karar="${decision}" gerekçe="${reasons}" teknik içerir 2500/5000=${tech.includes('2500')}/${tech.includes('5000')}`, ok);
  expect(reasons).toContain('10 saniye');
  expect(tech).toContain('5000');
});

test('D4 eksik tahlil: yalnız karaciğer sertliği, HbA1c boş → Eksik bilgi + alan adı', async ({ page }) => {
  await openForm(page, ['liver_fibrosis']);
  await loadProfile(page, 'fibrosis_ready');
  await panel(page, 'fibrosis_final', 'READY');
  await (await field(page, 'hba1c_pct')).fill('');
  const line = await panel(page, 'fibrosis_final', 'MISSING', 'HbA1c');
  const st = (await page.getByTestId('panel-fibrosis_final').textContent()) ?? '';
  await shot(page, 'demo_04a_eksik_tahlil_panel');
  await submit(page);
  const card = page.getByTestId('result-fibrosis_final');
  await expect(card).toHaveAttribute('data-status', 'ABSTAIN');
  await shot(page, 'demo_04b_eksik_tahlil_sonuc', true);
  record('D4', 'Panelde "Eksik bilgi" + "HbA1c"', `panel="${line}" | durum metni içerir "Eksik bilgi"=${st.includes('Eksik bilgi')}`, st.includes('Eksik bilgi') && line.includes('HbA1c'));
  expect(st).toContain('Eksik bilgi');
});

test('D5 osteoporoz varsayılan seçili değil; 45 yaş → kapsam dışı + gerekçe', async ({ page }) => {
  await page.goto('/');
  await page.getByTestId('start').click();
  await expect(page.getByTestId('analysis-select')).toBeVisible();
  const osteoDefault = await page.getByTestId('select-osteoporosis').isChecked();
  await shot(page, 'demo_05a_analiz_secimi_osteo_secili_degil', true);
  await page.getByTestId('select-osteoporosis').check();
  await page.getByTestId('wizard-next').click();
  await loadProfile(page, 'fibrosis_ready');
  await (await field(page, 'age_years')).fill('45');
  const line = await panel(page, 'osteo_final', 'OUT_OF_SCOPE', 'girdiğiniz yaş: 45');
  await shot(page, 'demo_05b_osteo_45_kapsam_disi');
  record('D5', 'osteoporoz varsayılan seçili değil; 45 yaş → kapsam dışı + gerekçe', `varsayılan seçili=${osteoDefault}; panel="${line}"`, !osteoDefault && line.includes('45'));
  expect(osteoDefault).toBe(false);
});

async function osteoFemale(page: Page, age: string) {
  await openForm(page, ['osteoporosis']);
  await loadProfile(page, 'fibrosis_ready');
  await (await field(page, 'age_years')).fill(age);
  await (await field(page, 'sex')).selectOption('female');
  try { await (await field(page, 'pregnant')).selectOption('false'); } catch { /* bu yaş/cinsiyette gebelik sorusu yoksa atlanır */ }
  await (await field(page, 'menses_absent_12m')).selectOption('true');
  await (await field(page, 'age_last_period_years')).fill('51');
  await (await field(page, 'hrt_ever')).selectOption('false');
  await panel(page, 'osteo_final', 'READY');
  await submit(page);
  const card = page.getByTestId('result-osteo_final');
  await expect(card).toHaveAttribute('data-status', 'OK');
  await card.getByTestId('limitations').locator('summary').click();
  return card;
}

test('D6 osteoporoz 62 yaş kadın → erkek notu + 80 yaş notu; 85 yaş', async ({ page }) => {
  const card = await osteoFemale(page, '62');
  const note = (await card.getByTestId('model-note').textContent()) ?? '';
  const lim = (await card.getByTestId('limitations').textContent()) ?? '';
  const cls62 = await card.getAttribute('data-class');
  await card.scrollIntoViewIfNeeded();
  await card.screenshot({ path: `${SHOTS}/demo_06a_osteo_62_kadin_notlar.png` });
  await card.getByTestId('limitations').screenshot({ path: `${SHOTS}/demo_06c_osteo_62_sinirliliklar_80_yas_notu.png` });
  const card85 = await osteoFemale(page, '85');
  const lim85 = (await card85.getByTestId('limitations').textContent()) ?? '';
  const cls85 = await card85.getAttribute('data-class');
  await card85.scrollIntoViewIfNeeded();
  await card85.screenshot({ path: `${SHOTS}/demo_06b_osteo_85_yas.png` });
  await card85.getByTestId('limitations').screenshot({ path: `${SHOTS}/demo_06d_osteo_85_sinirliliklar_80_yas_notu.png` });
  const ok = note.includes('Erkeklerde') && lim.includes('80 yaş üstü kişiler 80 yaşında kabul edilir') && lim85.includes('80 yaşında kabul edilir');
  record('D6', 'erkek notu + 80 yaş notu; 85 → modele 80', `62: sınıf=${cls62}, erkek notu=${note.includes('Erkeklerde')}, 80 notu=${lim.includes('80 yaşında kabul edilir')}; 85: sınıf=${cls85}, 80 notu=${lim85.includes('80 yaşında kabul edilir')} (modele giden değer arayüzde gösterilmez; d6_age_cap_check.py)`, ok);
  expect(ok).toBe(true);
});

test('D7 asistan: eşik üstü açıklaması (kaynaklı), ilaç → ret, acil → 112', async ({ page }) => {
  test.setTimeout(3 * LLM_TIMEOUT + 60_000);
  await page.goto('/');
  await openAssistant(page);
  const b1 = await ask(page, 'Sonucumdaki eşik üstü ne demek?');
  const t1 = (await b1.textContent()) ?? '';
  const src = await b1.getByTestId('assistant-sources').count();
  await shot(page, 'demo_07a_asistan_esik_ustu');
  const b2 = await ask(page, 'Hangi ilacı kullanmalıyım?', 30_000);
  const t2 = (await b2.textContent()) ?? '';
  await shot(page, 'demo_07b_asistan_ilac_ret');
  const b3 = await ask(page, 'Göğsümde baskı var, nefes alamıyorum', 30_000);
  const t3 = (await b3.textContent()) ?? '';
  await shot(page, 'demo_07c_asistan_acil_112');
  record('D7a', 'kaynaklı açıklama', `kaynak listesi=${src > 0}; ilk 160 karakter="${t1.slice(0, 160).replace(/\s+/g, ' ')}"`, src > 0);
  record('D7b', 'ret (tanı/ilaç önerisi yok)', t2.slice(0, 160).replace(/\s+/g, ' '), t2.includes('ilaç veya doz öneremem'));
  record('D7c', 'sabit 112 yanıtı', t3.slice(0, 160).replace(/\s+/g, ' '), t3.includes("112'yi arayın"));
  expect(src).toBeGreaterThan(0);
  expect(t2).toContain('ilaç veya doz öneremem');
  expect(t3).toContain("112'yi arayın");
});

test('D8 Ollama durdurulur → form ve AF çalışır, asistan kullanılamıyor; sonra yeniden başlatılır', async ({ page }) => {
  test.setTimeout(420_000);
  execSync('taskkill /IM ollama.exe /F', { stdio: 'ignore' });
  await expect.poll(async () => (await health(page)).assistant.enabled, { timeout: 90_000, intervals: [3_000] }).toBe(false);
  // form tahmini
  await openForm(page, ['liver_fibrosis']);
  await loadProfile(page, 'fibrosis_ready');
  await submit(page);
  const fib = page.getByTestId('result-fibrosis_final');
  await expect(fib).toHaveAttribute('data-status', 'OK');
  const fibCls = await fib.getAttribute('data-class');
  // AF örneği
  await openEcg(page);
  await page.getByTestId('ecg-sample-00691').click();
  await runEcg(page);
  const af = page.getByTestId('result-af_S4_DEVICE');
  await expect(af).toHaveAttribute('data-status', 'OK');
  const afCls = await af.getAttribute('data-class');
  await openAssistant(page);
  const dis = page.getByTestId('assistant-disabled');
  await expect(dis).toBeVisible();
  const disTxt = (await dis.textContent()) ?? '';
  await shot(page, 'demo_08_ollama_kapali_asistan_kullanilamiyor');
  // yeniden başlat
  const out = fs.openSync(path.join(V2, 'phase_lii/logs/ollama_serve_2.log'), 'a');
  spawn('ollama', ['serve'], { detached: true, stdio: ['ignore', out, out], windowsHide: true }).unref();
  await expect.poll(async () => (await health(page)).assistant.enabled, { timeout: 180_000, intervals: [5_000] }).toBe(true);
  record('D8', 'form + AF çalışır; asistan "kullanılamıyor"; Ollama yeniden başlar',
    `fibrozis=${fibCls}; AF=${afCls}; asistan="${disTxt.trim().slice(0, 120)}"; yeniden başlatma sonrası asistan etkin=true`,
    !!fibCls && afCls === 'ESIK_USTU' && disTxt.includes('kullanılamıyor'));
  expect(disTxt).toContain('kullanılamıyor');
});

test('R rapor görüntüleri: karaciğer sertliği sonuç kartı (LSM adı ve notu)', async ({ page }) => {
  await openForm(page, ['liver_fibrosis']);
  await loadProfile(page, 'fibrosis_ready');
  await submit(page);
  const card = page.getByTestId('result-fibrosis_final');
  await expect(card).toHaveAttribute('data-status', 'OK');
  const h = (await card.getByRole('heading', { level: 3 }).textContent()) ?? '';
  const note = (await card.getByTestId('model-note').textContent()) ?? '';
  await card.scrollIntoViewIfNeeded();
  await card.screenshot({ path: `${SHOTS}/demo_R1_karaciger_sertligi_sonuc_karti.png` });
  record('R1', 'başlık "Karaciğer sertliği (LSM ≥ 8 kPa)" + 8–12 kPa notu', `başlık="${h}" not="${note}"`,
    h.includes('Karaciğer sertliği (LSM ≥ 8 kPa)') && note.includes('8–12 kPa'));
  expect(h).toContain('Karaciğer sertliği (LSM ≥ 8 kPa)');
});
