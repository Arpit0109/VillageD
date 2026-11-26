import { chromium } from '../frontend/node_modules/playwright/index.mjs';
import fs from 'node:fs';

const baseURL = 'http://127.0.0.1:5173';
const screenshotDir = new URL('./screenshots/', import.meta.url);
fs.mkdirSync(screenshotDir, { recursive: true });

const browser = await chromium.launch({
  headless: true,
  executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe',
});
const context = await browser.newContext({ viewport: { width: 1366, height: 768 } });
const page = await context.newPage();
const consoleErrors = [];
const pageErrors = [];
const failedResponses = [];
page.on('console', message => {
  if (message.type() === 'error') consoleErrors.push(message.text());
});
page.on('pageerror', error => pageErrors.push(error.message));
page.on('response', response => {
  if (response.status() >= 400 && response.request().resourceType() !== 'image') {
    failedResponses.push({ status: response.status(), method: response.request().method(), url: response.url() });
  }
});

const results = [];
const record = (feature, status, detail = '') => results.push({ feature, status, detail });
const screenshot = async name => page.screenshot({ path: new URL(`${name}.png`, screenshotDir).pathname.slice(1), fullPage: true });

try {
  await page.goto(baseURL, { waitUntil: 'networkidle' });
  record('Unauthenticated landing', (await page.getByText('Authorized Official Role-Based Access Control').count()) ? 'PASS' : 'FAILED');
  await screenshot('01-login');

  await page.getByRole('button', { name: /Authenticate & Access Dashboard/ }).click();
  await page.waitForTimeout(2500);
  await screenshot('post-login');
  const loggedIn = await page.getByRole('button', { name: /Main Dashboard/i }).count() > 0;
  record('Administrator login', loggedIn ? 'PASS' : 'FAILED', loggedIn ? '' : 'Dashboard navigation did not appear');
  if (!loggedIn) throw new Error('Administrator login did not reach the dashboard');
  await screenshot('02-dashboard');

  const navItems = [
    ['Village Directory', /Village Directory/i],
    ['Population Analytics', /Population Analytics/i],
    ['Village Amenities', /Amenities|Infrastructure/i],
    ['AI Priority Analysis', /Priority|XGBoost/i],
    ['SHAP Explainability', /SHAP|Explainability/i],
    ['GIS Hotspot Map', /GIS|Hotspot/i],
    ['Project Management', /Project/i],
    ['Budget Optimization', /Budget|Optimization/i],
    ['What-If Simulator', /Scenario|What-If/i],
    ['Complaints Management', /Complaint|Grievance/i],
    ['Reports & Export', /Report/i],
    ['System Settings', /Settings|System/i],
  ];
  for (const [label, heading] of navItems) {
    try {
      await page.getByRole('button', { name: new RegExp(label, 'i') }).click();
      await page.waitForTimeout(label === 'Complaints Management' ? 5000 : 1800);
      const visible = await page.locator('main').getByText(heading).first().isVisible().catch(() => false);
      record(label, visible ? 'PASS' : 'PARTIALLY WORKING', visible ? 'Page rendered' : 'Page rendered but expected heading was not found');
    } catch (error) {
      record(label, 'FAILED', error.message.split('\n')[0]);
    }
  }

  await page.getByRole('button', { name: /Budget Optimization/i }).click();
  await page.waitForTimeout(1200);
  const optimizeButton = page.getByRole('button', { name: /Run.*Optimization|Optimize/i }).first();
  if (await optimizeButton.count()) {
    await optimizeButton.click();
    await page.waitForTimeout(5000);
    const hasOptimal = await page.getByText(/OPTIMAL|Selected Projects/i).first().isVisible().catch(() => false);
    record('Browser budget optimization', hasOptimal ? 'PASS' : 'PARTIALLY WORKING');
    await screenshot('03-budget-optimization');
  }

  await page.getByRole('button', { name: /Complaints Management/i }).click();
  await page.waitForTimeout(5000);
  const classifier = page.locator('textarea').first();
  await classifier.fill('The village transformer failed and there has been no electricity for three days.');
  await page.waitForTimeout(300);
  await classifier.fill('The drinking water borewell pump is broken and families have no water.');
  await page.waitForTimeout(2500);
  const waterVisible = await page.getByText('Water', { exact: true }).first().isVisible().catch(() => false);
  record('Debounced complaint classification', waterVisible ? 'PASS' : 'PARTIALLY WORKING');
  await screenshot('04-complaints');

  const sizes = [
    ['desktop', 1920, 1080], ['laptop', 1366, 768], ['tablet', 768, 1024], ['mobile', 390, 844],
  ];
  await page.getByRole('button', { name: /Main Dashboard/i }).click();
  for (const [name, width, height] of sizes) {
    await page.setViewportSize({ width, height });
    await page.waitForTimeout(600);
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth > document.documentElement.clientWidth + 2);
    record(`Responsive ${name} ${width}x${height}`, overflow ? 'FAILED' : 'PASS', overflow ? 'Horizontal overflow detected' : 'No page-level horizontal overflow');
    await screenshot(`responsive-${name}`);
  }

  await page.setViewportSize({ width: 1366, height: 768 });
  await page.getByRole('button', { name: /Logout/i }).click();
  await page.getByText('Authorized Official Role-Based Access Control').waitFor();
  await page.reload({ waitUntil: 'networkidle' });
  const stayedLoggedOut = await page.getByText('Authorized Official Role-Based Access Control').isVisible();
  record('Logout persistence after refresh', stayedLoggedOut ? 'PASS' : 'FAILED');
} finally {
  const output = { results, consoleErrors, pageErrors, failedResponses };
  fs.writeFileSync(new URL('./browser_results.json', import.meta.url), JSON.stringify(output, null, 2));
  await browser.close();
}
