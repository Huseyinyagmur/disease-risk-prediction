// Phase LIII — kısa EKG (ABSTAIN, "kayıt 10 sn'den kısa") için "Ne yapmalıyım?" kutusu kayda özgü olur.
// Metin app_config > ui.reason_rules_tr kuralının next_step alanından gelir (tek kaynak). Diğer ABSTAIN metinleri değişmez.
import { screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, describe, expect, it, vi } from 'vitest';
import type { ModelResult } from './api/types';
import { nextStep } from './lib/ui';
import eligFull from './test/fixtures/eligibility_full.json';
import predictFull from './test/fixtures/predict_full.json';
import { mockFetch, renderApp, schema } from './test/helpers';

afterEach(() => vi.unstubAllGlobals());

const SHORT = "EKG pipeline başarısız: kayıt 10 sn'den kısa veya örnek sayısı yok (başlık: 2500 örnek; en az 5000 gerekir)";
const TEXT = 'En az 10 saniyelik (5.000 örnek) bir 12 kanallı EKG kaydı yükleyin.';
const DEFAULT_ABSTAIN = schema.ui!.next_steps_tr._default.ABSTAIN!;

describe('Phase LIII: kısa EKG yönlendirmesi', () => {
  it('kısa kayıt gerekçesiyle ABSTAIN → kayda özgü metin', () => {
    expect(nextStep(schema, 'af', 'ABSTAIN', [SHORT])).toBe(TEXT);
  });

  it('diğer ABSTAIN nedenleri ve gerekçesiz çağrı değişmez', () => {
    expect(nextStep(schema, 'af', 'ABSTAIN', ['EKG pipeline başarısız: örnekleme frekansı 500 Hz değil (başlık: 250)'])).toBe(DEFAULT_ABSTAIN);
    expect(nextStep(schema, 'liver_fibrosis', 'ABSTAIN', ['eksik zorunlu alan(lar): hba1c_pct'])).toBe(DEFAULT_ABSTAIN);
    expect(nextStep(schema, 'af', 'ABSTAIN')).toBe(DEFAULT_ABSTAIN);
  });

  it('kısa kayıt gerekçesi ABSTAIN dışındaki durumda yönlendirmeyi değiştirmez', () => {
    expect(nextStep(schema, 'af', 'ESIK_ALTI', [SHORT])).toBe(schema.ui!.next_steps_tr.af.ESIK_ALTI);
  });

  it('sonuç kartında görünür; diğer ABSTAIN kartları genel metinde kalır', async () => {
    const p = structuredClone(predictFull) as unknown as { results: ModelResult[] };
    const af = p.results.find((r) => r.model_id === 'af_S4_DEVICE')!;
    Object.assign(af, { status: 'ABSTAIN', decision: null, reasons: [SHORT] });
    mockFetch({ elig: () => eligFull, predict: () => ({ status: 200, body: p }) });
    const u = userEvent.setup();
    renderApp();
    await u.click(await screen.findByTestId('select-all'));
    await u.click(screen.getByTestId('submit'));
    const card = await screen.findByTestId('result-af_S4_DEVICE');
    expect(within(card).getByTestId('next-step')).toHaveTextContent(TEXT);
    const copd = screen.getByTestId('result-copd_S4_DEVICE');
    expect(within(copd).getByTestId('next-step')).toHaveTextContent(DEFAULT_ABSTAIN);
  });
});
