import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const PUBLIC_DIR = path.join(__dirname, 'public');
const DATA_DIR = path.join(__dirname, 'data');
const STATE_FILE = path.join(DATA_DIR, 'state.json');

fs.mkdirSync(DATA_DIR, { recursive: true });

const MIME_TYPES = {
  '.html': 'text/html; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.js': 'application/javascript; charset=utf-8',
  '.mjs': 'application/javascript; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.webmanifest': 'application/manifest+json; charset=utf-8',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.png': 'image/png',
  '.webp': 'image/webp',
  '.svg': 'image/svg+xml',
  '.ico': 'image/x-icon',
};

function readState() {
  try {
    if (fs.existsSync(STATE_FILE)) {
      const raw = fs.readFileSync(STATE_FILE, 'utf-8');
      return JSON.parse(raw);
    }
  } catch (err) {
    console.error('[state] read error:', err.message);
  }
  return null;
}

function writeState(data) {
  const tmp = STATE_FILE + '.tmp';
  fs.writeFileSync(tmp, JSON.stringify(data, null, 2), 'utf-8');
  fs.renameSync(tmp, STATE_FILE);
}

function sendJson(res, status, obj) {
  const body = JSON.stringify(obj);
  res.writeHead(status, {
    'Content-Type': 'application/json; charset=utf-8',
    'Cache-Control': 'no-store',
  });
  res.end(body);
}

function csvEscape(val) {
  const s = String(val ?? '');
  if (/[",\n\r]/.test(s)) return `"${s.replace(/"/g, '""')}"`;
  return s;
}

function buildCsv(state) {
  const rows = [
    ['大类', '细项名称', '细项预算(元)', '日期', '支出说明/商家', '金额(元)', '付款人', '款项状态', '备注'],
  ];
  const groups = state?.budgetGroups || [];
  for (const g of groups) {
    for (const item of g.items || []) {
      const entries = item.entries || [];
      if (entries.length === 0) {
        rows.push([g.title, item.name, item.budget, '', '（暂无支出记录）', 0, '', '', '']);
      } else {
        for (const e of entries) {
          rows.push([
            g.title,
            item.name,
            item.budget,
            e.date || '',
            e.title || '',
            Number(e.amount) || 0,
            e.payer || '',
            e.status || '',
            e.note || '',
          ]);
        }
      }
    }
  }
  return '\uFEFF' + rows.map((r) => r.map(csvEscape).join(',')).join('\r\n');
}

const server = http.createServer((req, res) => {
  const urlObj = new URL(req.url || '/', `http://${req.headers.host || 'localhost'}`);
  const pathname = decodeURIComponent(urlObj.pathname);

  if (pathname === '/api/state' && req.method === 'GET') {
    const state = readState();
    return sendJson(res, 200, { ok: true, state });
  }

  if (pathname === '/api/state' && (req.method === 'PUT' || req.method === 'POST')) {
    let body = '';
    let size = 0;
    req.on('data', (chunk) => {
      size += chunk.length;
      if (size > 5 * 1024 * 1024) {
        req.destroy();
        return;
      }
      body += chunk.toString('utf-8');
    });
    req.on('end', () => {
      try {
        const parsed = JSON.parse(body);
        parsed.updatedAt = new Date().toISOString();
        writeState(parsed);
        sendJson(res, 200, { ok: true, updatedAt: parsed.updatedAt });
      } catch (err) {
        sendJson(res, 400, { ok: false, error: 'Invalid JSON payload' });
      }
    });
    return;
  }

  if (pathname === '/api/export.csv' && req.method === 'GET') {
    const state = readState();
    const csv = buildCsv(state || {});
    res.writeHead(200, {
      'Content-Type': 'text/csv; charset=utf-8',
      'Content-Disposition': 'attachment; filename="xiangjiangwan-232-budget.csv"',
      'Cache-Control': 'no-store',
    });
    res.end(csv);
    return;
  }

  // Static files
  let relPath = pathname === '/' ? '/index.html' : pathname;
  const fullPath = path.normalize(path.join(PUBLIC_DIR, relPath));
  if (!fullPath.startsWith(PUBLIC_DIR)) {
    res.writeHead(403);
    res.end('Forbidden');
    return;
  }

  fs.stat(fullPath, (err, stat) => {
    if (err || !stat.isFile()) {
      res.writeHead(404);
      res.end('Not found');
      return;
    }
    const ext = path.extname(fullPath).toLowerCase();
    const mime = MIME_TYPES[ext] || 'application/octet-stream';
    const isMedia = ['.jpg', '.jpeg', '.png', '.webp'].includes(ext);
    res.writeHead(200, {
      'Content-Type': mime,
      'Cache-Control': isMedia ? 'public, max-age=86400' : 'no-cache',
    });
    fs.createReadStream(fullPath).pipe(res);
  });
});

const PORT = Number(process.env.PORT) || 8232;
server.listen(PORT, '0.0.0.0', () => {
  console.log(`Lucien & 拯 · 乾道湘江湾 232㎡ 装修中枢 running at http://0.0.0.0:${PORT}`);
});
