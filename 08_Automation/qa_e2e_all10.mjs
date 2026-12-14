#!/usr/bin/env node
/**
 * Full 10-Skin + Quick-Pills Toggle + Amadeus AI Brain UI Live Electron WebGL GPU QA
 */
import path from 'node:path';
import fs from 'node:fs';
import { fileURLToPath } from 'node:url';
import { createRequire } from 'node:module';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT = path.resolve(__dirname, '..');
const APP_DIR = path.join(ROOT, '07_Desktop_App');
const require = createRequire(path.join(APP_DIR, 'package.json'));
const { _electron: electron } = require('playwright-core');

const QA_DIR = path.join(ROOT, '09_QA_Report', 'e2e_all10');
fs.mkdirSync(QA_DIR, { recursive: true });

const API_PORT = 38298;
const API_TOKEN = 'qa-all10-verification-token-20261215';
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const ALL_10_SKINS = [
  ['Skin_08_Reboot_Default', 'Smile', 'relaxed'],
  ['Skin_09_Reboot_LabCoat', 'Neutral', 'crossed'],
  ['Skin_00_Default', 'Smile', 'relaxed'],
  ['Skin_01_LabCoat', 'Focused', 'relaxed'],
  ['Skin_02_Maid', 'Tsundere', 'relaxed'],
  ['Skin_03_Swimsuit', 'Smile', 'relaxed'],
  ['Skin_04_Winter', 'Embarrassed', 'relaxed'],
  ['Skin_05_SERN', 'Smirk', 'relaxed'],
  ['Skin_06_Pajamas', 'Happy', 'relaxed'],
  ['Skin_07_EveningDress', 'Smile', 'relaxed'],
];

async function main() {
  const errors = [];
  console.log('[E2E-10] Launching Electron app...');
  const electronApp = await electron.launch({
    args: [APP_DIR],
    env: {
      ...process.env,
      CHRISTINA_API_PORT: String(API_PORT),
      CHRISTINA_API_TOKEN: API_TOKEN,
    },
  });

  try {
    const win = await electronApp.firstWindow();
    win.on('pageerror', (err) => errors.push(`pageerror: ${err.message}`));
    win.on('console', (msg) => {
      if (msg.type() === 'error') errors.push(`console.error: ${msg.text()}`);
    });

    await win.waitForLoadState('domcontentloaded');
    await win.waitForFunction(
      () => {
        const s = window.__CHRISTINA__?.getRenderStats?.();
        return s && Number(s.meshCount) > 10;
      },
      { timeout: 25000 },
    );
    await sleep(600);

    // 1. Verify API /api/skins (10) & /api/voices (130)
    const [skinsRes, voicesRes] = await Promise.all([
      fetch(`http://127.0.0.1:${API_PORT}/api/skins`, { headers: { Authorization: `Bearer ${API_TOKEN}` } }).then((r) => r.json()),
      fetch(`http://127.0.0.1:${API_PORT}/api/voices`, { headers: { Authorization: `Bearer ${API_TOKEN}` } }).then((r) => r.json()),
    ]);
    console.log(`[E2E-10] API skins=${skinsRes.skins?.length} voices=${voicesRes.voices?.length}`);
    if (skinsRes.skins?.length !== 10) throw new Error(`Expected 10 skins, got ${skinsRes.skins?.length}`);
    if (voicesRes.voices?.length !== 130) throw new Error(`Expected 130 voices, got ${voicesRes.voices?.length}`);

    // 2. Verify showQuickPills hide/show toggle
    await win.evaluate(() => window.__CHRISTINA__.setShowQuickPills(true));
    await sleep(120);
    const pillsOn = await win.locator('.quick-pills .pill-btn').count();
    await win.evaluate(() => window.__CHRISTINA__.setShowQuickPills(false));
    await sleep(120);
    const pillsOff = await win.locator('.quick-pills').count();
    console.log(`[E2E-10] Quick pills toggle verified: visible=${pillsOn} buttons -> hidden=${pillsOff}`);
    if (pillsOn !== 5 || pillsOff !== 0) {
      throw new Error(`Quick pills toggle failed: on=${pillsOn}, off=${pillsOff}`);
    }

    // Hide speech bubble cleanly during 10-skin showcase captures
    await win.evaluate(() => {
      const b = document.querySelector('.speech-bubble');
      if (b) b.style.display = 'none';
    });

    // 3. Capture all 10 live WebGL GPU skins!
    for (let i = 0; i < ALL_10_SKINS.length; i++) {
      const [sid, expr, pose] = ALL_10_SKINS[i];
      await win.evaluate(
        async ([s, e, p]) => {
          await window.__CHRISTINA__.switchSkin(s);
          window.__CHRISTINA__.clearView();
          window.__CHRISTINA__.setViewMode('full');
          window.__CHRISTINA__.setArmPose(p);
          window.__CHRISTINA__.setMotion('idle');
          window.__CHRISTINA__.setExpression(e, undefined, 0, false);
        },
        [sid, expr, pose],
      );
      await sleep(500);
      const st = await win.evaluate(() => window.__CHRISTINA__.getRenderStats());
      await win.screenshot({ path: path.join(QA_DIR, `${String(i).padStart(2, '0')}_${sid}.png`) });
      console.log(`[E2E-10] [${i + 1}/10] ${sid}: meshes=${st.meshCount} params=${st.parameterCount} switchMs=${st.lastSwitchMs}`);
    }

    // 4. Classic upgraded skin GPU blush face-clip zoom test (Skin_02_Maid + Embarrassed + head turn)
    await win.evaluate(async () => {
      await window.__CHRISTINA__.switchSkin('Skin_02_Maid');
      window.__CHRISTINA__.setView(2.35, 0, 415);
      window.__CHRISTINA__.setExpression('Embarrassed', undefined, 0, false);
    });
    await fetch(`http://127.0.0.1:${API_PORT}/api/look-at`, {
      method: 'POST',
      headers: { Authorization: `Bearer ${API_TOKEN}`, 'Content-Type': 'application/json' },
      body: JSON.stringify({ x: 0.85, y: -0.05 }),
    });
    await sleep(550);
    await win.screenshot({ path: path.join(QA_DIR, 'classic_maid_blush_zoom.png') });

    // 5. Open control panel -> AI大脑&TTS tab & Settings tab screenshots
    await win.evaluate(() => {
      window.__CHRISTINA__.clearView();
      window.__CHRISTINA__.setShowQuickPills(true);
      window.__CHRISTINA__.openPanel(true);
    });
    await sleep(200);
    await win.getByRole('button', { name: 'AI大脑&TTS' }).click();
    await sleep(250);
    await win.screenshot({ path: path.join(QA_DIR, 'panel_ai_brain.png') });

    await win.getByRole('button', { name: '设置' }).click();
    await sleep(200);
    await win.screenshot({ path: path.join(QA_DIR, 'panel_settings.png') });

    console.log(`[E2E-10] Runtime errors: ${errors.length}`);
    if (errors.length > 0) {
      console.error(errors.join('\n'));
      process.exitCode = 1;
    }
  } finally {
    await electronApp.close();
  }
}

main().catch((err) => {
  console.error('[E2E-10] FATAL:', err);
  process.exit(1);
});
