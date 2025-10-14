'use client';

import { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  BookOpen,
  Play,
  Check,
  Upload,
  TrendingUp,
  RotateCcw,
  Pause,
  PlayCircle,
  Clock,
  AlertTriangle,
} from 'lucide-react';
import { Card } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { apiClient } from '@/lib/api';
import { toast } from 'react-hot-toast';

export default function RunbookPage() {
  const [platform, setPlatform] = useState('ebay');
  const [version, setVersion] = useState('v0.2');
  const [stable, setStable] = useState('v0.1');
  const [logs, setLogs] = useState<Array<{ time: string; message: string; type: 'info' | 'success' | 'error' }>>([]);
  const [hold, setHold] = useState(false);
  const [holdUntil, setHoldUntil] = useState<number | undefined>(undefined);
  const [isLoading, setIsLoading] = useState<string | null>(null);

  const addLog = (message: string, type: 'info' | 'success' | 'error' = 'info') => {
    const time = new Date().toLocaleTimeString();
    setLogs((prev) => [{ time, message, type }, ...prev]);
  };

  const executeAction = async (action: string, apiCall: () => Promise<any>) => {
    setIsLoading(action);
    addLog(`Starting: ${action}`, 'info');
    
    try {
      const result = await apiCall();
      addLog(`✅ ${action} completed successfully`, 'success');
      if (result?.data) {
        addLog(`Result: ${JSON.stringify(result.data).substring(0, 100)}...`, 'info');
      }
      toast.success(`${action} completed`);
    } catch (error: any) {
      const errorMsg = error?.response?.data?.detail || error?.message || 'Unknown error';
      addLog(`❌ ${action} failed: ${errorMsg}`, 'error');
      toast.error(`${action} failed`);
    } finally {
      setIsLoading(null);
    }
  };

  const handleBuild = () => {
    executeAction('Build Ontology', () =>
      apiClient.post(`/admin/ontology/build`, null, {
        params: { platform, out: `ontology/${platform}/${version}`, dry_run: false },
      })
    );
  };

  const handleValidate = () => {
    executeAction('Validate Ontology', () =>
      apiClient.post(`/admin/ontology/validate`, null, { params: { platform, version } })
    );
  };

  const handlePreheat = () => {
    executeAction('Preheat Cache', () =>
      apiClient.post(`/admin/preheat`, null, { params: { platform, limit: 50 } })
    );
  };

  const handleCanaryCheck = () => {
    executeAction('Canary Check', () =>
      apiClient.post(`/admin/canary/check_and_rollback`, null, {
        params: { platform, stable_version: stable, canary_version: version },
      })
    );
  };

  const handlePromote = () => {
    if (!confirm(`Promote version ${version} to 100% production for ${platform}?`)) return;
    
    executeAction('Promote to 100%', () =>
      apiClient.post(`/admin/ontology/version/promote`, null, { params: { platform, version } })
    );
  };

  const handleRollback = () => {
    if (!confirm(`Rollback to stable version ${stable} for ${platform}?`)) return;
    
    executeAction('Rollback', () =>
      apiClient.post(`/admin/ontology/version/promote`, null, { params: { platform, version: stable } })
    );
  };

  const toggleHold = async () => {
    const action = hold ? 'Release Hold' : 'Set Hold';
    setIsLoading(action);
    
    try {
      const res = await apiClient.post(`/admin/canary/hold`, null, {
        params: { platform, hold: !hold, reason: 'UI toggle', ttl_seconds: 3600 },
      });
      
      setHold(res.data.hold);
      setHoldUntil(res.data.until);
      addLog(`${action} successful`, 'success');
      toast.success(action);
    } catch (error) {
      addLog(`${action} failed`, 'error');
      toast.error(`${action} failed`);
    } finally {
      setIsLoading(null);
    }
  };

  const refreshHoldStatus = async () => {
    try {
      const res = await apiClient.get(`/admin/canary/status`, { params: { platform } });
      setHold(res.data.hold);
      setHoldUntil(res.data.until);
    } catch (error) {
      // Silent fail
    }
  };

  useEffect(() => {
    refreshHoldStatus();
  }, [platform]);

  const actions = [
    { id: 'build', label: 'Build', icon: Upload, handler: handleBuild, variant: 'default' as const },
    { id: 'validate', label: 'Validate', icon: Check, handler: handleValidate, variant: 'outline' as const },
    { id: 'preheat', label: 'Preheat', icon: Play, handler: handlePreheat, variant: 'outline' as const },
    { id: 'canary', label: 'Canary Check', icon: AlertTriangle, handler: handleCanaryCheck, variant: 'outline' as const },
    { id: 'promote', label: 'Promote 100%', icon: TrendingUp, handler: handlePromote, variant: 'default' as const, destructive: true },
    { id: 'rollback', label: 'Rollback', icon: RotateCcw, handler: handleRollback, variant: 'outline' as const, destructive: true },
  ];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center gap-3">
        <div className="p-2 bg-amber-500/10 rounded-lg">
          <BookOpen className="w-6 h-6 text-amber-500" />
        </div>
        <div>
          <h1 className="text-2xl font-bold text-white">Runbook - One-Click Operations</h1>
          <p className="text-slate-400">Deployment and maintenance operations</p>
        </div>
      </div>

      {/* Configuration */}
      <Card className="bg-slate-900/50 border-slate-800 p-6">
        <h2 className="text-lg font-semibold text-white mb-6">Configuration</h2>
        
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <div className="space-y-2">
            <Label htmlFor="platform" className="text-slate-300">Platform</Label>
            <select
              id="platform"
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
            <Label htmlFor="stable" className="text-slate-300">Stable Version</Label>
            <Input
              id="stable"
              value={stable}
              onChange={(e) => setStable(e.target.value)}
              className="bg-slate-800 border-slate-700 text-white"
              placeholder="v0.1"
            />
          </div>

          <div className="space-y-2">
            <Label htmlFor="canary" className="text-slate-300">Canary Version</Label>
            <Input
              id="canary"
              value={version}
              onChange={(e) => setVersion(e.target.value)}
              className="bg-slate-800 border-slate-700 text-white"
              placeholder="v0.2"
            />
          </div>
        </div>
      </Card>

      {/* Hold Status */}
      <Card className="bg-slate-900/50 border-slate-800 p-6">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className={`p-2 rounded-lg ${hold ? 'bg-orange-500/10' : 'bg-emerald-500/10'}`}>
              {hold ? (
                <Pause className="w-5 h-5 text-orange-400" />
              ) : (
                <PlayCircle className="w-5 h-5 text-emerald-400" />
              )}
            </div>
            <div>
              <h3 className="font-medium text-white">Canary Hold Status</h3>
              <p className="text-sm text-slate-400">
                {hold ? (
                  <>
                    <span className="text-orange-400">HOLD ACTIVE</span>
                    {holdUntil && ` until ${new Date(holdUntil * 1000).toLocaleString()}`}
                  </>
                ) : (
                  <span className="text-emerald-400">No hold active</span>
                )}
              </p>
            </div>
          </div>

          <Button
            onClick={toggleHold}
            disabled={isLoading === 'Set Hold' || isLoading === 'Release Hold'}
            variant={hold ? 'outline' : 'default'}
            className={hold ? '' : 'bg-orange-600 hover:bg-orange-500'}
          >
            {hold ? (
              <>
                <PlayCircle className="w-4 h-4 mr-2" />
                Release Hold
              </>
            ) : (
              <>
                <Pause className="w-4 h-4 mr-2" />
                Set Hold
              </>
            )}
          </Button>
        </div>
      </Card>

      {/* Actions */}
      <Card className="bg-slate-900/50 border-slate-800 p-6">
        <h2 className="text-lg font-semibold text-white mb-6">Operations</h2>
        
        <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
          {actions.map((action) => {
            const Icon = action.icon;
            const loading = isLoading === action.label;

            return (
              <Button
                key={action.id}
                onClick={action.handler}
                disabled={loading || !!isLoading}
                variant={action.variant}
                className={`h-auto py-4 flex flex-col items-center gap-2 ${
                  action.destructive ? 'border-red-500/20 hover:bg-red-500/10' : ''
                }`}
              >
                {loading ? (
                  <div className="animate-spin rounded-full h-5 w-5 border-b-2 border-current" />
                ) : (
                  <Icon className="w-5 h-5" />
                )}
                <span className="text-sm font-medium">{action.label}</span>
              </Button>
            );
          })}
        </div>
      </Card>

      {/* Event Log */}
      <Card className="bg-slate-900/50 border-slate-800 p-6">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-semibold text-white">Event Log</h2>
          <Button onClick={() => setLogs([])} variant="ghost" size="sm">
            Clear Log
          </Button>
        </div>

        <div className="space-y-2 max-h-96 overflow-y-auto">
          <AnimatePresence>
            {logs.map((log, index) => (
              <motion.div
                key={index}
                initial={{ opacity: 0, x: -20 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0 }}
                className={`flex items-start gap-3 p-3 rounded-lg text-sm ${
                  log.type === 'success'
                    ? 'bg-emerald-500/10 border border-emerald-500/20'
                    : log.type === 'error'
                    ? 'bg-red-500/10 border border-red-500/20'
                    : 'bg-slate-800/50 border border-slate-700'
                }`}
              >
                <div className="flex items-center gap-2 text-slate-400 min-w-[80px]">
                  <Clock className="w-3 h-3" />
                  <span className="text-xs font-mono">{log.time}</span>
                </div>
                <p
                  className={
                    log.type === 'success'
                      ? 'text-emerald-300'
                      : log.type === 'error'
                      ? 'text-red-300'
                      : 'text-slate-300'
                  }
                >
                  {log.message}
                </p>
              </motion.div>
            ))}
          </AnimatePresence>

          {logs.length === 0 && (
            <div className="text-center py-12 text-slate-400">
              <BookOpen className="w-12 h-12 mx-auto mb-3 opacity-50" />
              <p>No operations logged yet</p>
              <p className="text-xs text-slate-500 mt-1">Execute an operation to see logs here</p>
            </div>
          )}
        </div>
      </Card>

      {/* Info Card */}
      <Card className="bg-amber-500/5 border-amber-500/10 p-6">
        <h3 className="text-sm font-semibold text-amber-400 mb-2">Runbook Workflow</h3>
        <ol className="space-y-2 text-sm text-slate-400 list-decimal list-inside">
          <li>Build: Generate new ontology version from catalog data</li>
          <li>Validate: Run quality checks on the generated ontology</li>
          <li>Preheat: Warm up caches with top concepts</li>
          <li>Canary Check: Validate canary performance before full promotion</li>
          <li>Hold: Pause canary rollout if issues detected</li>
          <li>Promote: Deploy to 100% production traffic</li>
          <li>Rollback: Revert to stable version if needed</li>
        </ol>
      </Card>
    </div>
  );
}
