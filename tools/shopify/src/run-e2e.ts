import 'dotenv/config';
import { spawnSync } from 'node:child_process';
import { GraphQLClient, gql } from 'graphql-request';
import { getEnv } from './client.ts';

async function getHealth(appUrl: string) {
  const res = await fetch(`${appUrl.replace(/\/$/, '')}/healthz`);
  if (!res.ok) throw new Error(`healthz failed: ${res.status}`);
  return await res.json();
}

async function postJSON(url: string, body?: any, headers?: Record<string, string>) {
  const res = await fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', ...(headers || {}) },
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!res.ok) throw new Error(`${url} -> HTTP ${res.status}`);
  return await res.json();
}

async function countSeededProducts(shopDomain: string, token: string, version: string) {
  const shop = shopDomain.replace('.myshopify.com', '');
  const url = `https://${shop}.myshopify.com/admin/api/${version}/graphql.json`;
  const client = new GraphQLClient(url, {
    headers: { 'X-Shopify-Access-Token': token, 'Content-Type': 'application/json' },
  });
  const q = gql`
    query products($first: Int!, $query: String) {
      products(first: $first, query: $query) { edges { node { id } } }
    }
  `;
  const vendors = ['Maison Étoile', 'Nordik Craft', 'Urban Lab', 'BluePeak'];
  const filter = vendors.map(v => `vendor:${JSON.stringify(v)}`).join(' OR ');
  const data = await client.request(q, { first: 250, query: filter });
  const edges = data?.products?.edges || [];
  return edges.length;
}

async function main() {
  const appUrl = getEnv('APP_URL');
  const shop = getEnv('SHOPIFY_SHOP_DOMAIN');
  const version = getEnv('SHOPIFY_API_VERSION');
  const token = getEnv('SHOPIFY_ACCESS_TOKEN');
  const adminToken = getEnv('ADMIN_TOKEN');

  console.log('1) healthz');
  const health = await getHealth(appUrl);
  console.log(JSON.stringify(health, null, 2));

  if (token) {
    console.log('2) register webhooks');
    const wh = spawnSync('node', ['--loader', 'ts-node/esm', 'src/webhooks-register.ts'], {
      cwd: __dirname + '/..', stdio: 'inherit'
    });
    if (wh.status !== 0) throw new Error('webhooks:register failed');

    console.log('3) seeding basic');
    if (spawnSync('node', ['--loader', 'ts-node/esm', 'src/seed-basic.ts'], { cwd: __dirname + '/..', stdio: 'inherit' }).status !== 0)
      throw new Error('seed:basic failed');
    console.log('3b) seeding variants');
    if (spawnSync('node', ['--loader', 'ts-node/esm', 'src/seed-variants.ts'], { cwd: __dirname + '/..', stdio: 'inherit' }).status !== 0)
      throw new Error('seed:variants failed');
    console.log('3c) seeding metafields');
    if (spawnSync('node', ['--loader', 'ts-node/esm', 'src/seed-metafields.ts'], { cwd: __dirname + '/..', stdio: 'inherit' }).status !== 0)
      throw new Error('seed:metafields failed');
    console.log('3d) seeding i18n');
    if (spawnSync('node', ['--loader', 'ts-node/esm', 'src/seed-i18n.ts'], { cwd: __dirname + '/..', stdio: 'inherit' }).status !== 0)
      throw new Error('seed:i18n failed');
    console.log('3e) seeding bundles');
    if (spawnSync('node', ['--loader', 'ts-node/esm', 'src/seed-bundles.ts'], { cwd: __dirname + '/..', stdio: 'inherit' }).status !== 0)
      throw new Error('seed:bundles failed');
  } else {
    console.log('[public mode] skipping webhooks and seeds (no SHOPIFY_ACCESS_TOKEN)');
  }

  const seeded = await countSeededProducts(shop, token, version);
  console.log(`seeded products (vendors subset) = ${seeded}`);

  console.log('4) process_jobs');
  const pj = await postJSON(`${appUrl.replace(/\/$/, '')}/ops/shopify/process_jobs`, undefined, { 'X-Admin-Token': adminToken });
  console.log(JSON.stringify(pj, null, 2));

  console.log('5) validate empirical');
  const ev = await postJSON(`${appUrl.replace(/\/$/, '')}/ops/validate/empirical?platform=shopify`);
  console.log(JSON.stringify(ev, null, 2));

  console.log('6) trending snapshot');
  const tr = await fetch(`${appUrl.replace(/\/$/, '')}/api/v1/trending?platform=shopify`);
  const trends = await tr.json();
  console.log(JSON.stringify(trends, null, 2));

  console.log('\n=== SUMMARY ===');
  console.log('- healthz.shopify.configured =', !!(health?.platforms?.shopify?.configured));
  console.log('- webhooks: registered (see logs above)');
  console.log('- seeded products (subset count) =', seeded);
  console.log('- empirical coverage =', ev?.report?.coverage, 'p95_ms =', ev?.report?.p95_ms);
  console.log('- app proxy test URL =', `https://${shop}/apps/gift-genie/search?q=cadeau`);
}

main().catch((e) => { console.error(e); process.exit(1); });
