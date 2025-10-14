import 'dotenv/config';

async function main() {
  const shopDomain = process.env.SHOPIFY_SHOP_DOMAIN;
  const token = process.env.SHOPIFY_ACCESS_TOKEN;
  const version = process.env.SHOPIFY_API_VERSION || '2025-07';
  if (!shopDomain || !token) {
    console.error('Missing SHOPIFY_SHOP_DOMAIN or SHOPIFY_ACCESS_TOKEN');
    process.exit(1);
  }
  const shop = shopDomain.replace('.myshopify.com', '');
  const base = `https://${shop}.myshopify.com/admin/api/${version}`;

  const vendors = ['Maison Étoile', 'Nordik Craft', 'Urban Lab'];
  const tags = ['cadeau', 'peche', 'photo'];

  // Create 5 simple products via REST
  for (let i = 1; i <= 5; i++) {
    const body = {
      product: {
        title: `GiftGenie Product ${i}`,
        product_type: i % 2 === 0 ? 'Gourmet' : 'Lifestyle',
        vendor: vendors[i % vendors.length],
        tags: tags.join(', '),
        status: 'active',
        variants: [
          { price: (19 + i).toFixed(2), sku: `GG-${i}` }
        ]
      }
    };
    const res = await fetch(`${base}/products.json`, {
      method: 'POST',
      headers: {
        'X-Shopify-Access-Token': token,
        'Content-Type': 'application/json'
      },
      body: JSON.stringify(body)
    });
    if (!res.ok) {
      const txt = await res.text();
      console.error('product create failed', res.status, txt);
      process.exit(1);
    } else {
      const data = await res.json();
      console.log('created product', data?.product?.handle || data);
    }
  }
}

main().catch((e) => { console.error(e); process.exit(1); });
