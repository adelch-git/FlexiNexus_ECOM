'use client';

import { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import {
  Brain,
  Play,
  RefreshCw,
  ThumbsUp,
  TrendingUp,
  Trash2,
  Loader2,
  Search,
  CheckCircle2,
} from 'lucide-react';
import { Card } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Badge } from '@/components/ui/badge';
import {
  getRagDelta,
  runRagAssimilation,
  voteRagCandidate,
  promoteRagCandidates,
  purgeRagDelta,
  RagCandidate,
  RagDeltaResponse,
} from '@/lib/api';
import { toast } from 'react-hot-toast';

export default function RagStudioPage() {
  const [candidates, setCandidates] = useState<RagCandidate[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [isProcessing, setIsProcessing] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');

  useEffect(() => {
    loadDelta();
  }, []);

  const loadDelta = async () => {
    setIsLoading(true);
    try {
      const data: RagDeltaResponse = await getRagDelta();
      setCandidates(data.candidates || []);
    } catch (error: any) {
      toast.error('Failed to load RAG delta');
      setCandidates([]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleAssimilation = async () => {
    setIsProcessing(true);
    try {
      await runRagAssimilation();
      toast.success('Assimilation completed successfully!');
      await loadDelta();
    } catch (error: any) {
      toast.error('Assimilation failed');
    } finally {
      setIsProcessing(false);
    }
  };

  const handleVote = async (facet: string) => {
    try {
      await voteRagCandidate(facet);
      toast.success(`Voted for ${facet}`);
      // Update local state optimistically
      setCandidates((prev) =>
        prev.map((c) =>
          c.facet === facet ? { ...c, votes: (c.votes || 0) + 1 } : c
        )
      );
    } catch (error) {
      toast.error('Vote failed');
    }
  };

  const handlePromote = async (facet: string) => {
    try {
      await promoteRagCandidates([facet]);
      toast.success(`Promoted: ${facet}`);
      await loadDelta();
    } catch (error) {
      toast.error('Promotion failed');
    }
  };

  const handlePurge = async () => {
    if (!confirm('Are you sure you want to purge the delta? This cannot be undone.')) {
      return;
    }

    try {
      await purgeRagDelta();
      toast.success('Delta purged');
      await loadDelta();
    } catch (error) {
      toast.error('Purge failed');
    }
  };

  const normalizedQuery = searchQuery.toLowerCase();
  const filteredCandidates = candidates.filter(
    (c) => !normalizedQuery || c.facet.toLowerCase().includes(normalizedQuery)
  );

  const pendingCandidates = filteredCandidates.filter(
    (c) => c.status !== 'promoted'
  );
  const promotedCandidates = candidates.filter((c) => c.status === 'promoted');

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="p-2 bg-emerald-500/10 rounded-lg">
            <Brain className="w-6 h-6 text-emerald-500" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-white">RAG Studio</h1>
            <p className="text-slate-400">Manage RAG system facets and candidates</p>
          </div>
        </div>

        <div className="flex gap-2">
          <Button
            onClick={handleAssimilation}
            disabled={isProcessing}
            className="bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 text-white"
          >
            {isProcessing ? (
              <>
                <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                Processing...
              </>
            ) : (
              <>
                <Play className="w-4 h-4 mr-2" />
                Run Assimilation
              </>
            )}
          </Button>

          <Button
            onClick={loadDelta}
            disabled={isLoading}
            variant="outline"
            className="border-slate-700 text-slate-300 hover:bg-slate-800"
          >
            <RefreshCw className={`w-4 h-4 ${isLoading ? 'animate-spin' : ''}`} />
          </Button>
        </div>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <Card className="bg-slate-900/50 border-slate-800 p-4">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-xs text-slate-400 mb-1">Pending</p>
              <p className="text-2xl font-bold text-orange-400">{pendingCandidates.length}</p>
            </div>
            <div className="p-3 bg-orange-500/10 rounded-lg">
              <TrendingUp className="w-5 h-5 text-orange-400" />
            </div>
          </div>
        </Card>

        <Card className="bg-slate-900/50 border-slate-800 p-4">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-xs text-slate-400 mb-1">Promoted</p>
              <p className="text-2xl font-bold text-emerald-400">{promotedCandidates.length}</p>
            </div>
            <div className="p-3 bg-emerald-500/10 rounded-lg">
              <CheckCircle2 className="w-5 h-5 text-emerald-400" />
            </div>
          </div>
        </Card>

        <Card className="bg-slate-900/50 border-slate-800 p-4">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-xs text-slate-400 mb-1">Total</p>
              <p className="text-2xl font-bold text-blue-400">{candidates.length}</p>
            </div>
            <div className="p-3 bg-blue-500/10 rounded-lg">
              <Brain className="w-5 h-5 text-blue-400" />
            </div>
          </div>
        </Card>
      </div>

      {/* Pending Candidates */}
      <Card className="bg-slate-900/50 border-slate-800 p-6">
        <div className="flex items-center justify-between mb-6">
          <h2 className="text-lg font-semibold text-white">Candidate Facets</h2>
          <div className="flex items-center gap-3">
            <div className="relative">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-500" />
              <Input
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search facets..."
                className="pl-10 bg-slate-800 border-slate-700 text-white w-64"
              />
            </div>
          </div>
        </div>

        {isLoading ? (
          <div className="flex items-center justify-center py-12">
            <Loader2 className="w-8 h-8 animate-spin text-slate-400" />
          </div>
        ) : pendingCandidates.length === 0 ? (
          <div className="text-center py-12">
            <Brain className="w-12 h-12 text-slate-700 mx-auto mb-3" />
            <p className="text-slate-400">No pending candidates</p>
            <p className="text-xs text-slate-500 mt-1">Run assimilation to discover new facets</p>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {pendingCandidates.map((candidate) => (
              <motion.div
                key={candidate.facet}
                initial={{ opacity: 0, scale: 0.95 }}
                animate={{ opacity: 1, scale: 1 }}
                transition={{ duration: 0.2 }}
              >
                <Card className="bg-slate-800/50 border-slate-700 p-4 hover:border-slate-600 transition-all">
                  <div className="flex items-start justify-between gap-3 mb-3">
                    <div className="flex-1">
                      <h3 className="font-medium text-white mb-1">{candidate.facet}</h3>
                      <div className="flex items-center gap-2 text-xs">
                        <Badge variant="outline" className="border-slate-600 text-slate-400">
                          {Math.round((candidate.confidence || 0) * 100)}% confidence
                        </Badge>
                        <span className="text-slate-500">•</span>
                        <span className="text-slate-500">{candidate.source || 'reviews'}</span>
                        {typeof candidate.votes === 'number' && (
                          <>
                            <span className="text-slate-500">•</span>
                            <span className="text-slate-400">{candidate.votes} votes</span>
                          </>
                        )}
                      </div>
                    </div>
                  </div>

                  <div className="flex items-center gap-2">
                    <Button
                      onClick={() => handleVote(candidate.facet)}
                      size="sm"
                      variant="outline"
                      className="border-slate-700 text-slate-300 hover:text-white hover:bg-slate-700 flex-1"
                    >
                      <ThumbsUp className="w-3.5 h-3.5 mr-1.5" />
                      Vote
                    </Button>
                    <Button
                      onClick={() => handlePromote(candidate.facet)}
                      size="sm"
                      className="bg-emerald-600 hover:bg-emerald-500 text-white flex-1"
                    >
                      <TrendingUp className="w-3.5 h-3.5 mr-1.5" />
                      Promote
                    </Button>
                  </div>
                </Card>
              </motion.div>
            ))}
          </div>
        )}
      </Card>

      {/* Promoted Facets */}
      <Card className="bg-slate-900/50 border-slate-800 p-6">
        <div className="flex items-center justify-between mb-6">
          <h2 className="text-lg font-semibold text-white">Promoted Facets</h2>
          <Button
            onClick={handlePurge}
            size="sm"
            variant="outline"
            className="border-red-500/20 text-red-400 hover:bg-red-500/10"
          >
            <Trash2 className="w-4 h-4 mr-2" />
            Purge Delta
          </Button>
        </div>

        {promotedCandidates.length === 0 ? (
          <div className="text-center py-8">
            <p className="text-slate-400">No promoted facets yet</p>
          </div>
        ) : (
          <div className="flex flex-wrap gap-2">
            {promotedCandidates.map((candidate) => (
              <Badge
                key={candidate.facet}
                className="px-3 py-1.5 bg-emerald-500/10 border border-emerald-500/20 text-emerald-300 hover:bg-emerald-500/20 transition-colors"
              >
                <CheckCircle2 className="w-3 h-3 mr-1.5" />
                {candidate.facet}
              </Badge>
            ))}
          </div>
        )}
      </Card>

      {/* Info */}
      <Card className="bg-emerald-500/5 border-emerald-500/10 p-6">
        <h3 className="text-sm font-semibold text-emerald-400 mb-2">How RAG Studio Works</h3>
        <ul className="space-y-2 text-sm text-slate-400">
          <li className="flex items-start gap-2">
            <span className="text-emerald-400 mt-0.5">•</span>
            <span>Assimilation extracts semantic facets from product reviews using NLP</span>
          </li>
          <li className="flex items-start gap-2">
            <span className="text-emerald-400 mt-0.5">•</span>
            <span>Candidates are ranked by confidence scores and community votes</span>
          </li>
          <li className="flex items-start gap-2">
            <span className="text-emerald-400 mt-0.5">•</span>
            <span>Promoted facets are integrated into the ontology for search queries</span>
          </li>
          <li className="flex items-start gap-2">
            <span className="text-emerald-400 mt-0.5">•</span>
            <span>Purging clears the delta while keeping promoted facets in production</span>
          </li>
        </ul>
      </Card>
    </div>
  );
}

