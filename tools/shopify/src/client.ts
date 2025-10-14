import 'dotenv/config';
import { GraphQLClient, gql } from 'graphql-request';

export function getEnv(name: string, required = true): string {
  const val = process.env[name];
  if (!val && required) {
    throw new Error(`Missing env: ${name}`);
  }
  return val || '';
}

export function shopifyClient() {
  const shopDomain = getEnv('SHOPIFY_SHOP_DOMAIN');
  const token = getEnv('SHOPIFY_ACCESS_TOKEN');
  const version = getEnv('SHOPIFY_API_VERSION') || '2024-10';
  const shop = shopDomain.replace('.myshopify.com', '');
  const url = `https://${shop}.myshopify.com/admin/api/${version}/graphql.json`;
  const client = new GraphQLClient(url, {
    headers: {
      'X-Shopify-Access-Token': token,
      'Content-Type': 'application/json',
    },
  });
  return client;
}

export const mutations = {
  productCreate: gql`
    mutation productCreate($input: ProductInput!) {
      productCreate(input: $input) {
        product { id title handle }
        userErrors { field message }
      }
    }
  `,
  collectionCreate: gql`
    mutation collectionCreate($input: CollectionInput!) {
      collectionCreate(input: $input) {
        collection { id title handle }
        userErrors { field message }
      }
    }
  `,
  metafieldsSet: gql`
    mutation metafieldsSet($ownerId: ID!, $metafields: [MetafieldsSetInput!]!) {
      metafieldsSet(metafields: $metafields, ownerId: $ownerId) {
        metafields { key namespace value type }
        userErrors { field message }
      }
    }
  `,
  productDelete: gql`
    mutation productDelete($input: ProductDeleteInput!) {
      productDelete(input: $input) {
        deletedProductId
        userErrors { field message }
      }
    }
  `,
  collectionDelete: gql`
    mutation collectionDelete($id: ID!) {
      collectionDelete(id: $id) {
        deletedCollectionId
        userErrors { field message }
      }
    }
  `,
  translationsRegister: gql`
    mutation translationsRegister($resourceId: ID!, $translations: [TranslationInput!]!) {
      translationsRegister(resourceId: $resourceId, translations: $translations) {
        userErrors { field message }
      }
    }
  `,
};

export const queries = {
  productsBasic: gql`
    query products($first: Int!, $query: String) {
      products(first: $first, query: $query) {
        edges { node { id title handle vendor productType tags } }
      }
    }
  `,
  collectionsBasic: gql`
    query collections($first: Int!, $query: String) {
      collections(first: $first, query: $query) {
        edges { node { id title handle } }
      }
    }
  `,
};

export function vendors() {
  return ['Maison Étoile', 'Nordik Craft', 'Urban Lab', 'BluePeak'];
}

export function sampleTags() {
  return ['cadeau', 'gastronomie_de_luxe', 'peche', 'photo', 'minimaliste', 'romantique', 'senior', 'teen'];
}

