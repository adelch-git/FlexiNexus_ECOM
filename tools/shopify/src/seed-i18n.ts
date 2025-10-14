import { shopifyClient, queries, mutations } from './client.ts';

async function main() {
  const client = shopifyClient();
  const locales = ['fr', 'en', 'es'];

  const res = await client.request(queries.productsBasic, { first: 30, query: null });
  const edges = res?.products?.edges || [];
  for (const edge of edges) {
    const id = edge.node.id as string;
    for (const locale of locales) {
      const title = edge.node.title as string;
      const translated = locale === 'fr' ? title : `${title} (${locale.toUpperCase()})`;
      const translations = [
        { locale, key: 'title', value: translated },
      ];
      const out = await client.request(mutations.translationsRegister, { resourceId: id, translations });
      const errs = out?.translationsRegister?.userErrors || [];
      if (errs.length) {
        console.error('translationsRegister errors for', id, errs);
      } else {
        console.log('translations set for', id, locale);
      }
    }
  }
}

main().catch((e) => {
  console.error(e);
  process.exit(1);
});
