import http from 'node:http';
import https from 'node:https';
import { readFileSync } from 'node:fs';

const key = readFileSync('/run/model-key', 'utf8').trim();
if (!/^sk-[A-Za-z0-9_-]+$/.test(key)) throw new Error('Invalid model key file');

http.createServer((req, res) => {
  if (req.method !== 'POST' || req.url !== '/v1/responses') {
    res.writeHead(404).end();
    return;
  }
  const upstream = https.request({
    hostname: 'api.openai.com',
    port: 443,
    path: '/v1/responses',
    method: 'POST',
    headers: {
      authorization: 'Bearer ' + key,
      'content-type': 'application/json',
      accept: 'text/event-stream, application/json',
    },
    timeout: 1800000,
  }, reply => {
    if (reply.statusCode >= 300) {
      reply.resume();
      res.writeHead(reply.statusCode >= 400 ? reply.statusCode : 502).end();
      return;
    }
    res.writeHead(reply.statusCode, {
      'content-type': reply.headers['content-type'] ?? 'application/octet-stream',
    });
    reply.on('error', () => res.destroy());
    reply.pipe(res);
  });
  upstream.on('timeout', () => upstream.destroy());
  upstream.on('error', () => {
    if (res.headersSent) res.destroy();
    else res.writeHead(502).end();
  });
  req.on('error', () => upstream.destroy());
  res.on('close', () => upstream.destroy());
  req.pipe(upstream);
}).listen(8080, '172.30.245.2');
