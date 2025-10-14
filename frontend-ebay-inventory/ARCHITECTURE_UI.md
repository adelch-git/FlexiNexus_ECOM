# Architecture UI - eBay Inventory Mapping Wrapper

**Vision:** Leader mondial de la recommendation multi-marketplace IA-powered
**UX Goal:** Meilleure expérience utilisateur au monde
**Tech Stack:** État de l'art, best practices

---

## 🎯 VISION UI

### Proposition de Valeur
**"AI-Powered Multi-Marketplace Recommendations in Seconds"**

L'utilisateur upload un produit → En 2 secondes, il voit:
- 3 marketplaces comparés côte à côte
- Recommandations AI avec 91% de confiance
- Catégories suggérées automatiquement
- Business insights (quel marketplace choisir?)

### Persona
**Sarah, e-commerce seller:**
- 1000 produits à lister par mois
- Vend sur eBay, Amazon, Shopify
- Perd 30h/mois à choisir les catégories
- Veut maximiser ses ventes

---

## 🏗️ ARCHITECTURE TECHNIQUE

### Stack Ultra Premium

```
┌─────────────────────────────────────────────────────┐
│                 Next.js 14 App Router               │
│                  (React Server Components)           │
├─────────────────────────────────────────────────────┤
│  TypeScript 5.3  •  Strict Mode  •  Path Aliases   │
├─────────────────────────────────────────────────────┤
│                    UI Layer                         │
│  • Shadcn/ui (Premium Components)                   │
│  • Tailwind CSS 3.4 (Custom Design System)          │
│  • Framer Motion (Smooth Animations)                │
│  • Lucide Icons (Modern Icons)                      │
├─────────────────────────────────────────────────────┤
│                  State Management                   │
│  • Zustand (Lightweight, Fast)                      │
│  • TanStack Query v5 (Server State)                 │
│  • React Hook Form (Forms)                          │
├─────────────────────────────────────────────────────┤
│                Data Visualization                   │
│  • Recharts (Charts & Graphs)                       │
│  • React Confetti (Celebrations)                    │
│  • Progress Indicators (Custom)                     │
├─────────────────────────────────────────────────────┤
│                   API Layer                         │
│  • Axios (HTTP Client)                              │
│  • React Query (Caching & Sync)                     │
│  • Zod (Validation)                                 │
└─────────────────────────────────────────────────────┘
```

---

## 🎨 DESIGN SYSTEM

### Color Palette (Premium Dark Theme)

```css
/* Primary - AI Blue (Intelligence) */
--primary-50: #eff6ff;
--primary-500: #3b82f6;  /* Main */
--primary-900: #1e3a8a;

/* Success - Emerald (High Confidence) */
--success-500: #10b981;
--success-600: #059669;

/* Warning - Amber (Medium Confidence) */
--warning-500: #f59e0b;

/* Danger - Rose (Low Confidence) */
--danger-500: #ef4444;

/* Neutral - Slate (Premium Dark) */
--neutral-950: #020617;  /* Background */
--neutral-900: #0f172a;  /* Cards */
--neutral-800: #1e293b;  /* Borders */
--neutral-50: #f8fafc;   /* Text */
```

### Typography

```css
/* Headings - Inter (Modern, Clean) */
font-family: 'Inter', sans-serif;
font-weight: 700 (Bold), 600 (Semibold);

/* Body - Inter */
font-family: 'Inter', sans-serif;
font-weight: 400 (Regular), 500 (Medium);

/* Monospace - JetBrains Mono (Code, Data) */
font-family: 'JetBrains Mono', monospace;
```

### Spacing Scale

```
4px (1)  • 8px (2)  • 12px (3)  • 16px (4)
20px (5) • 24px (6) • 32px (8)  • 40px (10)
48px (12) • 64px (16) • 80px (20)
```

---

## 📱 PAGES & COMPONENTS

### 1. Dashboard (/)

**Layout:**
```
┌──────────────────────────────────────────────────────┐
│  [Logo]  eBay Inventory AI        [User] [Settings] │
├──────────────────────────────────────────────────────┤
│                                                       │
│   📊 Overview Stats                                  │
│   ┌───────────┬───────────┬───────────┬──────────┐  │
│   │ Products  │  AI Score │ Time      │ Success  │  │
│   │   1,234   │   91.3%   │ Saved     │   98%    │  │
│   │           │           │ 30h/mo    │          │  │
│   └───────────┴───────────┴───────────┴──────────┘  │
│                                                       │
│   🎯 Quick Actions                                   │
│   ┌─────────────────────────────────────────────┐   │
│   │  [Upload Product]  [Bulk Upload]  [History] │   │
│   └─────────────────────────────────────────────┘   │
│                                                       │
│   📈 Recent Recommendations                          │
│   [Product Card] [Product Card] [Product Card]       │
│                                                       │
└──────────────────────────────────────────────────────┘
```

