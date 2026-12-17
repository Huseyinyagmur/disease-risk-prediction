// Phase LII — danışman isteği: hedef "FibroScan ile ölçülen karaciğer sertliği (LSM) ≥ 8 kPa" olarak adlandırılır;
// sonuç kartında 8–12 kPa notu. Model kimliği (fibrosis_final), registry ve eşik değişmez; yalnız görünen metin.
import { screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, describe, expect, it, vi } from 'vitest';
import eligFull from './test/fixtures/eligibility_full.json';
import predictFull from './test/fixtures/predict_full.json';
import { mockFetch, renderApp, schema } from './test/helpers';

afterEach(() => vi.unstubAllGlobals());
const ui = schema.ui!;
const NAME = 'Karaciğer sertliği (LSM ≥ 8 kPa)';
const NOTE = "8–12 kPa aralığı tek başına kesin fibrozis tanısı değildir; sonuç FibroScan'e yönlendirme amaçlıdır.";

describe('Phase LII: karaciğer sertliği terminolojisi', () => {
  it('app_config: analiz adı, model adı ve not', () => {
    expect(ui.disease_names_tr.liver_fibrosis).toBe(NAME);
    expect(ui.model_names_tr.fibrosis_final).toBe(NAME);
    expect(ui.model_notes_tr!.fibrosis_final).toBe(NOTE);
  });

  it('arayüz metinlerinde fibrozisi kesin tanı gibi sunan ifade yok', () => {
    const flat = JSON.stringify(ui);
    expect(flat).not.toMatch(/fibrozis(iniz)? var|fibrozis riski|fibrozis hastas/i);
    expect(flat).not.toContain('Karaciğer fibrozisi (sertleşme)');
  });

  it('analiz seçiminde yeni ad görünür', async () => {
    mockFetch({ elig: () => eligFull });
    renderApp();
    expect(await screen.findByTestId('select-liver_fibrosis')).toBeInTheDocument();
    expect(document.body.textContent).toContain(NAME);
    expect(document.body.textContent).not.toContain('Karaciğer fibrozisi');
  });

  it('sonuç kartı: başlık yeni ad, 8–12 kPa notu görünür (katlı değil)', async () => {
    mockFetch({ elig: () => eligFull, predict: () => ({ status: 200, body: predictFull }) });
    const u = userEvent.setup();
    renderApp();
    await u.click(await screen.findByTestId('select-all'));
    await u.click(screen.getByTestId('submit'));
    const card = await screen.findByTestId('result-fibrosis_final');
    expect(within(card).getByRole('heading', { level: 3 })).toHaveTextContent(NAME);
    const n = within(card).getByTestId('model-note');
    expect(n).toHaveTextContent(NOTE);
    expect(n.closest('details')).toBeNull();
  });

  it('model kartı: yeni ad ve not', async () => {
    mockFetch();
    renderApp('models');
    const card = await screen.findByTestId('card-fibrosis_final');
    expect(card).toHaveTextContent(NAME);
    expect(within(card).getByTestId('model-note')).toHaveTextContent(NOTE);
  });
});
