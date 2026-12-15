// Phase LI-b — kullanıcı kararı 1: osteoporoz yaş/BMI düzeltmesi uygulanmaz; bilinen sınırlılık sonuç ve model kartında.
import { screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, describe, expect, it, vi } from 'vitest';
import eligFull from './test/fixtures/eligibility_full.json';
import predictFull from './test/fixtures/predict_full.json';
import { mockFetch, renderApp, schema } from './test/helpers';

afterEach(() => vi.unstubAllGlobals());
const NOTE = '80 yaş üstü kişiler 80 yaşında kabul edilir.';

describe('Phase LI-b: osteoporoz yaş sınırlılığı', () => {
  it('ek sınırlılık yapılandırmada yalnız osteoporoz için', () => {
    expect(schema.ui!.limitations_extra_tr!.osteo_final).toEqual([NOTE]);
  });

  it('osteoporoz sonuç kartının sınırlılık listesinde', async () => {
    mockFetch({ elig: () => eligFull, predict: () => ({ status: 200, body: predictFull }) });
    const u = userEvent.setup();
    renderApp();
    await u.click(await screen.findByTestId('select-all'));
    await u.click(screen.getByTestId('submit'));
    const card = await screen.findByTestId('result-osteo_final');
    expect(within(card).getByTestId('limitations')).toHaveTextContent(NOTE);
    expect(screen.getAllByText(NOTE)).toHaveLength(1); // diğer kartlarda yok
  });

  it('osteoporoz model kartının sınırlılık listesinde; registry sınırlılıkları korunur', async () => {
    mockFetch();
    renderApp('models');
    const card = await screen.findByTestId('card-osteo_final');
    const lim = within(card).getByTestId('model-limitations');
    expect(lim).toHaveTextContent(NOTE);
    expect(screen.getAllByText(NOTE)).toHaveLength(1);
  });
});
