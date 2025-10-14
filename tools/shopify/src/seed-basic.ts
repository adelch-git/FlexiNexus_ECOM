import { shopifyClient, mutations, queries, vendors, sampleTags } from './client.ts';

async function main() {
  const client = shopifyClient();
  const vends = vendors();
  const tags = sampleTags();

  // Create 20 simple products
  for (let i = 1; i <= 20; i++) {
    const title = `Produit simple ${i}`;
    const vendor = vends[i % vends.length];
    const productType = i % 2 === 0 ? 'Gourmet' : 'Lifestyle';
    const t = [tags[i % tags.length], 'cadeau'];

    const input = {
      title,
      status: 'ACTIVE',
      productType,
      vendor,
      tags: t,
      variants: [{ price: (20 + i).toFixed(2), sku: `SIMPLE-${i}` }],
    } as any;
    const res = await client.request(mutations.productCreate, { input });
    const errs = res?.productCreate?.userErrors || [];
    if (errs.length) {
      console.error('productCreate errors:', errs);
    } else {
      console.log('created product:', res.productCreate.product.handle);
    }
  }

  // Create 3 collections
  const collections = [
    { title: 'Cadeaux Premium' },
    { title: 'Idées pour les gourmets' },
    { title: 'Aventures & Photo' },
  ];

  for (const c of collections) {
    const res = await client.request(mutations.collectionCreate, { input: { title: c.title, ruleSet: null } });
    const errs = res?.collectionCreate?.userErrors || [];
    if (errs.length) {
      console.error('collectionCreate errors:', errs);
    } else {
      console.log('created collection:', res.collectionCreate.collection.handle);
    }
  }
}

main().catch((e) => {
  console.error(e);
  process.exit(1);
});