**Components:**
- `<StatsCard />` - Animated stats with icons
- `<QuickActionButton />` - CTA buttons with hover effects
- `<ProductCard />` - Compact product preview
- `<RecentActivity />` - Timeline of actions

---

### 2. Single Product Recommendation (/recommend)

**Layout:**
```
┌──────────────────────────────────────────────────────┐
│  ← Back to Dashboard                                 │
├──────────────────────────────────────────────────────┤
│  Step 1: Upload Product                              │
│  ┌─────────────────────────────────────────────┐    │
│  │  📷 Drag & Drop Images                       │    │
│  │  📝 Product Details                          │    │
│  │     Title: ___________________________       │    │
│  │     Description: ____________________       │    │
│  │     Price: $___                              │    │
│  │                                               │    │
│  │  [Get AI Recommendations] →                  │    │
│  └─────────────────────────────────────────────┘    │
│                                                       │
│  Step 2: AI Processing (2s)                         │
│  ┌─────────────────────────────────────────────┐    │
│  │  🤖 AI Analyzing...                          │    │
│  │  [████████░░] 80%                            │    │
│  │  • Extracting concepts...                    │    │
│  │  • Classifying categories...                 │    │
│  │  • Comparing marketplaces...                 │    │
│  └─────────────────────────────────────────────┘    │
│                                                       │
│  Step 3: Results (Multi-Marketplace Comparison)     │
│  ┌──────────┬──────────┬──────────┐                │
│  │  AMAZON  │  SHOPIFY │   EBAY   │                │
│  │  91.3%   │  91.3%   │  89.5%   │  (Confidence) │
│  │          │          │          │                │
│  │ Category │ Category │ Category │                │
│  │ Aspects  │ Tags     │ Aspects  │                │
│  │ Price    │ Price    │ Price    │                │
│  │          │          │          │                │
│  │ [✓ Select] [✓ Select] [ Select] │              │
│  └──────────┴──────────┴──────────┘                │
│                                                       │
│  💡 Business Insight: Amazon & Shopify recommended  │
│     (91.3% confidence, better categories)           │
│                                                       │
│  [Export to CSV] [Save Draft] [Publish Now] →      │
│                                                       │
└──────────────────────────────────────────────────────┘
```

**Components:**
- `<ProductForm />` - Multi-step form with validation
- `<AIProcessing />` - Animated progress with steps
- `<MarketplaceCard />` - Individual marketplace result
- `<ComparisonView />` - Side-by-side comparison
- `<BusinessInsight />` - AI-generated insights
- `<ConfidenceMeter />` - Visual confidence indicator

---

### 3. Bulk Upload (/bulk)

**Layout:**
```
┌──────────────────────────────────────────────────────┐
│  Bulk Upload - Process 1000 Products                 │
├──────────────────────────────────────────────────────┤
│  Step 1: Upload CSV                                  │
│  ┌─────────────────────────────────────────────┐    │
│  │  📁 Drop CSV file here                       │    │
│  │     or click to browse                        │    │
│  │                                               │    │
│  │  ✓ Must contain: title, description, price   │    │
│  │  📄 Download template                         │    │
│  └─────────────────────────────────────────────┘    │
│                                                       │
│  Step 2: Configure                                   │
│  ┌─────────────────────────────────────────────┐    │
│  │  Target Marketplaces:                        │    │
│  │  [✓] Amazon  [✓] Shopify  [ ] eBay          │    │
│  │                                               │    │
│  │  Confidence Threshold: 85% [████░] 90%       │    │
│  │  (Auto-approve above 85%)                    │    │
│  └─────────────────────────────────────────────┘    │
│                                                       │
│  Step 3: Processing                                  │
│  ┌─────────────────────────────────────────────┐    │
│  │  🚀 Processing 1000 products...              │    │
│  │  [██████████████░░░░] 750/1000 (75%)        │    │
│  │                                               │    │
│  │  ⚡ Avg: 0.8s per product                    │    │
│  │  ⏱️ Time remaining: 3 minutes                │    │
│  │                                               │    │
│  │  Stats:                                       │    │
│  │  • High Confidence (>85%): 720 (72%)         │    │
│  │  • Medium (70-85%): 250 (25%)                │    │
│  │  • Low (<70%): 30 (3%)                       │    │
│  └─────────────────────────────────────────────┘    │
│                                                       │
│  [Pause] [Cancel] [View Results] →                  │
│                                                       │
└──────────────────────────────────────────────────────┘
```

