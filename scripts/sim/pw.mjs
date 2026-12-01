// بارگذاری playwright از پوشه .tools (ماژول‌ها همان‌جا نصب شده‌اند)
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import path from 'node:path';

const here = path.dirname(fileURLToPath(import.meta.url));
const toolsDir = path.resolve(here, '..', '..', '.tools');
const require = createRequire(path.join(toolsDir, 'noop.js'));

export const { chromium } = require('playwright');
export const ROOT = path.resolve(here, '..', '..');
