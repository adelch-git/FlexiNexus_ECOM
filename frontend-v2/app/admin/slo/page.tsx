'use client';

import { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { BarChart3, RefreshCw, Search, TrendingUp, TrendingDown } from 'lucide-react';
import { Card } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Badge } from '@/components/ui/badge';
import { apiClient } from '@/lib/api';
import { toast } from 'react-hot-toast';

interface SLO {
  coverage: number | null;
  p95_ms: number | null;
}

interface ConceptMetrics {
  concept: string;
  p95_ms: number | null;
  impressions_window: number;
}

interface ConceptDetail {
  lat_series: Array<[number, number]>;
  impr_series: Array<[number, number]>;
}

const platforms: Array<'ebay' | 'amazon' | 'shopify'> = ['ebay', 'amazon', 'shopify'];

function Sparkline({ values, color }: { values: number[]; color: string }) {
  const w = 360;
  const h = 80;
  const max = Math.max(1, ...values);
  
  const points = values.length > 1
    ? values.map((v, i) => `${(i / (values.length - 1)) * w},${h - (v / max) * h}`).join(' ')
    : `0,${h} ${w},${h}`;

  return (
    <svg width={w} height={h} className="opacity-90">
      <polyline fill="none" stroke={color} strokeWidth="2" points={points} />
    </svg>
  );
}

function MiniSparkline({ values, color }: { values: number[]; color: string }) {
  const w = 160;
  const h = 40;
  const max = Math.max(1, ...values);
  
  const points = values.length > 1
    ? values.map((v, i) => `${(i / (values.length - 1)) * w},${h - (v / max) * h}`).join(' ')
    : `0,${h} ${w},${h}`;

  return (
    <svg width={w} height={h} className="opacity-80">
      <polyline fill="none" stroke={color} strokeWidth="2" points={points} />
    </svg>
  );
}