**Components:**
- `<FileUpload />` - Drag & drop with preview
- `<ConfigPanel />` - Settings for batch processing
- `<BatchProgress />` - Real-time progress with stats
- `<ResultsSummary />` - Final results with breakdown

---

### 4. Results Review (/results/:batchId)

**Layout:**
```
┌──────────────────────────────────────────────────────┐
│  Batch Results - 1000 Products Processed ✓           │
├──────────────────────────────────────────────────────┤
│  Summary                                             │
│  ┌────────────────────────────────────────────┐     │
│  │  Success Rate: 97% (970/1000)              │     │
│  │  Avg Confidence: 88.5%                     │     │
│  │  Processing Time: 12 minutes               │     │
│  │  Time Saved: 28 hours (vs manual)          │     │
│  └────────────────────────────────────────────┘     │
│                                                       │
│  Filters: [All] [High Conf] [Medium] [Low]          │
│           [Amazon] [Shopify] [eBay]                  │
│                                                       │
│  Product List (Filterable Table)                     │
│  ┌──┬──────────┬────────┬────────┬────────┬──────┐  │
│  │✓│ Product  │ Amazon │Shopify │  eBay  │Action│  │
│  ├──┼──────────┼────────┼────────┼────────┼──────┤  │
│  │✓│ Sony WH..│ 91.3%  │ 91.3%  │ 89.5%  │ Edit │  │
│  │✓│ MacBook..│ 91.3%  │ 91.3%  │   -    │ Edit │  │
│  │✓│ Watch S..│ 87.2%  │ 88.1%  │ 85.0%  │ Edit │  │
│  │⚠│ Generic..│ 68.5%  │ 70.1%  │ 65.0%  │Review│  │
│  └──┴──────────┴────────┴────────┴────────┴──────┘  │
│                                                       │
│  [Export All] [Approve High Conf] [Review Low]      │
│                                                       │
└──────────────────────────────────────────────────────┘
```

**Components:**
- `<ResultsSummary />` - Aggregate stats with charts
- `<FilterBar />` - Multi-select filters
- `<ProductTable />` - Sortable, filterable table
- `<BulkActions />` - Batch approve/export

---

## 🎬 ANIMATIONS & INTERACTIONS

### Micro-interactions

1. **Button Hover:**
   ```
   Scale: 1.0 → 1.05
   Shadow: sm → lg
   Duration: 200ms
   Easing: cubic-bezier(0.4, 0, 0.2, 1)
   ```

2. **Card Entry:**
   ```
   Opacity: 0 → 1
   Y: 20px → 0
   Duration: 400ms
   Stagger: 100ms per card
   ```

3. **Confidence Meter:**
   ```
   Width: 0% → 91.3%
   Color: gray → green
   Duration: 1000ms
   Easing: ease-out
   ```

4. **AI Processing:**
   ```
   Pulse animation on AI icon
   Progress bar smooth increment
   Step checkmarks appear with bounce
   ```

5. **Success Celebration:**
   ```
   Confetti explosion on batch complete
   Success checkmark scales in
   Stats count up animation
   ```

### Page Transitions

```typescript
// Smooth page transitions
const pageVariants = {
  initial: { opacity: 0, y: 20 },
  animate: { opacity: 1, y: 0 },
  exit: { opacity: 0, y: -20 }
}
```

---

## 🚀 PERFORMANCE OPTIMIZATIONS

### React Server Components
- Dashboard rendered on server
- Instant page loads
- SEO optimized

### Code Splitting
```typescript
// Lazy load heavy components
const BulkUpload = lazy(() => import('./BulkUpload'))
const ResultsTable = lazy(() => import('./ResultsTable'))
```

### Image Optimization
```typescript
// Next.js Image with automatic optimization
<Image
  src={productImage}
  width={400}
  height={400}
  placeholder="blur"
  priority={false}
/>
```

### API Response Caching
```typescript
// React Query automatic caching
const { data } = useQuery({
  queryKey: ['recommendations', productId],
  queryFn: fetchRecommendations,
  staleTime: 5 * 60 * 1000, // 5 minutes
  cacheTime: 30 * 60 * 1000, // 30 minutes
})
```

---

## 📱 RESPONSIVE DESIGN

### Breakpoints

