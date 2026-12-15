import type { ReactNode } from 'react';
import type { EligState, Evidence, Metric, Schema, Tier } from '../api/types';
import { ELIG_LOOK, NOT_STARTED_LOOK } from '../lib/status';
import { term, t } from '../lib/ui';
import { useSession, type Page } from '../state/session';

/** Uyarı metni frontend'de TUTULMAZ: tek kaynak backend'dir (/schema yanıtındaki `disclaimer`). Metin gelmeden önce veya
 * sunucuya ulaşılamazsa yalnız durum bildirilir (uyarının yerine geçen bir metin uydurulmaz). */
export function DisclaimerText() {
  const { disclaimer, loadError } = useSession();
  if (disclaimer) return <span data-testid="disclaimer-text">{disclaimer}</span>;
  return (
    <span data-testid="disclaimer-missing" className="italic">
      {loadError ? 'Sunucuya ulaşılamadı; araştırma uyarısı yüklenemedi. Sunucu olmadan sonuç üretilmez.' : 'Araştırma uyarısı sunucudan yükleniyor…'}
    </span>
  );
}

/** Phase XLVII: dar ekranda (< 640 px) bant sabit değildir; 4 satırlık sabit bant içeriğin üstüne biniyordu. */
export function DisclaimerBar() {
  return (
    <div role="note" aria-label="Sabit uyarı" data-testid="disclaimer"
      className="z-30 border-b border-amber-200 bg-amber-50 px-4 py-1.5 text-xs leading-snug text-amber-950 sm:sticky sm:top-0">
      <span className="font-semibold">Uyarı: </span>
      <DisclaimerText />
    </div>
  );
}

const NAV: [Page, string][] = [
  ['home', 'Giriş'],
  ['form', 'Veri girişi'],
  ['results', 'Sonuçlar'],
  ['ecg', 'EKG ile AF'],
  ['models', 'Model kartları'],
  ['about', 'Hakkında'],
];

export function NavBar() {
  const { page, go } = useSession();
  return (
    <header className="border-b border-slate-200 bg-white">
      <nav className="mx-auto flex max-w-7xl flex-wrap items-center gap-1 px-4 py-2" aria-label="Ana gezinme">
        <span className="mr-4 font-semibold text-slate-800">HealthRisk AI <span className="font-normal text-slate-500">· araştırma prototipi</span></span>
        {NAV.map(([p, label]) => (
          <button key={p} type="button" onClick={() => go(p)} aria-current={page === p ? 'page' : undefined}
            className={`rounded px-3 py-1.5 text-sm ${page === p ? 'bg-slate-800 text-white' : 'text-slate-700 hover:bg-slate-100'}`}>
            {label}
          </button>
        ))}
      </nav>
    </header>
  );
}

export function PageTitle({ children, sub }: { children: ReactNode; sub?: ReactNode }) {
  return (
    <div className="mb-4">
      <h1 className="text-2xl font-semibold text-slate-900">{children}</h1>
      {sub && <p className="mt-1 text-sm text-slate-600">{sub}</p>}
    </div>
  );
}

/** Durum rozeti; metin terim sözlüğünden (app_config > ui.terms_tr.eligibility). Phase L: renk + simge lib/status.ts.
 * Phase L2: notStarted → nötr "Henüz bilgi girilmedi" (sunucu durumu MISSING kalır; yalnız gösterim). */
export function StateBadge({ state, notStarted = false }: { state: EligState; notStarted?: boolean }) {
  const { schema } = useSession();
  const look = notStarted ? NOT_STARTED_LOOK : ELIG_LOOK[state];
  return (
    <span data-testid="state-badge" data-state={notStarted ? 'NOT_STARTED' : state}
      className={`inline-flex shrink-0 items-center gap-1 rounded-full border px-2 py-0.5 text-xs font-medium ${look.cls}`}>
      <span aria-hidden="true">{look.symbol}</span>
      {notStarted ? t(schema, 'panel_not_started') : term(schema, 'eligibility', state)}
    </span>
  );
}

/** Phase LI: model için kısa not (app_config > ui.model_notes_tr); not yoksa hiçbir şey göstermez. */
export function ModelNote({ schema, modelId }: { schema: Schema | null; modelId: string }) {
  const note = schema?.ui?.model_notes_tr?.[modelId];
  return note ? <p className="mb-3 border-l-4 border-slate-400 pl-3 text-sm text-slate-800" data-testid="model-note">{note}</p> : null;
}

export function ModulePill({ label }: { label: string }) {
  const cls = label === 'ana modül' ? 'bg-indigo-100 text-indigo-800' : label === 'araştırma modülü' ? 'bg-sky-100 text-sky-800' : 'bg-slate-100 text-slate-600';
  return <span data-testid="module-label" className={`inline-block rounded-full px-2 py-0.5 text-xs ${cls}`}>{label}</span>;
}

const TIER_KEYS = ['internal_test', 'temporal', 'external'] as const;

/** Phase L: yapılan kanıt düzeyi işaretli (✓); kayıtlı sonucu olmayan düzey üstü çizili + görünür kısa not.
 * Veri: registry'den gelen evidence.tiers (uydurma yok; düzey yoksa "yok" denir). */
