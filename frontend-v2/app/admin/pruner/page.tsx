'use client';

import { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { Scissors, Play, Save, Loader2, AlertTriangle } from 'lucide-react';
import { Card } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { Checkbox } from '@/components/ui/checkbox';
import { runPruner, getPruneFile, updatePruneFile, RunPrunerParams } from '@/lib/api';
import { toast } from 'react-hot-toast';

interface PruneReport {
  platform: string;
  metrics: {
    ctr?: number;
    p95_ms?: number | null;
  };
  coverage: Record<string, number>;
  suggest_prune: {
    concepts: string[];
    category_ids: string[];
    keywords: string[];
  };
}

export default function PrunerPage() {
  const [platform, setPlatform] = useState('ebay');
  const [minCoverage, setMinCoverage] = useState(5);
  const [minCtr, setMinCtr] = useState(0.05);
  const [writeFile, setWriteFile] = useState(true);
  
  const [isRunning, setIsRunning] = useState(false);
  const [isSaving, setIsSaving] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  
  const [report, setReport] = useState<PruneReport | null>(null);
  const [pruneData, setPruneData] = useState<{
    concepts: string[];
    keywords: string[];
    category_ids: string[];
  }>({
    concepts: [],
    keywords: [],
    category_ids: [],
  });

  useEffect(() => {
    loadPruneFile();
    setReport(null);
  }, [platform]);

  const loadPruneFile = async () => {
    setIsLoading(true);
    try {
      const data = await getPruneFile(platform);
      setPruneData({
        concepts: data.prune?.concepts || [],
        keywords: data.prune?.keywords || [],
        category_ids: data.prune?.category_ids || [],
      });
    } catch (error) {
      setPruneData({ concepts: [], keywords: [], category_ids: [] });
    } finally {
      setIsLoading(false);
    }
  };

  const handleRun = async () => {
    setIsRunning(true);
    try {
      const params: RunPrunerParams = {
        platform,
        min_coverage: minCoverage,
        min_ctr: minCtr,
        write: writeFile,
      };

      const data = await runPruner(params);
      setReport(data.report);
      toast.success('Pruner executed successfully!');
      
      if (writeFile) {
        await loadPruneFile();
      }
    } catch (error: any) {
      toast.error(error?.message || 'Failed to run pruner');
    } finally {
      setIsRunning(false);
    }
  };

  const handleSave = async () => {
    setIsSaving(true);
    try {
      await updatePruneFile(platform, pruneData);
      toast.success('Prune file saved successfully!');
    } catch (error) {
      toast.error('Failed to save prune file');
    } finally {
      setIsSaving(false);
    }
  };

  const handleListChange = (
    key: 'concepts' | 'keywords' | 'category_ids',
    value: string
  ) => {
    setPruneData({
      ...pruneData,
      [key]: value.split(',').map((s) => s.trim()).filter(Boolean),
    });
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center gap-3">
        <div className="p-2 bg-orange-500/10 rounded-lg">
          <Scissors className="w-6 h-6 text-orange-500" />
        </div>
        <div>
          <h1 className="text-2xl font-bold text-white">Concept Pruner</h1>
          <p className="text-slate-400">Remove underperforming concepts based on metrics</p>
        </div>
      </div>

      {/* Configuration */}
      <Card className="bg-slate-900/50 border-slate-800 p-6">
        <h2 className="text-lg font-semibold text-white mb-6">Run Pruner</h2>
        
        <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
          <div className="space-y-2">
            <Label htmlFor="platform" className="text-slate-300">Platform</Label>
            <select
              id="platform"
              value={platform}
              onChange={(e) => setPlatform(e.target.value)}
              className="w-full bg-slate-800 border border-slate-700 text-white rounded-lg px-4 py-2.5"
            >
              <option value="amazon">Amazon</option>
              <option value="ebay">eBay</option>
              <option value="shopify">Shopify</option>
            </select>
          </div>

          <div className="space-y-2">
            <Label htmlFor="minCoverage" className="text-slate-300">Min Coverage</Label>
            <Input
              id="minCoverage"
              type="number"
              value={minCoverage}
              onChange={(e) => setMinCoverage(parseFloat(e.target.value) || 0)}
              className="bg-slate-800 border-slate-700 text-white"
            />
          </div>

          <div className="space-y-2">
            <Label htmlFor="minCtr" className="text-slate-300">Min CTR</Label>
            <Input
              id="minCtr"
              type="number"
              step="0.01"
              value={minCtr}
              onChange={(e) => setMinCtr(parseFloat(e.target.value) || 0)}
              className="bg-slate-800 border-slate-700 text-white"
            />
          </div>

          <div className="flex flex-col justify-end">
            <div className="flex items-center gap-2 mb-2">
              <Checkbox
                id="write"
                checked={writeFile}
                onCheckedChange={(checked) => setWriteFile(checked as boolean)}
              />
              <Label htmlFor="write" className="text-slate-300 cursor-pointer text-sm">
                Write prune.yml
              </Label>
            </div>
            <Button
              onClick={handleRun}
              disabled={isRunning}
              className="bg-gradient-to-r from-orange-600 to-red-600 hover:from-orange-500 hover:to-red-500 text-white w-full"
            >
              {isRunning ? (
                <>
                  <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                  Running...
                </>
              ) : (
                <>
                  <Play className="w-4 h-4 mr-2" />
                  Run Pruner
                </>
              )}
            </Button>
          </div>
        </div>
      </Card>

      {/* Report */}
      {report && (
        <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }}>
          <Card className="bg-slate-900/50 border-slate-800 p-6">
            <h2 className="text-lg font-semibold text-white mb-4">Pruner Report ({report.platform})</h2>
            
            {/* Metrics */}
            <div className="grid grid-cols-2 gap-4 mb-6">
              <div className="p-4 bg-slate-800/50 rounded-lg">
                <p className="text-xs text-slate-400 mb-1">CTR</p>
                <p className="text-2xl font-bold text-orange-400">
                  {((report.metrics.ctr || 0) * 100).toFixed(2)}%
                </p>
              </div>
              <div className="p-4 bg-slate-800/50 rounded-lg">
                <p className="text-xs text-slate-400 mb-1">p95 Latency</p>
                <p className="text-2xl font-bold text-blue-400">
                  {report.metrics.p95_ms ?? 'N/A'} ms
                </p>
              </div>
            </div>

            {/* Suggestions */}
            <div className="space-y-4">
              {report.suggest_prune.concepts && report.suggest_prune.concepts.length > 0 && (
                <div>
                  <h3 className="text-sm font-medium text-slate-300 mb-2">Suggested Concept Prune</h3>
                  <div className="p-3 bg-red-500/10 border border-red-500/20 rounded-lg">
                    <p className="text-sm text-red-300">{report.suggest_prune.concepts.join(', ')}</p>
                  </div>
                </div>
              )}

              {report.suggest_prune.keywords && report.suggest_prune.keywords.length > 0 && (
                <div>
                  <h3 className="text-sm font-medium text-slate-300 mb-2">Suggested Keyword Prune</h3>
                  <div className="p-3 bg-red-500/10 border border-red-500/20 rounded-lg">
                    <p className="text-sm text-red-300">{report.suggest_prune.keywords.join(', ')}</p>
                  </div>
                </div>
              )}
            </div>
          </Card>
        </motion.div>
      )}

      {/* Edit Prune File */}
      <Card className="bg-slate-900/50 border-slate-800 p-6">
        <div className="flex items-center justify-between mb-6">
          <h2 className="text-lg font-semibold text-white">Edit prune.yml</h2>
          <Button
            onClick={handleSave}
            disabled={isSaving || isLoading}
            variant="outline"
            className="border-emerald-500/20 text-emerald-400 hover:bg-emerald-500/10"
          >
            {isSaving ? (
              <>
                <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                Saving...
              </>
            ) : (
              <>
                <Save className="w-4 h-4 mr-2" />
                Save Changes
              </>
            )}
          </Button>
        </div>

        {isLoading ? (
          <div className="flex items-center justify-center py-8">
            <Loader2 className="w-6 h-6 animate-spin text-slate-400" />
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <div className="space-y-2">
              <Label className="text-slate-300">Concepts (comma-separated)</Label>
              <Textarea
                value={pruneData.concepts.join(', ')}
                onChange={(e) => handleListChange('concepts', e.target.value)}
                className="bg-slate-800 border-slate-700 text-white min-h-[150px]"
                placeholder="concept1, concept2, concept3"
              />
            </div>

            <div className="space-y-2">
              <Label className="text-slate-300">Keywords (comma-separated)</Label>
              <Textarea
                value={pruneData.keywords.join(', ')}
                onChange={(e) => handleListChange('keywords', e.target.value)}
                className="bg-slate-800 border-slate-700 text-white min-h-[150px]"
                placeholder="keyword1, keyword2, keyword3"
              />
            </div>

            <div className="space-y-2">
              <Label className="text-slate-300">Category IDs (comma-separated)</Label>
              <Textarea
                value={pruneData.category_ids.join(', ')}
                onChange={(e) => handleListChange('category_ids', e.target.value)}
                className="bg-slate-800 border-slate-700 text-white min-h-[150px]"
                placeholder="cat1, cat2, cat3"
              />
            </div>
          </div>
        )}
      </Card>

      {/* Warning */}
      <Card className="bg-orange-500/5 border-orange-500/10 p-6">
        <div className="flex items-start gap-3">
          <AlertTriangle className="w-5 h-5 text-orange-400 mt-0.5 flex-shrink-0" />
          <div>
            <h3 className="text-sm font-semibold text-orange-400 mb-2">Important</h3>
            <ul className="space-y-1 text-sm text-slate-400">
              <li>• Pruned concepts will be excluded from search and recommendations</li>
              <li>• Min CTR threshold filters concepts with low click-through rates</li>
              <li>• Min Coverage filters concepts with low product coverage</li>
              <li>• Changes take effect immediately after saving</li>
            </ul>
          </div>
        </div>
      </Card>
    </div>
  );
}

