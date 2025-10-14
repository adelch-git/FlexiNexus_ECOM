import { shopifyClient, queries, mutations } from './client.ts';

async function main() {
  const client = shopifyClient();
  const res = await client.request(queries.productsBasic, { first: 50, query: 'tag:cadeau' });
  const products = (res?.products?.edges || []).map((e: any) => e.node);
  const groups: any[] = [];
  for (let i = 0; i < products.length; i += 3) {
    groups.push(products.slice(i, i + 3));
  }
  let idx = 1;
  for (const g of groups) {
    if (g.length < 2) continue;
    const title = `Kit cadeau ${idx}`;
    const input: any = {
      title,
      status: 'ACTIVE',
      productType: 'Bundle',
      vendor: 'Urban Lab',
      tags: ['cadeau', 'bundle'],
      variants: [{ price: (99 + idx).toFixed(2), sku: `BUNDLE-${idx}` }],
      metafields: [],
    };
    const out = await client.request(mutations.productCreate, { input });
    const pId = out?.productCreate?.product?.id;
    const errs = out?.productCreate?.userErrors || [];
    if (errs.length || !pId) {
      console.error('bundle create errors:', errs);
      continue;
    }
    // Link items via metafields (string list of product IDs for simplicity)
    const mf = [
      {
        namespace: 'custom',
        key: 'bundle_items',
        type: 'json',
        value: JSON.stringify(g.map((x: any) => x.id)),
      },
    ];
    await client.request(mutations.metafieldsSet, { ownerId: pId, metafields: mf });
    console.log('created bundle:', pId);
    idx++;
  }
}

main().catch((e) => {
  console.error(e);
  process.exit(1);
});