export default function SLOPage() {
  const [data, setData] = useState<Record<string, SLO>>({});
  const [history, setHistory] = useState<Record<string, { p95: number[]; cov: number[] }>>({});
  const [selectedPlatform, setSelectedPlatform] = useState<'ebay' | 'amazon' | 'shopify'>('ebay');
  const [concepts, setConcepts] = useState<ConceptMetrics[]>([]);
  const [selectedConcept, setSelectedConcept] = useState('');
  const [conceptDetail, setConceptDetail] = useState<ConceptDetail | null>(null);
  const [conceptQuery, setConceptQuery] = useState('');
  const [sortKey, setSortKey] = useState<'impressions' | 'p95'>('impressions');
  const [sortDir, setSortDir] = useState<'asc' | 'desc'>('desc');
  const [isLoading, setIsLoading] = useState(false);

  const fetchSLO = async () => {
    setIsLoading(true);
    try {
      const results: Record<string, SLO> = {};
      
      for (const plat of platforms) {
        try {
          const res = await apiClient.post(`/ops/validate/empirical?platform=${plat}`);
          results[plat] = {
            coverage: res.data?.report?.coverage ?? null,
            p95_ms: res.data?.report?.p95_ms ?? null,
          };
        } catch (e) {
          results[plat] = { coverage: null, p95_ms: null };
        }
      }

      setData(results);
      
      setHistory((prev) => {
        const next: Record<string, { p95: number[]; cov: number[] }> = { ...prev };
        for (const plat of platforms) {
          const curr = next[plat] || { p95: [], cov: [] };
          const p95v = results[plat]?.p95_ms ?? 0;
          const covv = Math.round((results[plat]?.coverage ?? 0) * 100);
          curr.p95 = [...curr.p95.slice(-19), Math.max(0, p95v)];
          curr.cov = [...curr.cov.slice(-19), Math.max(0, covv)];
          next[plat] = curr;
        }
        return next;
      });
    } catch (error) {
      toast.error('Failed to fetch SLO metrics');
    } finally {
      setIsLoading(false);
    }
  };

  const fetchConcepts = async (plat: 'ebay' | 'amazon' | 'shopify') => {
    try {
      const res = await apiClient.get(`/ops/slo/concepts?platform=${plat}&limit=50&window_seconds=3600`);
      setConcepts(res.data.concepts || []);
    } catch (error) {
      setConcepts([]);
    }
  };

  const fetchConceptDetail = async (plat: 'ebay' | 'amazon' | 'shopify', concept: string) => {
    try {
      const res = await apiClient.get(
        `/ops/slo/concept_detail?platform=${plat}&concept=${encodeURIComponent(concept)}&window_seconds=${24 * 3600}`
      );
      setConceptDetail(res.data);
    } catch (error) {
      setConceptDetail(null);
    }
  };

  useEffect(() => {
    fetchSLO();
    const interval = setInterval(fetchSLO, 15000);
    return () => clearInterval(interval);
  }, []);

  useEffect(() => {
    fetchConcepts(selectedPlatform);
  }, [selectedPlatform]);

  useEffect(() => {
    if (selectedConcept) {
      fetchConceptDetail(selectedPlatform, selectedConcept);
    }
  }, [selectedConcept, selectedPlatform]);

  const filteredConcepts = concepts
    .filter((c) => !conceptQuery || c.concept.toLowerCase().includes(conceptQuery.toLowerCase()))
    .sort((a, b) => {
      const av = sortKey === 'impressions' ? (a.impressions_window || 0) : (a.p95_ms || 0);
      const bv = sortKey === 'impressions' ? (b.impressions_window || 0) : (b.p95_ms || 0);
      return sortDir === 'desc' ? bv - av : av - bv;
    });

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="p-2 bg-violet-500/10 rounded-lg">
            <BarChart3 className="w-6 h-6 text-violet-500" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-white">SLO & Health Monitoring</h1>
            <p className="text-slate-400">Service Level Objectives and coverage metrics</p>
          </div>
        </div>

        <Button onClick={fetchSLO} disabled={isLoading} variant="outline" size="icon">
          <RefreshCw className={`w-4 h-4 ${isLoading ? 'animate-spin' : ''}`} />
        </Button>
      </div>

      {/* Platform SLO Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {platforms.map((plat) => {
          const slo = data[plat] || { coverage: null, p95_ms: null };
          const cov = slo.coverage != null ? `${Math.round(slo.coverage * 100)}%` : 'N/A';
          const p95 = slo.p95_ms != null ? `${slo.p95_ms} ms` : 'N/A';
          const h = history[plat] || { p95: [], cov: [] };
          
          const coverageGood = slo.coverage != null && slo.coverage >= 0.8;
          const p95Good = slo.p95_ms != null && slo.p95_ms <= 1000;

          return (
            <motion.div
              key={plat}
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: platforms.indexOf(plat) * 0.1 }}
            >
              <Card className="bg-slate-900/50 border-slate-800 p-6 hover:border-slate-700 transition-colors">
                <div className="flex items-center justify-between mb-4">
                  <h3 className="text-lg font-semibold text-white uppercase">{plat}</h3>
                  <Badge
                    variant="outline"
                    className={
                      coverageGood && p95Good
                        ? 'border-emerald-500/20 text-emerald-400'
                        : 'border-orange-500/20 text-orange-400'
                    }
                  >
                    {coverageGood && p95Good ? 'Healthy' : 'Degraded'}
                  </Badge>
                </div>

                <div className="grid grid-cols-2 gap-6">
                  <div>
                    <div className="flex items-center gap-2 text-sm text-slate-400 mb-2">
                      Coverage
                      {coverageGood ? (
                        <TrendingUp className="w-4 h-4 text-emerald-400" />
                      ) : (
                        <TrendingDown className="w-4 h-4 text-orange-400" />
                      )}
                    </div>
                    <p className={`text-2xl font-bold ${coverageGood ? 'text-emerald-400' : 'text-orange-400'}`}>
                      {cov}
                    </p>
                    <div className="mt-2">
                      <MiniSparkline values={h.cov} color="#22c55e" />
                    </div>
                  </div>

                  <div>
                    <div className="flex items-center gap-2 text-sm text-slate-400 mb-2">
                      p95 Latency
                      {p95Good ? (
                        <TrendingUp className="w-4 h-4 text-emerald-400" />
                      ) : (
                        <TrendingDown className="w-4 h-4 text-orange-400" />
                      )}
                    </div>
                    <p className={`text-2xl font-bold ${p95Good ? 'text-emerald-400' : 'text-orange-400'}`}>
                      {p95}
                    </p>
                    <div className="mt-2">
                      <MiniSparkline values={h.p95} color="#eab308" />
                    </div>
                  </div>
                </div>
              </Card>
            </motion.div>
          );
        })}
      </div>

      {/* Platform Selector */}
      <Card className="bg-slate-900/50 border-slate-800 p-4">
        <div className="flex items-center gap-4">
          <label className="text-sm font-medium text-slate-300">Selected Platform:</label>
          <select
            value={selectedPlatform}
            onChange={(e) => setSelectedPlatform(e.target.value as any)}
            className="bg-slate-800 border border-slate-700 rounded-lg px-4 py-2 text-white focus:outline-none focus:ring-2 focus:ring-violet-500"
          >
            {platforms.map((p) => (
              <option key={p} value={p}>
                {p.toUpperCase()}
              </option>
            ))}
          </select>
        </div>
      </Card>

      {/* Concepts Heatmap */}
      <Card className="bg-slate-900/50 border-slate-800 p-6">
        <h2 className="text-lg font-semibold text-white mb-4">
          Concepts Heatmap - {selectedPlatform.toUpperCase()} (1h window)
        </h2>

        {/* Filters */}
        <div className="flex items-center gap-4 mb-6">
          <div className="flex-1 relative">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-500" />
            <Input
              value={conceptQuery}
              onChange={(e) => setConceptQuery(e.target.value)}
              placeholder="Filter by concept name..."
              className="pl-10 bg-slate-800 border-slate-700 text-white"
            />
          </div>

          <div className="flex items-center gap-2">
            <label className="text-sm text-slate-300">Sort by:</label>
            <select
              value={sortKey}
              onChange={(e) => setSortKey(e.target.value as any)}
              className="bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white"
            >
              <option value="impressions">Impressions</option>
              <option value="p95">P95 Latency</option>
            </select>

            <Button
              onClick={() => setSortDir(sortDir === 'desc' ? 'asc' : 'desc')}
              variant="outline"
              size="sm"
            >
              {sortDir === 'desc' ? '↓' : '↑'}
            </Button>
          </div>
        </div>

        {/* Heatmap Grid */}
        <div className="grid grid-cols-2 md:grid-cols-5 lg:grid-cols-10 gap-2">
          {filteredConcepts.map((c) => {
            const p95 = c.p95_ms ?? 0;
            const imp = c.impressions_window ?? 0;
            const heat = Math.min(1, p95 / 1000); // normalize
            const bg = `rgba(234, 179, 8, ${0.15 + heat * 0.65})`; // yellow heat
            const isSelected = c.concept === selectedConcept;

            return (
              <button
                key={c.concept}
                onClick={() => setSelectedConcept(c.concept)}
                className={`rounded-lg px-2 py-3 text-xs text-left border transition-all hover:scale-105 ${
                  isSelected
                    ? 'border-violet-500 ring-2 ring-violet-500/20'
                    : 'border-slate-700 hover:border-violet-500/50'
                }`}
                style={{ backgroundColor: bg }}
              >
                <div className="truncate font-medium text-white/90" title={c.concept}>
                  {c.concept}
                </div>
                <div className="text-[10px] text-slate-300 mt-1">p95: {p95 || 'N/A'} ms</div>
                <div className="text-[10px] text-slate-400">impr: {imp}</div>
              </button>
            );
          })}
        </div>

        {/* Concept Detail Drill-down */}
        {selectedConcept && conceptDetail && (
          <div className="mt-8 pt-8 border-t border-slate-800">
            <h3 className="text-lg font-semibold text-white mb-4">
              Drill-down: <span className="text-violet-400">{selectedConcept}</span>
            </h3>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <Card className="bg-slate-800/50 border-slate-700 p-4">
                <h4 className="text-sm font-medium text-slate-300 mb-3">Latency (24h)</h4>
                <Sparkline
                  values={(conceptDetail.lat_series || []).map((x) => x[1])}
                  color="#60a5fa"
                />
              </Card>

              <Card className="bg-slate-800/50 border-slate-700 p-4">
                <h4 className="text-sm font-medium text-slate-300 mb-3">Impressions (24h)</h4>
                <Sparkline
                  values={(conceptDetail.impr_series || []).map((x) => x[1])}
                  color="#34d399"
                />
              </Card>
            </div>
          </div>
        )}
      </Card>
    </div>
  );
}
