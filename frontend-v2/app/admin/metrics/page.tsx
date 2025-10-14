'use client';

import { useState, useEffect, useRef } from 'react';
import { motion } from 'framer-motion';
import { Activity, RefreshCw, TrendingUp, Zap, Clock, MousePointerClick } from 'lucide-react';
import { Card } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Checkbox } from '@/components/ui/checkbox';
import { Label } from '@/components/ui/label';
import { apiClient } from '@/lib/api';
import { toast } from 'react-hot-toast';

interface MetricsLite {
  requests_total?: number;
  responses_non_empty?: number;
  latency_p95_ms?: number;
  latency_p95_ms_5m?: number;
  latency_p95_ms_1h?: number;
  latency_p95_ms_24h?: number;
  ctr?: number;
  by_platform?: Record<string, PlatformMetrics>;
}

interface PlatformMetrics {
  requests_total?: number;
  responses_non_empty?: number;
  latency_p95_ms?: number;
  latency_p95_ms_5m?: number;
  latency_p95_ms_1h?: number;
  latency_p95_ms_24h?: number;
  ctr?: number;
  latency_samples?: number[];
}

interface MetricsResponse {
  status: string;
  timestamp: string;
  platform_default: string;
  preheated_concepts: string[];
  catalog_counts: Record<string, Record<string, number>>;
  metrics_lite: MetricsLite;
  sla?: { hot_ms: number; cold_ms: number };
}

// Sparkline Component
function Sparkline({ samples, color = '#22c55e' }: { samples: number[]; color?: string }) {
  const canvasRef = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas || !samples || samples.length === 0) return;
    
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const w = canvas.width;
    const h = canvas.height;
    
    ctx.clearRect(0, 0, w, h);
    
    const max = Math.max(...samples);
    const min = Math.min(...samples);
    const dx = w / Math.max(1, samples.length - 1);
    
    const normalize = (v: number) => {
      if (max === min) return h / 2;
      return h - ((v - min) / (max - min)) * (h - 2) - 1;
    };

    ctx.strokeStyle = color;
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    
    samples.forEach((v, i) => {
      const x = i * dx;
      const y = normalize(v);
      if (i === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    });
    
    ctx.stroke();
  }, [samples, color]);

  return <canvas ref={canvasRef} width={160} height={36} className="opacity-80" />;
}

// Progress Bar Component
function ProgressBar({ value, max = 1, color = 'bg-emerald-500' }: { value: number; max?: number; color?: string }) {
  const percentage = Math.min(100, (value / (max || 1)) * 100);
  
  return (
    <div className="w-full h-2 bg-slate-800 rounded-full overflow-hidden">
      <div
        className={`${color} h-full rounded-full transition-all duration-300`}
        style={{ width: `${percentage}%` }}
      />
    </div>
  );
}

