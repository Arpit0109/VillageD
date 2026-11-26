import { chromium } from '../frontend/node_modules/playwright/index.mjs';
const browser = await chromium.launch({ headless: true, executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe' });
const page = await browser.newPage({ viewport: { width: 390, height: 844 } });
await page.goto('http://127.0.0.1:5173', { waitUntil: 'networkidle' });
await page.getByRole('button', { name: /Authenticate & Access Dashboard/ }).click();
await page.waitForTimeout(2500);
console.log(await page.evaluate(() => ({
  clientWidth: document.documentElement.clientWidth,
  scrollWidth: document.documentElement.scrollWidth,
  offenders: [...document.querySelectorAll('body *')].map(element => {
    const rect = element.getBoundingClientRect();
    return { tag: element.tagName, className: element.className?.toString().slice(0, 180), left: rect.left, right: rect.right, width: rect.width };
  }).filter(item => item.right > document.documentElement.clientWidth + 2 || item.left < -2).sort((a, b) => b.right - a.right).slice(0, 12),
})));
await browser.close();
