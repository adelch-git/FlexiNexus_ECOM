import 'dotenv/config';
import { GraphQLClient, gql } from 'graphql-request';
import { getEnv } from './client.ts';

const mutation = gql`
  mutation webhookSubscriptionCreate($topic: WebhookSubscriptionTopic!, $webhookSubscription: WebhookSubscriptionInput!) {
    webhookSubscriptionCreate(topic: $topic, webhookSubscription: $webhookSubscription) {
      userErrors { field message }
      webhookSubscription { id topic format }
    }
  }
`;

async function main() {
  const shopDomain = getEnv('SHOPIFY_SHOP_DOMAIN');
  const token = process.env['SHOPIFY_ACCESS_TOKEN'];
  if (!token) {
    console.log('[webhooks:register] no-op (public mode: SHOPIFY_ACCESS_TOKEN not set)');
    process.exit(0);
  }
  const version = getEnv('SHOPIFY_API_VERSION') || '2024-10';
  const appUrl = getEnv('APP_URL');
  const shop = shopDomain.replace('.myshopify.com', '');
  const url = `https://${shop}.myshopify.com/admin/api/${version}/graphql.json`;
  const client = new GraphQLClient(url, {
    headers: { 'X-Shopify-Access-Token': token, 'Content-Type': 'application/json' }
  });

  const callbackUrl = `${appUrl.replace(/\/$/, '')}/webhooks/shopify`;
  const topics = [
    'PRODUCTS_CREATE', 'PRODUCTS_UPDATE',
    'COLLECTIONS_CREATE', 'COLLECTIONS_UPDATE',
    'TRANSLATIONS_CREATE', 'TRANSLATIONS_UPDATE'
  ];

  for (const t of topics) {
    const res = await client.request(mutation, {
      topic: t,
      webhookSubscription: { callbackUrl, format: 'JSON' }
    });
    const errs = res?.webhookSubscriptionCreate?.userErrors || [];
    if (errs.length) {
      console.error('webhook create errors for', t, errs);
    } else {
      console.log('webhook registered:', t, res.webhookSubscriptionCreate.webhookSubscription?.id);
    }
  }
}

main().catch((e) => { console.error(e); process.exit(1); });