```css
/* Mobile First */
sm: 640px   /* Mobile landscape */
md: 768px   /* Tablet */
lg: 1024px  /* Desktop */
xl: 1280px  /* Large Desktop */
2xl: 1536px /* Ultra Wide */
```

### Mobile Adaptations

1. **Dashboard:**
   - Stats: 4 columns → 2 columns → 1 column
   - Product cards: Grid → Single column
   - Navigation: Desktop nav → Bottom tab bar

2. **Comparison View:**
   - Side-by-side → Vertical stack
   - Tabs for each marketplace
   - Swipe gestures

3. **Bulk Upload:**
   - Full wizard → Simplified flow
   - One step at a time
   - Mobile-optimized file picker

---

## ♿ ACCESSIBILITY (WCAG 2.1 AA)

### Requirements

- ✅ Keyboard navigation (Tab, Arrow keys)
- ✅ Screen reader support (ARIA labels)
- ✅ Color contrast ratio ≥ 4.5:1
- ✅ Focus indicators visible
- ✅ Alt text for all images
- ✅ Semantic HTML (h1, nav, main, etc.)

### Implementation

```tsx
// Example accessible button
<button
  aria-label="Get AI Recommendations"
  aria-describedby="ai-help-text"
  className="focus:ring-2 focus:ring-primary-500"
>
  Get Recommendations
</button>
```

---

## 🔒 SECURITY

### API Authentication

```typescript
// Axios interceptor with JWT
axios.interceptors.request.use(config => {
  const token = localStorage.getItem('auth_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})
```

### Input Validation

```typescript
// Zod schema validation
const productSchema = z.object({
  title: z.string().min(5).max(200),
  description: z.string().min(10).max(5000),
  price: z.number().positive().max(1000000),
})
```

### XSS Protection

```typescript
// Sanitize user input
import DOMPurify from 'dompurify'
const cleanDescription = DOMPurify.sanitize(userDescription)
```

---

## 📊 ANALYTICS & MONITORING

### Events to Track

```typescript
// User actions
analytics.track('Product Uploaded', { source: 'drag-drop' })
analytics.track('Recommendation Generated', { confidence: 0.913 })
analytics.track('Marketplace Selected', { marketplace: 'amazon' })
analytics.track('Bulk Process Started', { productCount: 1000 })

// Performance
analytics.track('Page Load Time', { duration: 1.2 })
analytics.track('API Response Time', { endpoint: '/recommend', duration: 2.3 })
```

### Error Tracking

```typescript
// Sentry integration
Sentry.init({
  dsn: process.env.NEXT_PUBLIC_SENTRY_DSN,
  environment: process.env.NODE_ENV,
})
```

---

## 🧪 TESTING STRATEGY

### Unit Tests (Vitest)
```typescript
// Component tests
describe('ConfidenceMeter', () => {
  it('displays correct confidence percentage', () => {
    render(<ConfidenceMeter confidence={0.913} />)
    expect(screen.getByText('91.3%')).toBeInTheDocument()
  })
})
```

### E2E Tests (Playwright)
```typescript
// User flow tests
test('user can upload product and get recommendations', async ({ page }) => {
  await page.goto('/recommend')
  await page.fill('[name="title"]', 'Sony WH-1000XM5')
  await page.click('button:text("Get Recommendations")')
  await expect(page.locator('.confidence')).toContainText('91.3%')
})
```

---

## 🎯 SUCCESS METRICS

### User Experience
- Page Load Time: < 1 second
- Time to Interactive: < 2 seconds
- First Contentful Paint: < 0.5 seconds
- Cumulative Layout Shift: < 0.1

### Business
- User Satisfaction: > 95%
- Task Completion Rate: > 98%
- Return User Rate: > 80%
- Recommendation Acceptance: > 90%

---

## 🚀 DEPLOYMENT

### Build Optimization
```json
// next.config.js
module.exports = {
  reactStrictMode: true,
  swcMinify: true,
  images: {
    domains: ['example.com'],
    formats: ['image/avif', 'image/webp'],
  },
  experimental: {
    optimizeCss: true,
    optimizePackageImports: ['lucide-react'],
  }
}
```

### Vercel Deployment
```bash
# Production deployment
vercel --prod

# Preview deployment
vercel
```

---

## 📚 DOCUMENTATION

### Developer Docs
- Component library (Storybook)
- API integration guide
- Testing guide
- Contribution guidelines

### User Docs
- Getting started tutorial
- Video walkthrough
- FAQs
- Troubleshooting

---

**Ready to build the world's best e-commerce recommendation UI! 🚀**

**Next:** Create Next.js 14 project structure with all premium components!
