// ضبط ویدیوی تست برای هر تسک — شبیه‌ساز تلگرام + پنل واقعی
import { chromium } from './pw.mjs';
import fs from 'node:fs';
import path from 'node:path';

const ROOT = 'C:/Users/Ashkan/Desktop/Projects/falcon-vpn';
const SIM = 'http://127.0.0.1:8765/';
const PANEL = 'http://127.0.0.1:8010';
const VIDEOS = path.join(ROOT, 'docs', 'videos');

const TASK = process.argv[2] || 'all';

const wait = (page, ms = 900) => page.waitForTimeout(ms);

async function reset() {
  await fetch(SIM + 'api/reset', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' });
}

async function botMenu(page, label) {
  await page.click(`[data-menu="${label}"]`);
  await wait(page);
}

async function botCb(page, cb) {
  await page.click(`[data-cb="${cb}"]`);
  await wait(page);
}

async function botText(page, text) {
  await page.fill('#input', text);
  await page.click('#send');
  await wait(page);
}

async function panelLogin(page) {
  await page.goto(PANEL + '/falcon/login/', { waitUntil: 'domcontentloaded' });
  await wait(page, 500);
  await page.fill('input[name="username"]', 'admin');
  await page.fill('input[name="password"]', 'Falcon@2026');
  await page.click('button[type="submit"]');
  await page.waitForLoadState('domcontentloaded');
  await wait(page, 1000);
}

async function approveOrder(page, orderId) {
  await page.goto(`${PANEL}/falcon/orders/${orderId}/`, { waitUntil: 'domcontentloaded' });
  await wait(page, 1200);
  await page.click('button:has-text("تایید و فعال‌سازی")');
  await wait(page, 700);
  try {
    await page.click('.swal2-confirm', { timeout: 4000 });
  } catch (e) {
    console.log('  (no swal confirm, submitting form directly)');
    await page.evaluate(() => {
      const btn = Array.from(document.querySelectorAll('button')).find((b) =>
        (b.textContent || '').includes('تایید و فعال‌سازی')
      );
      if (btn && btn.closest('form')) btn.closest('form').submit();
    });
  }
  await page.waitForLoadState('domcontentloaded');
  await wait(page, 1800);
}

async function latestOrderId(kind) {
  const res = await fetch(SIM + 'api/db?what=orders');
  const data = await res.json();
  const rows = (data.orders || []).filter((o) => (kind ? o.kind === kind : true));
  return rows.length ? rows[0].id : null;
}

const scenarios = {
  'trial': {
    file: 'task-01-trial',
    run: async (page) => {
      await page.goto(SIM, { waitUntil: 'networkidle' });
      await wait(page, 1200);
      await page.click('#btn-start');
      await wait(page, 1600);
      await botMenu(page, '🎁 تست رایگان ۵۰۰ مگ');
      await wait(page, 2200);
      await botMenu(page, '🎁 تست رایگان ۵۰۰ مگ');
      await wait(page, 1800);
      await page.click('#btn-invite');
      await wait(page, 2200);
      await botCb(page, 'trial:check');
      await wait(page, 2400);
    },
  },
  'dashboard': {
    file: 'task-02-dashboard',
    run: async (page) => {
      await page.goto(SIM, { waitUntil: 'networkidle' });
      await wait(page, 1200);
      await page.click('#btn-start');
      await wait(page, 1500);
      await botMenu(page, '📊 داشبورد من');
      await wait(page, 1600);
      await botCb(page, 'dash:topup');
      await botCb(page, 'dash:topup:200000');
      await botCb(page, 'dash:topup:card:200000');
      await botText(page, '123456789');
      await wait(page, 1200);

      const orderId = await latestOrderId('topup');
      await panelLogin(page);
      await approveOrder(page, orderId);

      await page.goto(SIM, { waitUntil: 'networkidle' });
      await wait(page, 1200);
      await botMenu(page, '📊 داشبورد من');
      await wait(page, 1600);
      await botCb(page, 'dash:tx');
      await wait(page, 2200);
    },
  },
  'buy': {
    file: 'task-03-buy',
    run: async (page) => {
      await page.goto(SIM, { waitUntil: 'networkidle' });
      await wait(page, 1200);
      await page.click('#btn-start');
      await wait(page, 1500);
      await botMenu(page, '🛒 خرید سرویس');
      await botCb(page, 'buy:cat:volume');
      await botCb(page, 'buy:mon:volume:1');
      await botCb(page, 'buy:plan:vol_50_1');
      await botCb(page, 'buy:qty:2');
      await botText(page, 'ashkan');
      await wait(page, 1500);
      await botCb(page, 'pay:card');
      await botText(page, '987654321');
      await wait(page, 1200);

      const orderId = await latestOrderId('service');
      await panelLogin(page);
      await approveOrder(page, orderId);

      await page.goto(SIM, { waitUntil: 'networkidle' });
      await wait(page, 1200);
      await botMenu(page, '🔗 سرویس های من');
      await wait(page, 2000);
    },
  },
  'menu': {
    file: 'task-04-menu-support',
    run: async (page) => {
      await page.goto(SIM, { waitUntil: 'networkidle' });
      await wait(page, 1200);
      await page.click('#btn-start');
      await wait(page, 2000);
      await botMenu(page, '📞 پشتیبانی');
      await wait(page, 2000);
      await botMenu(page, 'ℹ️ راهنما');
      await wait(page, 2000);
      await botMenu(page, '💰 کیف پول و دعوت');
      await wait(page, 2000);
    },
  },
  'services': {
    file: 'task-05-service-detail',
    run: async (page) => {
      await page.goto(SIM, { waitUntil: 'networkidle' });
      await wait(page, 1200);
      await page.click('#btn-start');
      await wait(page, 1400);
      await botMenu(page, '🎁 تست رایگان ۵۰۰ مگ');
      await wait(page, 2200);
      await botMenu(page, '🔗 سرویس های من');
      await wait(page, 1800);
      await botCb(page, 'svc:open:falcon_704512309_trial');
      await wait(page, 1800);
      await botCb(page, 'svc:vol:falcon_704512309_trial');
      await wait(page, 1400);
      await botCb(page, 'svc:days:falcon_704512309_trial');
      await wait(page, 1400);
      await botCb(page, 'svc:cfg:falcon_704512309_trial');
      await wait(page, 1600);
      await botCb(page, 'svc:refresh:falcon_704512309_trial');
      await wait(page, 1800);
      await botCb(page, 'svc:toggle:falcon_704512309_trial');
      await wait(page, 2000);
      await botCb(page, 'svc:toggle:falcon_704512309_trial');
      await wait(page, 1600);
      // تلاش برای حذف سرویس تست مستقیم از callback (باید بلاک شود)
      await page.evaluate(async () => {
        await fetch('/api/callback', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ data: 'svc:del:falcon_704512309_trial' }),
        });
      });
      await wait(page, 1800);
    },
  },
  'guide': {
    file: 'task-06-guide-page',
    run: async (page) => {
      await page.goto(SIM, { waitUntil: 'networkidle' });
      await wait(page, 1200);
      await page.click('#btn-start');
      await wait(page, 1400);
      await botMenu(page, '🎁 تست رایگان ۵۰۰ مگ');
      await wait(page, 2200);
      await botMenu(page, '🔗 سرویس های من');
      await wait(page, 1600);
      await botCb(page, 'svc:open:falcon_704512309_trial');
      await wait(page, 1800);
      // دکمه «راهنمای اتصال» حالا دکمه URL است و صفحه را مستقیم باز می‌کند
      const href = await page.getAttribute(
        '[data-url^="http://127.0.0.1:8010/s/"]',
        'data-url'
      );
      if (!href) throw new Error('دکمه URL راهنما پیدا نشد');
      await page.goto(href, { waitUntil: 'networkidle' });
      await wait(page, 2600);
      await page.evaluate(() => window.scrollBy(0, 150));
      await wait(page, 1800);
      try {
        await page.evaluate(() => {
          const tabs = document.querySelectorAll('.tabs .tab');
          if (tabs[2]) tabs[2].click();
        });
      } catch (e) {
        console.log('  (tab click skipped)', e.message.split('\n')[0]);
      }
      await wait(page, 1200);
      await page.evaluate(() => window.scrollBy(0, 420));
      await wait(page, 2200);
    },
  },
};

