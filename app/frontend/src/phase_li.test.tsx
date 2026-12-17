// Phase LI — danışman değerlendirmesi: osteoporoz varsayılan seçili gelmez; sonuç kartında ve model kartında kısa not.
import { screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, describe, expect, it, vi } from 'vitest';
import eligFull from './test/fixtures/eligibility_full.json';
import predictFull from './test/fixtures/predict_full.json';
import { defaultSelection } from './lib/selection';
import models from './test/fixtures/models.json';
import type { ModelInfo } from './api/types';
import { mockFetch, renderApp, schema } from './test/helpers';

afterEach(() => vi.unstubAllGlobals());
const note = schema.ui!.model_notes_tr!.osteo_final;

describe('Phase LI: osteoporoz', () => {
  it('varsayılan seçim yalnız AF ve fibrozis', () => {
    expect(defaultSelection(schema, models.models as unknown as ModelInfo[]).sort()).toEqual(['af', 'liver_fibrosis']);
  });

  it('not metni: erkek duyarlılığı ve OST karşılaştırması; kadın/erkek geliştirme bilgisi kaynakla uyumlu', () => {
    expect(note).toContain('31 pozitifin 15');
    expect(note).toContain('OST');
    expect(note).toContain('kadın ve erkek'); // phase_xxx/results/osteo_dev_summary.json: 4.174 kadın, 4.461 erkek
  });

  it('sonuç kartında görünür (katlı değil); diğer kartlarda yok', async () => {
    mockFetch({ elig: () => eligFull, predict: () => ({ status: 200, body: predictFull }) });
    const u = userEvent.setup();
    renderApp();
    await u.click(await screen.findByTestId('select-all'));
    await u.click(screen.getByTestId('submit'));
    const card = await screen.findByTestId('result-osteo_final');
    const n = within(card).getByTestId('model-note');
    expect(n).toHaveTextContent(note);
    expect(n.closest('details')).toBeNull();
    // Phase LII: fibrozis kartına da LSM notu eklendi; not yalnız bu iki kartta
    expect(screen.getAllByTestId('model-note').map((x) => x.closest('[data-testid^="result-"]')?.getAttribute('data-testid')).sort())
      .toEqual(['result-fibrosis_final', 'result-osteo_final']);
  });

  it('model kartında görünür', async () => {
    mockFetch();
    renderApp('models');
    expect(within(await screen.findByTestId('card-osteo_final')).getByTestId('model-note')).toHaveTextContent(note);
    // Phase LII: fibrozis model kartında da not var
    expect(screen.getAllByTestId('model-note').map((x) => x.closest('[data-testid^="card-"]')?.getAttribute('data-testid')).sort())
      .toEqual(['card-fibrosis_final', 'card-osteo_final']);
  });
});
