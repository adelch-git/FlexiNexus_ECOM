import { shopifyClient, mutations, vendors, sampleTags } from './client.ts';

async function main() {
  const client = shopifyClient();
  const vends = vendors();
  const tags = sampleTags();

  const sizes = ['S', 'M', 'L'];
  const colors = ['Noir', 'Bleu', 'Rouge'];
  const materials = ['Coton', 'Cuir', 'Laine'];

  for (let i = 1; i <= 8; i++) {
    const title = `Produit variantes ${i}`;
    const vendor = vends[i % vends.length];
    const productType = 'Apparel';
    const t = [tags[i % tags.length], 'cadeau'];

    const variants: any[] = [];
    for (const s of sizes) {
      for (const c of colors) {
        variants.push({ price: (49 + i).toFixed(2), sku: `VAR-${i}-${s}-${c}`, options: [s, c] });
      }
    }

    const input: any = {
      title,
      status: 'ACTIVE',
      productType,
      vendor,
      tags: t,
      options: ['Taille', 'Couleur'],
      variants,
    };
    const res = await client.request(mutations.productCreate, { input });
    const errs = res?.productCreate?.userErrors || [];
    if (errs.length) {
      console.error('productCreate errors:', errs);
    } else {
      console.log('created variant product:', res.productCreate.product.handle);
    }
  }
}

main().catch((e) => {
  console.error(e);
  process.exit(1);
});
