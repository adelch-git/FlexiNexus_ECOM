'use client';

import { useState } from 'react';
import { motion } from 'framer-motion';
import { Database, Play, CheckCircle2, AlertCircle, Loader2 } from 'lucide-react';
import { Card } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { generateOntology, GenerateOntologyParams } from '@/lib/api';
import { toast } from 'react-hot-toast';

export default function OntologyGeneratorPage() {
  const [platform, setPlatform] = useState<'ebay' | 'amazon' | 'shopify'>('ebay');
  const [outDir, setOutDir] = useState('');
  const [maxConcepts, setMaxConcepts] = useState(200);
  const [clusteringMethod, setClusteringMethod] = useState<'kmeans' | 'dbscan' | 'hierarchical'>('kmeans');
  const [isLoading, setIsLoading] = useState(false);
  const [result, setResult] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);

  const handleGenerate = async () => {
    setIsLoading(true);
    setError(null);
    setResult(null);

    try {
      const params: GenerateOntologyParams = {
        platform,
        max_concepts: maxConcepts,
        clustering_method: clusteringMethod,
      };

      if (outDir) {
        params.out_dir = outDir;
      }

      const data = await generateOntology(params);
      setResult(data);
      toast.success(`Ontology generated successfully for ${platform}!`);
    } catch (err: any) {
      const errorMessage = err?.message || 'Failed to generate ontology';
      setError(errorMessage);
      toast.error(errorMessage);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center gap-3">
        <div className="p-2 bg-blue-500/10 rounded-lg">
          <Database className="w-6 h-6 text-blue-500" />
        </div>
        <div>
          <h1 className="text-2xl font-bold text-white">Ontology Generator</h1>
          <p className="text-slate-400">Generate ontologies using ML clustering for any platform</p>
        </div>
      </div>

      {/* Configuration Card */}
      <Card className="bg-slate-900/50 border-slate-800 p-6">
        <h2 className="text-lg font-semibold text-white mb-6">Configuration</h2>
        
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {/* Platform */}
          <div className="space-y-2">
            <Label htmlFor="platform" className="text-slate-300">
              Platform
            </Label>
            <select
              id="platform"
              value={platform}
              onChange={(e) => setPlatform(e.target.value as any)}
              className="w-full bg-slate-800 border border-slate-700 text-white rounded-lg px-4 py-2.5 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all"
            >
              <option value="ebay">eBay</option>
              <option value="amazon">Amazon</option>
              <option value="shopify">Shopify</option>
            </select>
            <p className="text-xs text-slate-500">Select the e-commerce platform</p>
          </div>

          {/* Output Directory */}
          <div className="space-y-2">
            <Label htmlFor="outDir" className="text-slate-300">
              Output Directory (Optional)
            </Label>
            <Input
              id="outDir"
              type="text"
              value={outDir}
              onChange={(e) => setOutDir(e.target.value)}
              placeholder={`ontology/${platform}`}
              className="bg-slate-800 border-slate-700 text-white placeholder-slate-500"
            />
            <p className="text-xs text-slate-500">Custom output directory for generated files</p>
          </div>

          {/* Max Concepts */}
          <div className="space-y-2">
            <Label htmlFor="maxConcepts" className="text-slate-300">
              Max Concepts
            </Label>
            <Input
              id="maxConcepts"
              type="number"
              min={10}
              max={2000}
              value={maxConcepts}
              onChange={(e) => setMaxConcepts(parseInt(e.target.value) || 200)}
              className="bg-slate-800 border-slate-700 text-white"
            />
            <p className="text-xs text-slate-500">Maximum number of concepts to generate (10-2000)</p>
          </div>

          {/* Clustering Method */}
          <div className="space-y-2">
            <Label htmlFor="clustering" className="text-slate-300">
              Clustering Method
            </Label>
            <select
              id="clustering"
              value={clusteringMethod}
              onChange={(e) => setClusteringMethod(e.target.value as any)}
              className="w-full bg-slate-800 border border-slate-700 text-white rounded-lg px-4 py-2.5 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all"
            >
              <option value="kmeans">K-Means</option>
              <option value="dbscan">DBSCAN</option>
              <option value="hierarchical">Hierarchical</option>
            </select>
            <p className="text-xs text-slate-500">ML algorithm for concept clustering</p>
          </div>
        </div>

        {/* Generate Button */}
        <div className="mt-8 flex items-center gap-4">
          <Button
            onClick={handleGenerate}
            disabled={isLoading}
            className="bg-gradient-to-r from-blue-600 to-cyan-600 hover:from-blue-500 hover:to-cyan-500 text-white px-8 py-2.5 rounded-lg font-medium transition-all disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2"
          >
            {isLoading ? (
              <>
                <Loader2 className="w-5 h-5 animate-spin" />
                Generating...
              </>
            ) : (
              <>
                <Play className="w-5 h-5" />
                Generate Ontology
              </>
            )}
          </Button>

          {isLoading && (
            <p className="text-sm text-slate-400 animate-pulse">
              This may take 1-2 minutes depending on the dataset size...
            </p>
          )}
        </div>
      </Card>

      {/* Error Display */}
      {error && (
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
        >
          <Card className="bg-red-500/10 border-red-500/20 p-4">
            <div className="flex items-start gap-3">
              <AlertCircle className="w-5 h-5 text-red-400 mt-0.5 flex-shrink-0" />
              <div>
                <h3 className="text-red-400 font-medium">Generation Failed</h3>
                <p className="text-red-300/80 text-sm mt-1">{error}</p>
              </div>
            </div>
          </Card>
        </motion.div>
      )}

      {/* Success Result */}
      {result && (
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
        >
          <Card className="bg-slate-900/50 border-slate-800 p-6">
            <div className="flex items-center gap-3 mb-4">
              <CheckCircle2 className="w-6 h-6 text-emerald-400" />
              <h2 className="text-lg font-semibold text-white">Generation Complete</h2>
            </div>

            {/* Summary Stats */}
            {result.stats && (
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
                <div className="p-4 bg-slate-800/50 rounded-lg">
                  <p className="text-xs text-slate-400 mb-1">Concepts</p>
                  <p className="text-2xl font-bold text-blue-400">{result.stats.concepts_count || 0}</p>
                </div>
                <div className="p-4 bg-slate-800/50 rounded-lg">
                  <p className="text-xs text-slate-400 mb-1">Keywords</p>
                  <p className="text-2xl font-bold text-purple-400">{result.stats.keywords_count || 0}</p>
                </div>
                <div className="p-4 bg-slate-800/50 rounded-lg">
                  <p className="text-xs text-slate-400 mb-1">Categories</p>
                  <p className="text-2xl font-bold text-emerald-400">{result.stats.categories_count || 0}</p>
                </div>
                <div className="p-4 bg-slate-800/50 rounded-lg">
                  <p className="text-xs text-slate-400 mb-1">Time (s)</p>
                  <p className="text-2xl font-bold text-orange-400">
                    {result.time_seconds ? result.time_seconds.toFixed(2) : 'N/A'}
                  </p>
                </div>
              </div>
            )}

            {/* Files Generated */}
            {result.files_written && result.files_written.length > 0 && (
              <div className="mb-6">
                <h3 className="text-sm font-medium text-slate-300 mb-3">Files Generated</h3>
                <div className="space-y-2">
                  {result.files_written.map((file: string, index: number) => (
                    <div
                      key={index}
                      className="flex items-center gap-2 p-3 bg-slate-800/30 rounded-lg border border-slate-700/50"
                    >
                      <CheckCircle2 className="w-4 h-4 text-emerald-400 flex-shrink-0" />
                      <code className="text-sm text-slate-300 font-mono">{file}</code>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Raw JSON Response */}
            <details className="mt-4">
              <summary className="text-sm text-slate-400 cursor-pointer hover:text-white transition-colors">
                View Raw Response
              </summary>
              <pre className="mt-3 p-4 bg-slate-950 border border-slate-800 rounded-lg text-xs text-slate-300 overflow-x-auto">
                {JSON.stringify(result, null, 2)}
              </pre>
            </details>
          </Card>
        </motion.div>
      )}

      {/* Info Card */}
      <Card className="bg-blue-500/5 border-blue-500/10 p-6">
        <h3 className="text-sm font-semibold text-blue-400 mb-2">How it works</h3>
        <ul className="space-y-2 text-sm text-slate-400">
          <li className="flex items-start gap-2">
            <span className="text-blue-400 mt-0.5">•</span>
            <span>Fetches product data from the selected platform's catalog</span>
          </li>
          <li className="flex items-start gap-2">
            <span className="text-blue-400 mt-0.5">•</span>
            <span>Applies ML clustering (K-Means/DBSCAN/Hierarchical) to discover concepts</span>
          </li>
          <li className="flex items-start gap-2">
            <span className="text-blue-400 mt-0.5">•</span>
            <span>Generates concepts.yml, mapping.yml, and synonyms.yml files</span>
          </li>
          <li className="flex items-start gap-2">
            <span className="text-blue-400 mt-0.5">•</span>
            <span>Automatically deployed to the ontology directory for the platform</span>
          </li>
        </ul>
      </Card>
    </div>
  );
}