async function record(name, scenario) {
  await reset();
  const outDir = path.join(VIDEOS, 'raw-' + scenario.file);
  fs.rmSync(outDir, { recursive: true, force: true });
  fs.mkdirSync(outDir, { recursive: true });

  const browser = await chromium.launch({ channel: 'chrome' });
  const ctx = await browser.newContext({
    viewport: { width: 1280, height: 800 },
    recordVideo: { dir: outDir, size: { width: 1280, height: 800 } },
    locale: 'fa-IR',
  });
  const page = await ctx.newPage();
  page.on('pageerror', (err) => console.log('  pageerror:', err.message));
  try {
    await scenario.run(page);
  } catch (err) {
    console.log(`  !! ${name}: ${err.message}`);
    try { await page.screenshot({ path: path.join(outDir, 'error.png') }); } catch {}
  }
  await wait(page, 1200);
  await ctx.close();
  await browser.close();

  const files = fs.readdirSync(outDir).filter((f) => f.endsWith('.webm'));
  if (files.length) {
    fs.mkdirSync(VIDEOS, { recursive: true });
    fs.copyFileSync(path.join(outDir, files[0]), path.join(VIDEOS, `${scenario.file}.webm`));
    console.log(`✔ ${name} → docs/videos/${scenario.file}.webm`);
  } else {
    console.log(`✘ ${name}: no video`);
  }
}

const names = TASK === 'all' ? Object.keys(scenarios).filter((n) => n !== 'trial' || true) : [TASK];
for (const name of names) {
  if (!scenarios[name]) {
    console.log('unknown scenario', name);
    continue;
  }
  console.log('▶ recording', name);
  await record(name, scenarios[name]);
}
