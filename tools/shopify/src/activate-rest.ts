import 'dotenv/config';

async function main() {
  const shopDomain = process.env.SHOPIFY_SHOP_DOMAIN;
  const token = process.env.SHOPIFY_ACCESS_TOKEN;
  const version = process.env.SHOPIFY_API_VERSION || '2025-07';
  if (!shopDomain || !token) { console.error('Missing env'); process.exit(1); }
  const shop = shopDomain.replace('.myshopify.com', '');
  const base = `https://${shop}.myshopify.com/admin/api/${version}`;

  const res = await fetch(`${base}/products.json?limit=250`, {
    headers: { 'X-Shopify-Access-Token': token }
  });
  if (!res.ok) { console.error('list failed', res.status); process.exit(1); }
  const data = await res.json() as any;
  const products = (data.products || []).filter((p: any) => (p.title || '').startsWith('GiftGenie Product'));
  for (const p of products) {
    const body = { product: { id: p.id, status: 'active' } };
    const upd = await fetch(`${base}/products/${p.id}.json`, {
      method: 'PUT', headers: { 'X-Shopify-Access-Token': token, 'Content-Type': 'application/json' }, body: JSON.stringify(body)
    });
    if (!upd.ok) { console.error('activate failed', p.id, await upd.text()); process.exit(1); }
    console.log('activated', p.handle);
  }
}

main().catch((e)=>{ console.error(e); process.exit(1); });

