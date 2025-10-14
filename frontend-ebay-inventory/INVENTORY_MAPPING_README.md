# eBay Inventory Mapping Frontend

## Overview

Frontend application for eBay Inventory Mapping feature - connects to FlexiNexus backend to provide intelligent product mapping recommendations across marketplaces.

## Features

✅ **Complete Workflow**:
- Search for mapping recommendations
- Preview mappings before publishing
- Publish mappings with confirmation
- View success results

✅ **User Experience**:
- Step-by-step workflow with progress indicator
- Real-time validation
- Confidence scoring with visual indicators
- Marketplace filtering
- Error handling with user-friendly messages

✅ **Production Ready**:
- TypeScript for type safety
- React Server Components (Next.js 14)
- Tailwind CSS for styling
- shadcn/ui components
- Responsive design

## File Structure

```
src/
├── app/
│   └── inventory-mapping/
│       └── page.tsx                    # Main workflow page
├── components/
│   └── inventory-mapping/
│       ├── RecommendationCard.tsx      # Single recommendation card
│       ├── RecommendationsList.tsx     # Grid of recommendations
│       ├── MappingPreviewModal.tsx     # Preview modal
│       ├── PublishSuccessCard.tsx      # Success message
│       └── index.ts                    # Barrel exports
├── lib/
│   └── inventory-mapping-api.ts        # API client functions
├── types/
│   └── inventory-mapping.ts            # TypeScript types
└── hooks/
    └── use-toast.ts                    # Toast notifications
```

## API Integration

### Endpoints Used

1. **GET /connectors/ebay/health**
   - Health check for eBay Inventory Mapping API

2. **POST /connectors/ebay/recommend**
   - Get mapping recommendations
   - Parameters: ebay_item_id, target_marketplace, limit, min_confidence

3. **POST /connectors/ebay/preview**
   - Preview mapping before publishing
   - Parameters: ebay_item_id, target_marketplace, target_product_id

4. **POST /connectors/ebay/publish**
   - Publish mapping to production
   - Parameters: ebay_item_id, target_marketplace, target_product_id, sync_enabled, confirm

### Types

All types match the backend Pydantic models:
- `MappingRecommendation` - Recommendation with confidence score
- `MappingPreview` - Preview with warnings and estimates
- `PublishResult` - Publish result with mapping ID

## Setup & Installation

### 1. Install Dependencies

```bash
cd frontend-ebay-inventory
npm install
```

### 2. Configure Environment

Create `.env.local`:

```bash
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
```

### 3. Start Development Server

```bash
npm run dev
```

Frontend will be available at: http://localhost:3002

## Testing

### Prerequisites

1. **Backend Running**:
   ```bash
   cd FlexiNexus
   uvicorn flexinexus.main:app --reload --port 8000
   ```

2. **Environment Configured**:
   - `EBAY_CLIENT_ID` set in backend `.env`
   - `EBAY_CLIENT_SECRET` set in backend `.env`
   - `EBAY_ENV=sandbox` (recommended for testing)

### Test Workflow

1. **Navigate to Page**:
   - Open http://localhost:3002/inventory-mapping

2. **Enter eBay Item ID**:
   - Format: `v1|285612345678|0`
   - Get real eBay item IDs from your eBay account
   - Or use `EBAY_TEST_ITEM_ID` from environment

3. **Select Marketplace**:
   - Choose target marketplace (AMAZON, SHOPIFY, WALMART, etc.)

4. **Get Recommendations**:
   - Click "Get Recommendations"
   - Wait for API response (should be < 30s)

5. **Preview Recommendation**:
   - Click "Preview" on any recommendation card
   - Review warnings and estimated performance
   - Check ready-to-publish indicator

6. **Publish Mapping** (SANDBOX ONLY!):
   - Click "Confirm & Publish" in preview modal
   - View success message with mapping ID
   - Check auto-sync status

### Testing Tips

- **Use Sandbox**: Always test with `EBAY_ENV=sandbox` first
- **Real Item IDs**: Use actual item IDs from your eBay sandbox account
- **Check Logs**: Monitor browser console and backend logs for errors
- **Network Tab**: Use browser DevTools to inspect API calls
- **Safety**: Preview modal requires explicit confirmation before publishing

## Development

### Adding New Components

```typescript
// components/inventory-mapping/NewComponent.tsx
'use client'

import React from 'react'
// Your component code

export default function NewComponent() {
  // ...
}
```

### Adding New API Functions

```typescript
// lib/inventory-mapping-api.ts
export async function newApiFunction(params) {
  const response = await inventoryMappingClient.post('/new-endpoint', params)
  return response.data
}
```

### Adding New Types

```typescript
// types/inventory-mapping.ts
export interface NewType {
  field1: string
  field2: number
}
```

## Troubleshooting

### Common Issues

1. **"Unable to reach the server"**
   - Check if backend is running on port 8000
   - Verify `NEXT_PUBLIC_API_BASE_URL` in `.env.local`
   - Check CORS settings in backend

2. **"eBay credentials not configured"**
   - Ensure `EBAY_CLIENT_ID` and `EBAY_CLIENT_SECRET` are set in backend `.env`
   - Restart backend after changing environment variables

3. **"Invalid eBay Item ID"**
   - Format must be: `v1|item_id|version`
   - Example: `v1|285612345678|0`
   - Use real item IDs from your eBay account

4. **"No recommendations found"**
   - Item may not exist in sandbox
   - Try different item ID
   - Check backend logs for GraphQL errors

5. **TypeScript Errors**
   - Run `npm run type-check` to check for type errors
   - Ensure all dependencies are installed
   - Clear `.next` cache and rebuild

### Debug Mode

Enable debug logging in browser console:

```typescript
// Add to top of page.tsx
if (process.env.NODE_ENV === 'development') {
  console.log('[DEBUG] Inventory Mapping page loaded')
}
```

## Performance

- **Initial Load**: < 2s
- **API Calls**:
  - Recommendations: < 30s
  - Preview: < 10s
  - Publish: < 10s
- **Authentication**: < 10s (OAuth 2.0)

## Browser Support

- ✅ Chrome 90+
- ✅ Firefox 88+
- ✅ Safari 14+
- ✅ Edge 90+

## Security

- ✅ No credentials in frontend code
- ✅ All API calls go through backend
- ✅ Input validation before API calls
- ✅ Confirmation required for publish
- ✅ HTTPS in production

## Roadmap

- [ ] Batch processing for multiple items
- [ ] Mapping history and analytics
- [ ] Advanced filtering and search
- [ ] Export results to CSV/Excel
- [ ] Real-time sync status monitoring
- [ ] Mobile-optimized layout

## Contributing

When adding new features:

1. Follow existing file structure
2. Add TypeScript types
3. Include error handling
4. Add user feedback (toasts)
5. Update this README

## Support

For issues or questions:
- Check backend logs first
- Review browser console for errors
- Verify API endpoints in Network tab
- Check backend E2E tests for expected behavior

---

**FlexiNexus eBay Inventory Mapping** - Production-Ready Frontend
*Version 1.0.0*