export default function MetricsPage() {
  const [data, setData] = useState<MetricsResponse | null>(null);
  const [seasonal, setSeasonal] = useState<Record<string, boolean>>({});
  const [slaMode, setSLAMode] = useState(false);
  const [sla, setSLA] = useState({ hot_ms: 1000, cold_ms: 2500 });
  const [isLoading, setIsLoading] = useState(false);

  const loadMetrics = async () => {
    setIsLoading(true);
    try {
      const [metricsRes, biasRes] = await Promise.all([
        apiClient.get<MetricsResponse>('/admin/metrics-lite'),
        apiClient.get<{ status: string; platforms: Record<string, boolean> }>('/admin/seasonal/bias'),
      ]);

      setData(metricsRes.data);
      if (metricsRes.data.sla) {
        setSLA(metricsRes.data.sla);
      }
      setSeasonal(biasRes.data.platforms || {});
    } catch (error: any) {
      toast.error('Failed to load metrics');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    loadMetrics();
    const interval = setInterval(loadMetrics, 5000);
    return () => clearInterval(interval);
  }, []);

  const toggleSeasonalBias = async (platform: string, enabled: boolean) => {
    try {
      await apiClient.post('/admin/seasonal/bias', null, {
        params: { platform, enabled },
      });
      toast.success(`Holiday boost ${enabled ? 'enabled' : 'disabled'} for ${platform}`);
      setSeasonal({ ...seasonal, [platform]: enabled });
    } catch (error) {
      toast.error('Failed to toggle seasonal bias');
    }
  };

  const toggleAllBias = async (enabled: boolean) => {
    try {
      await apiClient.post('/admin/seasonal/bias/all', null, { params: { enabled } });
      toast.success(`Holiday boost ${enabled ? 'enabled' : 'disabled'} for all platforms`);
      await loadMetrics();
    } catch (error) {
      toast.error('Failed to toggle seasonal bias');
    }
  };

  const getSLAClass = (ms?: number | null): string => {
    if (!slaMode) return 'text-white';
    if (ms == null) return 'text-slate-400';
    if (ms <= sla.hot_ms) return 'text-emerald-400';
    if (ms <= sla.cold_ms) return 'text-yellow-400';
    return 'text-red-400';
  };

  if (!data) {
    return (
      <div className="flex items-center justify-center h-96">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-emerald-500 mx-auto mb-4" />
          <p className="text-slate-400">Loading metrics...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="p-2 bg-green-500/10 rounded-lg">
            <Activity className="w-6 h-6 text-green-500" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-white">Metrics Dashboard</h1>
            <p className="text-slate-400">Real-time performance monitoring</p>
          </div>
        </div>

        <div className="flex items-center gap-3">
          {/* SLA Legend */}
          <div className="hidden md:flex items-center gap-2 text-xs">
            <Badge variant="outline" className="border-emerald-500/20 text-emerald-300">
              ≤ {sla.hot_ms} ms
            </Badge>
            <Badge variant="outline" className="border-yellow-500/20 text-yellow-300">
              ≤ {sla.cold_ms} ms
            </Badge>
            <Badge variant="outline" className="border-red-500/20 text-red-300">
              &gt; {sla.cold_ms} ms
            </Badge>
          </div>

          <Button
            onClick={() => setSLAMode(!slaMode)}
            variant={slaMode ? 'default' : 'outline'}
            size="sm"
            className={slaMode ? 'bg-emerald-600 hover:bg-emerald-500' : ''}
          >
            SLA Mode: {slaMode ? 'ON' : 'OFF'}
          </Button>

          <Button onClick={loadMetrics} disabled={isLoading} variant="outline" size="icon">
            <RefreshCw className={`w-4 h-4 ${isLoading ? 'animate-spin' : ''}`} />
          </Button>
        </div>
      </div>

      {/* Global Metrics */}
      <Card className="bg-slate-900/50 border-slate-800 p-6">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-semibold text-white">Global Metrics</h2>
          <p className="text-sm text-slate-400">Last updated: {new Date(data.timestamp).toLocaleTimeString()}</p>
        </div>

        <div className="grid grid-cols-2 md:grid-cols-4 gap-6">
          <div>
            <div className="flex items-center gap-2 text-sm text-slate-400 mb-2">
              <TrendingUp className="w-4 h-4" />
              Total Requests
            </div>
            <p className="text-3xl font-bold text-white">{data.metrics_lite.requests_total ?? 0}</p>
          </div>

          <div>
            <div className="flex items-center gap-2 text-sm text-slate-400 mb-2">
              <Zap className="w-4 h-4" />
              Non-Empty Responses
            </div>
            <p className="text-3xl font-bold text-emerald-400">{data.metrics_lite.responses_non_empty ?? 0}</p>
          </div>

          <div>
            <div className="flex items-center gap-2 text-sm text-slate-400 mb-2">
              <Clock className="w-4 h-4" />
              p95 Latency
            </div>
            <p className={`text-3xl font-bold ${getSLAClass(data.metrics_lite.latency_p95_ms)}`}>
              {data.metrics_lite.latency_p95_ms ?? 0} ms
            </p>
          </div>

          <div>
            <div className="flex items-center gap-2 text-sm text-slate-400 mb-2">
              <MousePointerClick className="w-4 h-4" />
              CTR
            </div>
            <p className="text-3xl font-bold text-blue-400">
              {((data.metrics_lite.ctr ?? 0) * 100).toFixed(2)}%
            </p>
          </div>
        </div>

        {/* Time Windows */}
        <div className="grid grid-cols-3 gap-4 mt-6 pt-6 border-t border-slate-800">
          <div className="text-center">
            <p className="text-xs text-slate-500 mb-1">p95 (5min)</p>
            <p className={`text-lg font-semibold ${getSLAClass(data.metrics_lite.latency_p95_ms_5m)}`}>
              {data.metrics_lite.latency_p95_ms_5m ?? 0} ms
            </p>
          </div>
          <div className="text-center">
            <p className="text-xs text-slate-500 mb-1">p95 (1hour)</p>
            <p className={`text-lg font-semibold ${getSLAClass(data.metrics_lite.latency_p95_ms_1h)}`}>
              {data.metrics_lite.latency_p95_ms_1h ?? 0} ms
            </p>
          </div>
          <div className="text-center">
            <p className="text-xs text-slate-500 mb-1">p95 (24h)</p>
            <p className={`text-lg font-semibold ${getSLAClass(data.metrics_lite.latency_p95_ms_24h)}`}>
              {data.metrics_lite.latency_p95_ms_24h ?? 0} ms
            </p>
          </div>
        </div>
      </Card>

      {/* Platform Metrics */}
      <Card className="bg-slate-900/50 border-slate-800 p-6">
        <h2 className="text-lg font-semibold text-white mb-6">Metrics by Platform</h2>

        <div className="space-y-4">
          {Object.entries(data.metrics_lite.by_platform || {}).map(([platform, metrics]) => (
            <motion.div
              key={platform}
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              className="p-4 bg-slate-800/50 border border-slate-700 rounded-lg"
            >
              <div className="flex items-center justify-between mb-4">
                <div className="flex items-center gap-3">
                  <h3 className="font-medium text-white uppercase">{platform}</h3>
                  <Badge variant="outline" className="border-slate-600 text-slate-400">
                    {metrics.requests_total ?? 0} req
                  </Badge>
                </div>

                {/* Seasonal Bias Toggle */}
                {(platform === 'ebay' || platform === 'shopify') && (
                  <div className="flex items-center gap-2">
                    <Checkbox
                      id={`seasonal-${platform}`}
                      checked={seasonal[platform] || false}
                      onCheckedChange={(checked) => toggleSeasonalBias(platform, checked as boolean)}
                    />
                    <Label htmlFor={`seasonal-${platform}`} className="text-sm text-slate-300 cursor-pointer">
                      Holiday Boost
                    </Label>
                  </div>
                )}
              </div>

              <div className="grid grid-cols-2 md:grid-cols-8 gap-4 text-sm">
                <div>
                  <p className="text-xs text-slate-500 mb-1">Requests</p>
                  <p className="text-white font-medium">{metrics.requests_total ?? 0}</p>
                  <ProgressBar
                    value={metrics.requests_total ?? 0}
                    max={data.metrics_lite.requests_total || 1}
                    color="bg-blue-500"
                  />
                </div>

                <div>
                  <p className="text-xs text-slate-500 mb-1">Non-Empty</p>
                  <p className="text-white font-medium">{metrics.responses_non_empty ?? 0}</p>
                </div>

                <div>
                  <p className="text-xs text-slate-500 mb-1">p95</p>
                  <p className={`font-medium ${getSLAClass(metrics.latency_p95_ms)}`}>
                    {metrics.latency_p95_ms ?? 0} ms
                  </p>
                </div>

                <div>
                  <p className="text-xs text-slate-500 mb-1">p95 (5m)</p>
                  <p className={`font-medium ${getSLAClass(metrics.latency_p95_ms_5m)}`}>
                    {metrics.latency_p95_ms_5m ?? 0} ms
                  </p>
                </div>

                <div>
                  <p className="text-xs text-slate-500 mb-1">p95 (1h)</p>
                  <p className={`font-medium ${getSLAClass(metrics.latency_p95_ms_1h)}`}>
                    {metrics.latency_p95_ms_1h ?? 0} ms
                  </p>
                </div>

                <div>
                  <p className="text-xs text-slate-500 mb-1">p95 (24h)</p>
                  <p className={`font-medium ${getSLAClass(metrics.latency_p95_ms_24h)}`}>
                    {metrics.latency_p95_ms_24h ?? 0} ms
                  </p>
                </div>

                <div>
                  <p className="text-xs text-slate-500 mb-1">CTR</p>
                  <p className="text-white font-medium">
                    {((metrics.ctr ?? 0) * 100).toFixed(2)}%
                  </p>
                </div>

                <div>
                  <p className="text-xs text-slate-500 mb-1">Latency Trend</p>
                  <Sparkline samples={metrics.latency_samples || []} color="#22c55e" />
                </div>
              </div>
            </motion.div>
          ))}
        </div>
      </Card>

      {/* Global Controls */}
      <Card className="bg-slate-900/50 border-slate-800 p-6">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-lg font-semibold text-white">Holiday Boost - All Platforms</h3>
            <p className="text-sm text-slate-400">Enable seasonal biasing for all platforms at once</p>
          </div>
          <div className="flex gap-2">
            <Button
              onClick={() => toggleAllBias(true)}
              className="bg-emerald-600 hover:bg-emerald-500 text-white"
            >
              Enable All
            </Button>
            <Button onClick={() => toggleAllBias(false)} variant="outline">
              Disable All
            </Button>
          </div>
        </div>
      </Card>

      {/* Preheated Concepts */}
      <Card className="bg-slate-900/50 border-slate-800 p-6">
        <h3 className="text-lg font-semibold text-white mb-4">Preheated Concepts</h3>
        <div className="flex flex-wrap gap-2">
          {data.preheated_concepts && data.preheated_concepts.length > 0 ? (
            data.preheated_concepts.map((concept) => (
              <Badge key={concept} variant="outline" className="border-slate-700 text-slate-300">
                {concept}
              </Badge>
            ))
          ) : (
            <p className="text-slate-400">No concepts preheated</p>
          )}
        </div>
      </Card>
    </div>
  );
}