export function EvidenceBadges({ evidence }: { evidence: Evidence }) {
  const { schema } = useSession();
  const missing = TIER_KEYS.some((k) => !evidence.tiers[k]);
  return (
    <div data-testid="evidence-badges">
      <div className="flex flex-wrap gap-1">
        {TIER_KEYS.map((k) => {
          const has = !!evidence.tiers[k];
          const label = term(schema, 'tiers', k);
          return (
            <span key={k} data-testid={`tier-${k}`} data-has={has ? 'true' : 'false'}
              className={`inline-flex items-center gap-1 rounded border px-2 py-0.5 text-sm ${has ? 'border-teal-700 bg-teal-50 text-teal-900' : 'border-dashed border-slate-400 text-slate-600'}`}>
              {has && <span aria-hidden="true">✓</span>}
              <span className={has ? '' : 'line-through'}>{label}</span>
              {has ? <span className="sr-only"> ({t(schema, 'evidence_done')})</span> : <span className="text-xs">({t(schema, 'evidence_missing_short')})</span>}
            </span>
          );
        })}
      </div>
      {missing && <p className="mt-1 text-xs text-slate-600" data-testid="evidence-missing-note">{t(schema, 'evidence_missing_note')}</p>}
    </div>
  );
}

const fmt = (x: number | undefined | null, d = 3) => (x === undefined || x === null ? '—' : x.toFixed(d).replace('.', ','));

export function MetricCell({ m }: { m: Metric | number | null | undefined }) {
  if (m === null || m === undefined) return <span className="text-slate-500" title="registry'de değer yok">—</span>;
  if (typeof m === 'number') return <span>{fmt(m)}</span>;
  return (
    <span>
      {fmt(m.value)}
      {m.ci95 && <span className="text-slate-500"> [{fmt(m.ci95[0])}–{fmt(m.ci95[1])}]</span>}
    </span>
  );
}

export function EvidenceTable({ evidence }: { evidence: Evidence }) {
  const { schema } = useSession();
  const rows = TIER_KEYS.filter((k) => evidence.tiers[k]).map((k) => [term(schema, 'tiers', k), evidence.tiers[k] as Tier] as const);
  return (
    <div className="space-y-2">
      {evidence.highest_tier && (
        <p className="text-xs text-slate-600"><span className="font-medium">En yüksek kanıt düzeyi:</span> {evidence.highest_tier}</p>
      )}
      {rows.length === 0 ? (
        <p className="text-xs text-slate-500">Kanıt metriği BULUNAMADI.</p>
      ) : (
        <div className="overflow-x-auto" tabIndex={0} role="region" aria-label={t(schema, 'metrics')}>
          <table className="w-full text-left text-xs" data-testid="metrics-table">
            <thead className="text-slate-500">
              <tr>
                <th className="py-1 pr-2 font-medium">Düzey</th>
                <th className="py-1 pr-2 font-medium">n (pozitif)</th>
                <th className="py-1 pr-2 font-medium">Precision [%95 GA]</th>
                <th className="py-1 pr-2 font-medium">Recall [%95 GA]</th>
                <th className="py-1 pr-2 font-medium">FPR [%95 GA]</th>
                <th className="py-1 pr-2 font-medium">AUC [%95 GA]</th>
              </tr>
            </thead>
            <tbody>
              {rows.map(([label, t]) => (
                <tr key={label} className="border-t border-slate-100 align-top">
                  <td className="py-1 pr-2">
                    <div className="font-medium">{label}</div>
                    {t.source && <div className="text-slate-500">{t.source}</div>}
                  </td>
                  <td className="py-1 pr-2">{t.n ?? '—'} ({t.n_pos ?? '—'})</td>
                  <td className="py-1 pr-2"><MetricCell m={t.precision} /></td>
                  <td className="py-1 pr-2"><MetricCell m={t.recall} /></td>
                  <td className="py-1 pr-2"><MetricCell m={t.fpr} /></td>
                  <td className="py-1 pr-2"><MetricCell m={t.auc} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {evidence.research_target_note && (
        <p className="text-xs text-slate-600"><span className="font-medium">Araştırma hedefleri (P ≥ 0,70, R ≥ 0,75, FPR ≤ 0,15):</span> {evidence.research_target_note}</p>
      )}
      <p className="text-[11px] text-slate-600">Metrikler registry'den aynen alınmıştır; uygulamada yeniden hesaplanmamıştır. CV sonuçları kanıt olarak gösterilmez. "—" = registry'de değer yok.</p>
    </div>
  );
}

export function Collapsible({ title, children, defaultOpen = false, testId }: { title: string; children: ReactNode; defaultOpen?: boolean; testId?: string }) {
  return (
    <details className="group rounded border border-slate-200 bg-white" open={defaultOpen} data-testid={testId}>
      <summary className="cursor-pointer select-none px-3 py-2 text-sm font-medium text-slate-700">{title}</summary>
      <div className="border-t border-slate-100 px-3 py-2">{children}</div>
    </details>
  );
}

/** Teknik ayrıntı (model kimliği, ham gerekçe vb.); varsayılan kapalı. */
export function TechDetails({ items, testId }: { items: [string, ReactNode][]; testId?: string }) {
  const { schema } = useSession();
  const xs = items.filter(([, v]) => v !== null && v !== undefined && v !== '');
  if (xs.length === 0) return null;
  return (
    <details className="text-[11px] text-slate-600" data-testid={testId}>
      <summary className="cursor-pointer">{t(schema, 'tech_toggle')}</summary>
      <dl className="mt-1 space-y-0.5 pl-3">
        {xs.map(([k, v], i) => (
          <div key={k + i}><dt className="inline font-medium">{k}: </dt><dd className="inline break-words">{v}</dd></div>
        ))}
      </dl>
    </details>
  );
}
