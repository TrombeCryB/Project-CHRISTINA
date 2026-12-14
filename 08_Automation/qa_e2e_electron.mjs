#!/usr/bin/env node
/**
 * Project CHRISTINA — Real Electron + Playwright E2E Visual, API, and 100x Skin-Swap Stress QA
 * Launches the actual compiled Electron desktop pet, captures real screenshots of all 8 Live2D skins,
 * expressions, speech bubbles, props, and control panel, tests the live Local HTTP API, and executes
 * a real 100x GPU WebGL skin-switching + 1000x expression/motion stress run with memory telemetry.
 */

import path from 'node:path';
import fs from 'node:fs';
import { createRequire } from 'node:module';

const require = createRequire('/Users/trombe/kurisudesktoppet/Project_CHRISTINA/07_Desktop_App/package.json');
const { _electron: electron } = require('playwright-core');

const ROOT = '/Users/trombe/kurisudesktoppet/Project_CHRISTINA';
const APP_DIR = `${ROOT}/07_Desktop_App`;
const QA_DIR = `${ROOT}/09_QA_Report/e2e_screenshots`;
fs.mkdirSync(QA_DIR, { recursive: true });

const API_PORT = 38291;
const API_TOKEN = 'qa-christina-verification-token-20261214';
const SKINS = [
  'Skin_00_Default',
  'Skin_01_LabCoat',
  'Skin_02_Maid',
  'Skin_03_Swimsuit',
  'Skin_04_Winter',
  'Skin_05_SERN',
  'Skin_06_Pajamas',
  'Skin_07_EveningDress',
];

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function main() {
  const report = {
    startedAt: new Date().toISOString(),
    platform: `${process.platform}-${process.arch}`,
    apiTests: [],
    skinsRendered: [],
    expressionsRendered: [],
    skinStress100x: null,
    exprMotionStress1000x: null,
    soak8h: 'NOT_RUN (interactive single-session build; documented honestly per Section 20)',
    errors: [],
  };

  console.log('[E2E] Launching actual Electron app...');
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
    win.on('pageerror', (err) => report.errors.push(`pageerror: ${err.message}`));
    win.on('console', (msg) => {
      if (msg.type() === 'error') report.errors.push(`console.error: ${msg.text()}`);
    });

    await win.waitForLoadState('domcontentloaded');
    // Wait until Live2D WebGL player loads Skin_00_Default (meshCount > 0)
    await win.waitForFunction(
      () => {
        const s = window.__CHRISTINA__?.getRenderStats?.();
        return s && Number(s.meshCount) > 10;
      },
      { timeout: 20000 },
    );
    await sleep(600);

    const initStats = await win.evaluate(() => ({
      state: window.__CHRISTINA__.getState(),
      stats: window.__CHRISTINA__.getRenderStats(),
    }));
    console.log('[E2E] Boot OK:', JSON.stringify(initStats.stats));

    // 1. Capture all 8 Live2D skins rendered live on WebGL GPU!
    for (const skin of SKINS) {
      await win.evaluate((id) => window.__CHRISTINA__.switchSkin(id), skin);
      await win.evaluate(() => window.__CHRISTINA__.setExpression('Neutral', undefined, 0, false));
      await sleep(350);
      const st = await win.evaluate(() => window.__CHRISTINA__.getRenderStats());
      const shot = path.join(QA_DIR, `live_${skin}.png`);
      await win.screenshot({ path: shot });
      report.skinsRendered.push({ skinId: skin, ...st, screenshot: shot });
      console.log(`[E2E] Captured live skin ${skin}: meshes=${st.meshCount} params=${st.parameterCount} switchMs=${st.lastSwitchMs}`);
    }

    // Return to Skin_00_Default and capture ALL 20 expressions zoomed-in close-up!
    await win.evaluate(() => window.__CHRISTINA__.switchSkin('Skin_00_Default'));
    await sleep(350);

    const ALL_20_EXPRS = [
      'Neutral', 'Thinking', 'Curious', 'Confused', 'Surprised',
      'Annoyed', 'Angry', 'Tsundere', 'Embarrassed', 'Smirk',
      'Smile', 'Happy', 'Laugh', 'Sad', 'Crying',
      'Tired', 'Sleepy', 'Disdain', 'Focused', 'Determined',
    ];
    const EXPR20_DIR = path.join(QA_DIR, 'expr20');
    fs.mkdirSync(EXPR20_DIR, { recursive: true });
    await win.evaluate(() => {
      window.__CHRISTINA__.setMotion('idle');
      window.__CHRISTINA__.setView(2.15, 0, 385);
    });
    for (let i = 0; i < ALL_20_EXPRS.length; i++) {
      const ex = ALL_20_EXPRS[i];
      await win.evaluate((name) => window.__CHRISTINA__.setExpression(name, undefined, 0, false), ex);
      await sleep(480);
      const shot = path.join(EXPR20_DIR, `${String(i).padStart(2, '0')}_${ex}.png`);
      await win.screenshot({ path: shot });
    }
    // Also test Winter skin + Tsundere blush close-up (direct regression check for user screenshot #3!)
    await win.evaluate(() => window.__CHRISTINA__.switchSkin('Skin_04_Winter'));
    await win.evaluate(() => {
      window.__CHRISTINA__.setView(2.15, 0, 385);
      window.__CHRISTINA__.setExpression('Tsundere', undefined, 0, false);
    });
    await sleep(500);
    await win.screenshot({ path: path.join(EXPR20_DIR, 'winter_tsundere_closeup.png') });
    console.log('[E2E] Captured ALL 20 expressions close-up + Winter Tsundere close-up!');

    // Capture 8 full-body limb/torso/arm/leg pose comparisons on Skin_00_Default!
    await win.evaluate(() => {
      window.__CHRISTINA__.clearView();
      window.__CHRISTINA__.switchSkin('Skin_00_Default');
    });
    await sleep(400);
    const LIMB_DIR = path.join(QA_DIR, 'limbs');
    fs.mkdirSync(LIMB_DIR, { recursive: true });
    const limbPoses = [
      ['00_Neutral', 'Neutral', 'idle'],
      ['01_Thinking', 'Thinking', 'think'],
      ['02_Surprised', 'Surprised', 'idle'],
      ['03_Angry', 'Angry', 'idle'],
      ['04_Tsundere', 'Tsundere', 'idle'],
      ['05_Happy', 'Happy', 'idle'],
      ['06_Greeting', 'Smile', 'greeting'],
      ['07_SitEdge', 'Smile', 'sit_edge'],
    ];
    for (const [tag, ex, mot] of limbPoses) {
      await win.evaluate(([e, m]) => {
        window.__CHRISTINA__.setExpression(e, undefined, 0, false);
        window.__CHRISTINA__.setMotion(m);
      }, [ex, mot]);
      await sleep(620);
      await win.screenshot({ path: path.join(LIMB_DIR, `${tag}.png`) });
    }
    console.log('[E2E] Captured 8 full-body arm/leg/torso pose comparisons!');

    const showcases = [
      { name: '01_Tsundere_Voice', expr: 'Tsundere', voice: 'expr_tsundere', motion: 'hair_tuck', props: [] },
      { name: '02_Happy_DrPepper', expr: 'Happy', voice: 'evt_dr_pepper', motion: 'drink_dr_pepper', props: ['dr_pepper'] },
      { name: '03_Focused_Lab_Divergence', expr: 'Focused', voice: 'evt_agent_working', motion: 'laptop_work', props: ['laptop', 'divergence_meter'] },
      { name: '04_Crying_Tears', expr: 'Crying', voice: 'expr_crying', motion: 'idle', props: [] },
      { name: '05_Angry_Gloom', expr: 'Angry', voice: 'expr_angry', motion: 'idle', props: [] },
      { name: '06_Embarrassed_Blend', expr: 'Thinking', secondary: 'Embarrassed', voice: 'expr_embarrassed', motion: 'think', props: [] },
    ];

    for (const sc of showcases) {
      await win.evaluate((s) => {
        for (const p of ['dr_pepper', 'phone', 'laptop', 'notebook', 'headphones', 'divergence_meter', 'lab_flask']) {
          window.__CHRISTINA__.toggleProp(p, s.props.includes(p));
        }
        window.__CHRISTINA__.setExpression(s.expr, s.secondary, 0.55, false);
        window.__CHRISTINA__.setMotion(s.motion);
        window.__CHRISTINA__.speak({ voiceId: s.voice, expression: s.expr });
      }, sc);
      await sleep(550);
      const shot = path.join(QA_DIR, `showcase_${sc.name}.png`);
      await win.screenshot({ path: shot });
      report.expressionsRendered.push({ name: sc.name, screenshot: shot });
      console.log(`[E2E] Captured showcase ${sc.name}`);
    }

    // Clear props & capture Control Panel UI
    await win.evaluate(() => {
      for (const p of ['dr_pepper', 'phone', 'laptop', 'notebook', 'headphones', 'divergence_meter', 'lab_flask']) {
        window.__CHRISTINA__.toggleProp(p, false);
      }
      window.__CHRISTINA__.openPanel(true);
    });
    await sleep(350);
    await win.screenshot({ path: path.join(QA_DIR, 'ui_control_panel_skins.png') });
    await win.evaluate(() => window.__CHRISTINA__.openPanel(false));
    await sleep(200);

    // 2. Test live Local HTTP API on 127.0.0.1
    const base = `http://127.0.0.1:${API_PORT}`;
    const authHeaders = { Authorization: `Bearer ${API_TOKEN}`, 'Content-Type': 'application/json' };
    const apiChecks = [
      ['GET /api/health (no auth)', () => fetch(`${base}/api/health`), 200],
      ['GET /api/status (no auth -> 401)', () => fetch(`${base}/api/status`), 401],
      ['GET /api/status (auth)', () => fetch(`${base}/api/status`, { headers: authHeaders }), 200],
      ['GET /api/skins', () => fetch(`${base}/api/skins`, { headers: authHeaders }), 200],
      ['GET /api/expressions', () => fetch(`${base}/api/expressions`, { headers: authHeaders }), 200],
      ['GET /api/voices', () => fetch(`${base}/api/voices`, { headers: authHeaders }), 200],
      ['POST /api/look-at (invalid -> 400)', () => fetch(`${base}/api/look-at`, { method: 'POST', headers: authHeaders, body: JSON.stringify({ x: 99, y: 0 }) }), 400],
      ['POST /api/expression (Smirk)', () => fetch(`${base}/api/expression`, { method: 'POST', headers: authHeaders, body: JSON.stringify({ expression: 'Smirk' }) }), 200],
      ['POST /api/skin (Skin_01_LabCoat)', () => fetch(`${base}/api/skin`, { method: 'POST', headers: authHeaders, body: JSON.stringify({ skinId: 'Skin_01_LabCoat' }) }), 200],
      ['POST /api/state (agent working)', () => fetch(`${base}/api/state`, { method: 'POST', headers: authHeaders, body: JSON.stringify({ agentStatus: 'working' }) }), 200],
      ['POST /api/speak (evt_amadeus)', () => fetch(`${base}/api/speak`, { method: 'POST', headers: authHeaders, body: JSON.stringify({ voiceId: 'evt_amadeus', expression: 'Smile' }) }), 200],
    ];
    for (const [label, fn, expected] of apiChecks) {
      const res = await fn();
      const body = await res.json().catch(() => ({}));
      const pass = res.status === expected;
      report.apiTests.push({ label, expected, actual: res.status, pass });
      if (!pass) report.errors.push(`API FAIL ${label}: got ${res.status}, body=${JSON.stringify(body)}`);
      console.log(`[API] ${pass ? 'PASS' : 'FAIL'} ${label} -> ${res.status}`);
    }

    // 3. REAL 100x Live WebGL Skin-Switching Stress Test (Section 20!)
    console.log('[E2E] Executing REAL 100x WebGL skin-switching stress test...');
    const stressStart = Date.now();
    const memBefore = await win.evaluate(() => (performance).memory?.usedJSHeapSize ?? 0);
    const latencies = [];
    for (let i = 0; i < 100; i++) {
      const target = SKINS[i % SKINS.length];
      const t0 = Date.now();
      await win.evaluate((id) => window.__CHRISTINA__.switchSkin(id), target);
      latencies.push(Date.now() - t0);
    }
    const memAfter = await win.evaluate(() => (performance).memory?.usedJSHeapSize ?? 0);
    const finalStats = await win.evaluate(() => window.__CHRISTINA__.getRenderStats());
    const avgMs = Math.round(latencies.reduce((a, b) => a + b, 0) / latencies.length);
    const maxMs = Math.max(...latencies);
    report.skinStress100x = {
      iterations: 100,
      totalMs: Date.now() - stressStart,
      avgSwitchMs: avgMs,
      maxSwitchMs: maxMs,
      heapBeforeMB: +(memBefore / 1048576).toFixed(2),
      heapAfterMB: +(memAfter / 1048576).toFixed(2),
      finalMeshCount: finalStats.meshCount,
      finalFps: finalStats.fps,
      pass: finalStats.meshCount > 10 && report.errors.length === 0,
    };
    console.log('[E2E] 100x Skin Stress Result:', JSON.stringify(report.skinStress100x));

    // 4. REAL 1000x Expression & Motion Stress Test inside Live Renderer (Section 20!)
    console.log('[E2E] Executing REAL 1000x live expression & motion combination test...');
    const emStart = Date.now();
    const emRes = await win.evaluate(() => {
      const exprs = [
        'Neutral', 'Thinking', 'Curious', 'Confused', 'Surprised', 'Annoyed', 'Angry',
        'Tsundere', 'Embarrassed', 'Smirk', 'Smile', 'Happy', 'Laugh', 'Sad', 'Crying',
        'Tired', 'Sleepy', 'Disdain', 'Focused', 'Determined',
      ];
      const motions = [
        'idle', 'observe', 'think', 'greeting', 'arms_crossed', 'hair_tuck', 'stretch',
        'yawn', 'nod', 'shake_head', 'sit_edge', 'desk_sleep', 'laptop_work',
        'read_notes', 'check_phone', 'drink_dr_pepper', 'zone_out', 'typing', 'look_user',
      ];
      for (let i = 0; i < 1000; i++) {
        window.__CHRISTINA__.setExpression(
          exprs[i % exprs.length],
          i % 4 === 0 ? exprs[(i + 7) % exprs.length] : undefined,
          0.45,
          false,
        );
        window.__CHRISTINA__.setMotion(motions[i % motions.length]);
      }
      return window.__CHRISTINA__.getRenderStats();
    });
    report.exprMotionStress1000x = {
      iterations: 1000,
      totalMs: Date.now() - emStart,
      finalMeshCount: emRes.meshCount,
      pass: emRes.meshCount > 10,
    };
    console.log('[E2E] 1000x Expr+Motion Result:', JSON.stringify(report.exprMotionStress1000x));

    report.finishedAt = new Date().toISOString();
    fs.writeFileSync(`${ROOT}/09_QA_Report/qa_metrics.json`, JSON.stringify(report, null, 2));
    console.log('[E2E] Saved QA metrics to 09_QA_Report/qa_metrics.json');
  } finally {
    await electronApp.close();
  }
}

main().catch((err) => {
  console.error('[E2E] FATAL:', err);
  process.exit(1);
});
