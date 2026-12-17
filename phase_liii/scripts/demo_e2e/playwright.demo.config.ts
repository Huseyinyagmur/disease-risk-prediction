// Phase LIII-f: D3+D7 demo tekrarı (gerçek backend 127.0.0.1:8000 + vite preview 127.0.0.1:4173; mock yok).
// Çalıştırma (app/frontend içinden): NODE_PATH=$PWD/node_modules npx playwright test -c ../../phase_liii/scripts/demo_e2e/playwright.demo.config.ts
import { defineConfig, devices } from '@playwright/test';
import path from 'node:path';

const OUT = path.resolve(__dirname, '../../results/demo_playwright');
export default defineConfig({
  testDir: __dirname,
  testMatch: /.*\.demo\.ts$/,
  fullyParallel: false,
  workers: 1,
  retries: 0,
  timeout: 300_000,
  expect: { timeout: 20_000 },
  reporter: [['list'], ['json', { outputFile: `${OUT}/results.json` }]],
  outputDir: `${OUT}/artifacts`,
  use: { baseURL: 'http://127.0.0.1:4173', trace: 'off', screenshot: 'only-on-failure', locale: 'tr-TR', viewport: { width: 1440, height: 900 } },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'], viewport: { width: 1440, height: 900 } } }],
});
