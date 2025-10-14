import { shopifyClient, queries, mutations, vendors } from './client.ts';

async function main() {
  const client = shopifyClient();
  const vends = vendors();
  const query = vends.map(v => `vendor:${JSON.stringify(v)}`).join(' OR ');

  const res = await client.request(queries.productsBasic, { first: 100, query });
  const products = (res?.products?.edges || []).map((e: any) => e.node);
  for (const p of products) {
    try {
      await client.request(mutations.productDelete, { input: { id: p.id } });
      console.log('deleted product', p.handle);
    } catch (e) {
      console.error('delete product failed', p.id, e);
    }
  }

  const rc = await client.request(queries.collectionsBasic, { first: 50, query: 'title:Cadeaux Premium OR title:Idées pour les gourmets OR title:Aventures & Photo' });
  const collections = (rc?.collections?.edges || []).map((e: any) => e.node);
  for (const c of collections) {
    try {
      await client.request(mutations.collectionDelete, { id: c.id });
      console.log('deleted collection', c.handle);
    } catch (e) {
      console.error('delete collection failed', c.id, e);
    }
  }
}

main().catch((e) => {
  console.error(e);
  process.exit(1);
});
