'use client';

import { useState, useEffect } from 'react';
import { GitCompare, Download, TrendingUp, RotateCcw, RefreshCw, CheckCircle2, XCircle, AlertCircle } from 'lucide-react';
import { Card } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Badge } from '@/components/ui/badge';
import { apiClient } from '@/lib/api';
import { toast } from 'react-hot-toast';

interface EmpiricalMetrics {
  coverage?: number;
  p_at_1?: number;
  p_at_3?: number;
  p_at_5?: number;
  p95_ms?: number;
}

interface CompareReport {
  from: string;
  to: string;
  empirical?: {
    from?: EmpiricalMetrics;
    to?: EmpiricalMetrics;
  };
  concepts?: {
    added?: string[];
    removed?: string[];
    pruned?: string[];
  };
}

export default function VersionComparePage() {
  const [platform, setPlatform] = useState('ebay');
  const [vFrom, setVFrom] = useState('v0.1');
  const [vTo, setVTo] = useState('v0.2');
  const [report, setReport] = useState<CompareReport | null>(null);
  const [isLoading, setIsLoading] = useState(false);

  const loadComparison = async () => {
    setIsLoading(true);
    try {
      const res = await apiClient.get('/admin/ontology/compare', {
        params: { platform, v_from: vFrom, v_to: vTo },
      });
      setReport(res.data.report);
    } catch (error: any) {
      toast.error('Failed to load comparison');
      setReport(null);
    } finally {
      setIsLoading(false);
    }
  };

  const downloadReport = (format: 'json' | 'csv') => {
    const url = `${window.location.origin}/admin/ontology/compare?platform=${encodeURIComponent(
      platform
    )}&v_from=${encodeURIComponent(vFrom)}&v_to=${encodeURIComponent(vTo)}&download=${format}`;
    window.open(url, '_blank');
  };

  const promoteVersion = async (version: string) => {
    if (!confirm(`Promote version ${version} to production for ${platform}?`)) return;

    try {
      await apiClient.post('/admin/ontology/version/promote', null, {
        params: { platform, version },
      });
      toast.success(`Version ${version} promoted`);
    } catch (error) {
      toast.error('Promotion failed');
    }
  };

  useEffect(() => {
    if (platform && vFrom && vTo) {
      loadComparison();
    }
  }, [platform, vFrom, vTo]);

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center gap-3">
        <div className="p-2 bg-cyan-500/10 rounded-lg">
          <GitCompare className="w-6 h-6 text-cyan-500" />
        </div>
        <div>
          <h1 className="text-2xl font-bold text-white">Version Compare</h1>
          <p className="text-slate-400">Compare ontology versions and metrics</p>
        </div>
      </div>

      {/* Configuration */}
      <Card className="bg-slate-900/50 border-slate-800 p-6">
        <div className="grid grid-cols-1 md:grid-cols-5 gap-4 items-end">
          <div className="space-y-2">
            <Label className="text-slate-300">Platform</Label>
            <select
              value={platform}
              onChange={(e) => setPlatform(e.target.value)}
              className="w-full bg-slate-800 border border-slate-700 text-white rounded-lg px-4 py-2.5"
            >
              <option value="ebay">eBay</option>
              <option value="shopify">Shopify</option>
              <option value="amazon">Amazon</option>
            </select>
          </div>

          <div className="space-y-2">
            <Label className="text-slate-300">From Version</Label>
            <Input
              value={vFrom}
              onChange={(e) => setVFrom(e.target.value)}
              className="bg-slate-800 border-slate-700 text-white"
              placeholder="v0.1"
            />
          </div>

          <div className="flex items-center justify-center">
            <GitCompare className="w-5 h-5 text-slate-500" />
          </div>

          <div className="space-y-2">
            <Label className="text-slate-300">To Version</Label>
            <Input
              value={vTo}
              onChange={(e) => setVTo(e.target.value)}
              className="bg-slate-800 border-slate-700 text-white"
              placeholder="v0.2"
            />
          </div>

          <Button onClick={loadComparison} disabled={isLoading} className="bg-cyan-600 hover:bg-cyan-500">
            {isLoading ? (
              <>
                <RefreshCw className="w-4 h-4 mr-2 animate-spin" />
                Loading...
              </>
            ) : (
              <>
                <RefreshCw className="w-4 h-4 mr-2" />
                Compare
              </>
            )}
          </Button>
        </div>
      </Card>

      {/* Download Options */}
      <div className="flex gap-2">
        <Button onClick={() => downloadReport('json')} variant="outline" size="sm">
          <Download className="w-4 h-4 mr-2" />
          Download JSON
        </Button>
        <Button onClick={() => downloadReport('csv')} variant="outline" size="sm">
          <Download className="w-4 h-4 mr-2" />
          Download CSV
        </Button>
      </div>

      {!report ? (
        <Card className="bg-slate-900/50 border-slate-800 p-12">
          <div className="text-center text-slate-400">
            <GitCompare className="w-12 h-12 mx-auto mb-3 opacity-50" />
            <p>Configure versions above and click Compare to see results</p>
          </div>
        </Card>
      ) : (
        <>
          {/* Empirical Metrics */}
          <Card className="bg-slate-900/50 border-slate-800 p-6">
            <h2 className="text-lg font-semibold text-white mb-6">Empirical Metrics Comparison</h2>
            
            <div className="grid grid-cols-2 gap-8">
              <div>
                <div className="flex items-center gap-2 mb-4">
                  <Badge variant="outline" className="border-slate-700">From: {report.from}</Badge>
                </div>
                <div className="space-y-1 text-sm">
                  <div className="flex justify-between">
                    <span className="text-slate-400">Coverage:</span>
                    <span className="text-white">
                      {report.empirical?.from?.coverage !== undefined
                        ? `${(report.empirical.from.coverage * 100).toFixed(1)}%`
                        : 'N/A'}
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-400">P@1/P@3/P@5:</span>
                    <span className="text-white">
                      {report.empirical?.from
                        ? `${(report.empirical.from.p_at_1 ?? 0).toFixed(2)} / ${(
                            report.empirical.from.p_at_3 ?? 0
                          ).toFixed(2)} / ${(report.empirical.from.p_at_5 ?? 0).toFixed(2)}`
                        : 'N/A'}
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-400">p95 Latency:</span>
                    <span className="text-white">
                      {report.empirical?.from?.p95_ms !== undefined
                        ? `${report.empirical.from.p95_ms} ms`
                        : 'N/A'}
                    </span>
                  </div>
                </div>
              </div>

              <div>
                <div className="flex items-center gap-2 mb-4">
                  <Badge variant="outline" className="border-cyan-500/20 text-cyan-400">
                    To: {report.to}
                  </Badge>
                </div>
                <div className="space-y-1 text-sm">
                  <div className="flex justify-between">
                    <span className="text-slate-400">Coverage:</span>
                    <span className="text-cyan-400">
                      {report.empirical?.to?.coverage !== undefined
                        ? `${(report.empirical.to.coverage * 100).toFixed(1)}%`
                        : 'N/A'}
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-400">P@1/P@3/P@5:</span>
                    <span className="text-cyan-400">
                      {report.empirical?.to
                        ? `${(report.empirical.to.p_at_1 ?? 0).toFixed(2)} / ${(
                            report.empirical.to.p_at_3 ?? 0
                          ).toFixed(2)} / ${(report.empirical.to.p_at_5 ?? 0).toFixed(2)}`
                        : 'N/A'}
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-400">p95 Latency:</span>
                    <span className="text-cyan-400">
                      {report.empirical?.to?.p95_ms !== undefined ? `${report.empirical.to.p95_ms} ms` : 'N/A'}
                    </span>
                  </div>
                </div>
              </div>
            </div>
          </Card>

          {/* Concept Changes */}
          <Card className="bg-slate-900/50 border-slate-800 p-6">
            <h2 className="text-lg font-semibold text-white mb-6">Concept Changes</h2>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              {/* Added */}
              <div>
                <div className="flex items-center gap-2 mb-3">
                  <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                  <h3 className="text-sm font-medium text-emerald-400">
                    Added ({report.concepts?.added?.length || 0})
                  </h3>
                </div>
                <div className="space-y-1">
                  {report.concepts?.added && report.concepts.added.length > 0 ? (
                    report.concepts.added.map((concept) => (
                      <Badge key={concept} variant="outline" className="border-emerald-500/20 text-emerald-300 mr-1 mb-1">
                        {concept}
                      </Badge>
                    ))
                  ) : (
                    <p className="text-sm text-slate-500">None</p>
                  )}
                </div>
              </div>

              {/* Removed */}
              <div>
                <div className="flex items-center gap-2 mb-3">
                  <XCircle className="w-4 h-4 text-red-400" />
                  <h3 className="text-sm font-medium text-red-400">
                    Removed ({report.concepts?.removed?.length || 0})
                  </h3>
                </div>
                <div className="space-y-1">
                  {report.concepts?.removed && report.concepts.removed.length > 0 ? (
                    report.concepts.removed.map((concept) => (
                      <Badge key={concept} variant="outline" className="border-red-500/20 text-red-300 mr-1 mb-1">
                        {concept}
                      </Badge>
                    ))
                  ) : (
                    <p className="text-sm text-slate-500">None</p>
                  )}
                </div>
              </div>

              {/* Pruned */}
              <div>
                <div className="flex items-center gap-2 mb-3">
                  <AlertCircle className="w-4 h-4 text-orange-400" />
                  <h3 className="text-sm font-medium text-orange-400">
                    Pruned ({report.concepts?.pruned?.length || 0})
                  </h3>
                </div>
                <div className="space-y-1">
                  {report.concepts?.pruned && report.concepts.pruned.length > 0 ? (
                    report.concepts.pruned.map((concept) => (
                      <Badge key={concept} variant="outline" className="border-orange-500/20 text-orange-300 mr-1 mb-1">
                        {concept}
                      </Badge>
                    ))
                  ) : (
                    <p className="text-sm text-slate-500">None</p>
                  )}
                </div>
              </div>
            </div>
          </Card>

          {/* Actions */}
          <Card className="bg-slate-900/50 border-slate-800 p-6">
            <div className="flex items-center justify-between">
              <div>
                <h3 className="text-lg font-semibold text-white">Deployment Actions</h3>
                <p className="text-sm text-slate-400">Promote new version or rollback to stable</p>
              </div>
              <div className="flex gap-2">
                <Button
                  onClick={() => promoteVersion(vTo)}
                  className="bg-emerald-600 hover:bg-emerald-500 text-white"
                >
                  <TrendingUp className="w-4 h-4 mr-2" />
                  Promote {vTo}
                </Button>
                <Button onClick={() => promoteVersion(vFrom)} variant="outline">
                  <RotateCcw className="w-4 h-4 mr-2" />
                  Rollback to {vFrom}
                </Button>
              </div>
            </div>
          </Card>

          {/* Raw JSON */}
          <details>
            <summary className="cursor-pointer text-sm text-slate-400 hover:text-white transition-colors mb-2">
              View Raw JSON Report
            </summary>
            <Card className="bg-slate-950 border-slate-800 p-4">
              <pre className="text-xs text-slate-300 whitespace-pre-wrap overflow-x-auto">
                {JSON.stringify(report, null, 2)}
              </pre>
            </Card>
          </details>
        </>
      )}
    </div>
  );
}
