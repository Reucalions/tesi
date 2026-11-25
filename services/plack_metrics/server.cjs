// Read-only exporter of completed run measurements. No domain or Fabric APIs.
const fs = require('node:fs');
const http = require('node:http');
const path = require('node:path');

const directory = path.resolve(process.env.METRICS_DIRECTORY || '/registry');
const port = Number(process.env.METRICS_HTTP_PORT || 8900);
function files(extension) {
  const names = fs.readdirSync(directory).filter(name =>
    /^[A-Za-z0-9_-]+\.(prom|json)$/.test(name) && name.endsWith(extension)).sort();
  if (names.length > 512) throw new Error('Too many run measurements');
  return names.map(name => {
    const file = path.join(directory, name);
    const stat = fs.lstatSync(file);
    if (!stat.isFile() || stat.isSymbolicLink() || stat.size > 4 * 1024 * 1024)
      throw new Error('Invalid run measurement file');
    return fs.readFileSync(file, 'utf8');
  });
}
const server = http.createServer((request, response) => {
  if (request.method !== 'GET') {
    response.writeHead(405).end();
    return;
  }
  try {
    const route = new URL(request.url, 'http://localhost').pathname;
    response.setHeader('Cache-Control', 'no-store');
    if (route === '/metrics') {
      response.setHeader('Content-Type', 'text/plain; version=0.0.4; charset=utf-8');
      response.end(files('.prom').join('\n'));
    } else if (route === '/health') {
      const runs = files('.json').map(raw => JSON.parse(raw));
      response.setHeader('Content-Type', 'application/json');
      response.end(JSON.stringify({status:'ok', runs:runs.length, read_only:true}));
    } else if (route === '/api/runs') {
      response.setHeader('Content-Type', 'application/json');
      response.end(JSON.stringify(files('.json').map(raw => JSON.parse(raw))));
    } else {
      response.writeHead(404).end();
    }
  } catch (error) {
    response.writeHead(503, {'Content-Type':'application/json'});
    response.end(JSON.stringify({status:'unavailable', error:'Invalid metrics registry'}));
  }
});
server.listen(port, '0.0.0.0', () => {
  process.stdout.write(JSON.stringify({event:'metrics_exporter_listening', port:server.address().port})+'\n');
});
process.on('SIGTERM', () => server.close());
process.on('SIGINT', () => server.close());
