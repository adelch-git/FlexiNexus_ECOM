import { shopifyClient, queries, mutations } from './client.ts';

async function main() {
  const client = shopifyClient();

  const res = await client.request(queries.productsBasic, { first: 50, query: null });
  const edges = res?.products?.edges || [];
  for (const edge of edges) {
    const id = edge.node.id as string;
    const metafields = [
      { namespace: 'custom', key: 'audience', type: 'single_line_text_field', value: 'senior' },
      { namespace: 'custom', key: 'style', type: 'single_line_text_field', value: 'luxury' },
      { namespace: 'custom', key: 'occasion', type: 'single_line_text_field', value: 'anniversary' },
      { namespace: 'custom', key: 'material', type: 'single_line_text_field', value: 'leather' },
      { namespace: 'custom', key: 'persona', type: 'single_line_text_field', value: 'gourmet' },
    ];
    const out = await client.request(mutations.metafieldsSet, { ownerId: id, metafields });
    const errs = out?.metafieldsSet?.userErrors || [];
    if (errs.length) {
      console.error('metafieldsSet errors for', id, errs);
    } else {
      console.log('metafields set for', id);
    }
  }
}

main().catch((e) => {
  console.error(e);
  process.exit(1);
});
