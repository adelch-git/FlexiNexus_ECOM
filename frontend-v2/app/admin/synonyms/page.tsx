'use client';

import { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { MessageSquare, Play, Save, Loader2, Plus, X, CheckCircle2 } from 'lucide-react';
import { Card } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Checkbox } from '@/components/ui/checkbox';
import {
  buildSynonyms,
  getSynonyms,
  updateSynonyms,
  BuildSynonymsParams,
} from '@/lib/api';
import { toast } from 'react-hot-toast';

export default function SynonymsBuilderPage() {
  const [platform, setPlatform] = useState('ebay');
  const [concepts, setConcepts] = useState('');
  const [writeFile, setWriteFile] = useState(true);
  const [isBuilding, setIsBuilding] = useState(false);
  const [isSaving, setIsSaving] = useState(false);
  const [isLoadingSynonyms, setIsLoadingSynonyms] = useState(false);
  
  const [suggestions, setSuggestions] = useState<Record<string, string[][]>>({});
  const [synonyms, setSynonyms] = useState<Record<string, string[]>>({});
  
  const [newConcept, setNewConcept] = useState('');
  const [newAliases, setNewAliases] = useState('');

  // Load existing synonyms when platform changes
  useEffect(() => {
    loadSynonyms();
    setSuggestions({});
  }, [platform]);

  const loadSynonyms = async () => {
    setIsLoadingSynonyms(true);
    try {
      const data = await getSynonyms(platform);
      setSynonyms(data.synonyms || {});
    } catch (error: any) {
      toast.error('Failed to load synonyms');
      setSynonyms({});
    } finally {
      setIsLoadingSynonyms(false);
    }
  };

  const handleBuild = async () => {
    setIsBuilding(true);
    try {
      const conceptList = concepts
        .split(',')
        .map((s) => s.trim())
        .filter(Boolean);

      const params: BuildSynonymsParams = {
        concepts: conceptList.length > 0 ? conceptList : null,
        platform,
        write: writeFile,
      };

      const data = await buildSynonyms(params);
      setSuggestions(data.suggestions || {});
      toast.success('Synonyms generated successfully!');
      
      if (writeFile) {
        await loadSynonyms();
      }
    } catch (error: any) {
      toast.error(error?.message || 'Failed to build synonyms');
    } finally {
      setIsBuilding(false);
    }
  };

  const handleSave = async () => {
    setIsSaving(true);
    try {
      await updateSynonyms(platform, synonyms);
      toast.success('Synonyms saved successfully!');
    } catch (error: any) {
      toast.error('Failed to save synonyms');
    } finally {
      setIsSaving(false);
    }
  };

  const handleAddSynonym = () => {
    const concept = newConcept.trim();
    if (!concept) return;

    const aliases = newAliases
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean);

    const updated = { ...synonyms };
    updated[concept] = [...(updated[concept] || []), ...aliases];
    setSynonyms(updated);

    setNewConcept('');
    setNewAliases('');
  };

  const handleUpdateSynonym = (concept: string, value: string) => {
    const updated = { ...synonyms };
    updated[concept] = value.split(',').map((s) => s.trim()).filter(Boolean);
    setSynonyms(updated);
  };

  const handleDeleteSynonym = (concept: string) => {
    const updated = { ...synonyms };
    delete updated[concept];
    setSynonyms(updated);
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center gap-3">
        <div className="p-2 bg-purple-500/10 rounded-lg">
          <MessageSquare className="w-6 h-6 text-purple-500" />
        </div>
        <div>
          <h1 className="text-2xl font-bold text-white">Synonyms Builder</h1>
          <p className="text-slate-400">Generate and manage concept synonyms using LLM</p>
        </div>
      </div>

      {/* Build Configuration */}
      <Card className="bg-slate-900/50 border-slate-800 p-6">
        <h2 className="text-lg font-semibold text-white mb-6">Generate Synonyms</h2>
        
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {/* Platform */}
          <div className="space-y-2">
            <Label htmlFor="platform" className="text-slate-300">
              Platform
            </Label>
            <select
              id="platform"
              value={platform}
              onChange={(e) => setPlatform(e.target.value)}
              className="w-full bg-slate-800 border border-slate-700 text-white rounded-lg px-4 py-2.5 focus:outline-none focus:ring-2 focus:ring-purple-500"
            >
              <option value="amazon">Amazon</option>
              <option value="ebay">eBay</option>
              <option value="shopify">Shopify</option>
            </select>
          </div>

          {/* Concepts */}
          <div className="space-y-2 md:col-span-2">
            <Label htmlFor="concepts" className="text-slate-300">
              Concepts (comma-separated, leave empty for all)
            </Label>
            <Input
              id="concepts"
              type="text"
              value={concepts}
              onChange={(e) => setConcepts(e.target.value)}
              placeholder="e.g. fishing, luxury_gastronomy, tech_gadgets"
              className="bg-slate-800 border-slate-700 text-white placeholder-slate-500"
            />
          </div>
        </div>

        <div className="mt-6 flex items-center gap-4">
          <div className="flex items-center gap-2">
            <Checkbox
              id="write"
              checked={writeFile}
              onCheckedChange={(checked) => setWriteFile(checked as boolean)}
            />
            <Label htmlFor="write" className="text-slate-300 cursor-pointer">
              Write to synonyms.yml file
            </Label>
          </div>

          <Button
            onClick={handleBuild}
            disabled={isBuilding}
            className="bg-gradient-to-r from-purple-600 to-pink-600 hover:from-purple-500 hover:to-pink-500 text-white"
          >
            {isBuilding ? (
              <>
                <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                Building...
              </>
            ) : (
              <>
                <Play className="w-4 h-4 mr-2" />
                Build Synonyms
              </>
            )}
          </Button>
        </div>
      </Card>

      {/* Suggestions */}
      {Object.keys(suggestions).length > 0 && (
        <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }}>
          <Card className="bg-slate-900/50 border-slate-800 p-6">
            <h2 className="text-lg font-semibold text-white mb-4">Generated Suggestions</h2>
            <div className="space-y-3">
              {Object.entries(suggestions).map(([concept, bundles]) => (
                <div
                  key={concept}
                  className="p-4 bg-slate-800/50 border border-slate-700 rounded-lg"
                >
                  <div className="flex items-center gap-2 mb-2">
                    <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                    <span className="font-medium text-white">{concept}</span>
                  </div>
                  <div className="text-sm text-slate-400">
                    {bundles.flat().join(', ')}
                  </div>
                </div>
              ))}
            </div>
          </Card>
        </motion.div>
      )}

      {/* Edit Synonyms */}
      <Card className="bg-slate-900/50 border-slate-800 p-6">
        <div className="flex items-center justify-between mb-6">
          <h2 className="text-lg font-semibold text-white">Edit Synonyms File</h2>
          <Button
            onClick={handleSave}
            disabled={isSaving || isLoadingSynonyms}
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

        {isLoadingSynonyms ? (
          <div className="flex items-center justify-center py-8">
            <Loader2 className="w-6 h-6 animate-spin text-slate-400" />
          </div>
        ) : (
          <>
            {/* Existing Synonyms */}
            <div className="space-y-3 mb-6">
              {Object.entries(synonyms).map(([concept, aliases]) => (
                <div key={concept} className="grid grid-cols-12 gap-3 items-start">
                  <div className="col-span-3">
                    <Input
                      value={concept}
                      readOnly
                      className="bg-slate-800 border-slate-700 text-white"
                    />
                  </div>
                  <div className="col-span-8">
                    <Input
                      value={aliases.join(', ')}
                      onChange={(e) => handleUpdateSynonym(concept, e.target.value)}
                      placeholder="synonym1, synonym2, synonym3"
                      className="bg-slate-800 border-slate-700 text-white placeholder-slate-500"
                    />
                  </div>
                  <div className="col-span-1">
                    <Button
                      onClick={() => handleDeleteSynonym(concept)}
                      variant="ghost"
                      size="icon"
                      className="text-red-400 hover:text-red-300 hover:bg-red-500/10"
                    >
                      <X className="w-4 h-4" />
                    </Button>
                  </div>
                </div>
              ))}
            </div>

            {/* Add New */}
            <div className="pt-6 border-t border-slate-800">
              <h3 className="text-sm font-medium text-slate-300 mb-4">Add New Synonym</h3>
              <div className="grid grid-cols-12 gap-3 items-end">
                <div className="col-span-3 space-y-2">
                  <Label className="text-xs text-slate-400">Concept</Label>
                  <Input
                    value={newConcept}
                    onChange={(e) => setNewConcept(e.target.value)}
                    placeholder="concept_name"
                    className="bg-slate-800 border-slate-700 text-white placeholder-slate-500"
                  />
                </div>
                <div className="col-span-8 space-y-2">
                  <Label className="text-xs text-slate-400">Aliases (comma-separated)</Label>
                  <Input
                    value={newAliases}
                    onChange={(e) => setNewAliases(e.target.value)}
                    placeholder="alias1, alias2, alias3"
                    className="bg-slate-800 border-slate-700 text-white placeholder-slate-500"
                  />
                </div>
                <div className="col-span-1">
                  <Button
                    onClick={handleAddSynonym}
                    disabled={!newConcept.trim()}
                    size="icon"
                    className="bg-emerald-600 hover:bg-emerald-500 text-white"
                  >
                    <Plus className="w-4 h-4" />
                  </Button>
                </div>
              </div>
            </div>
          </>
        )}
      </Card>

      {/* Info */}
      <Card className="bg-purple-500/5 border-purple-500/10 p-6">
        <h3 className="text-sm font-semibold text-purple-400 mb-2">How it works</h3>
        <ul className="space-y-2 text-sm text-slate-400">
          <li className="flex items-start gap-2">
            <span className="text-purple-400 mt-0.5">•</span>
            <span>Uses LLM to generate contextual synonyms for concepts</span>
          </li>
          <li className="flex items-start gap-2">
            <span className="text-purple-400 mt-0.5">•</span>
            <span>Supports multilingual synonyms (English, French, etc.)</span>
          </li>
          <li className="flex items-start gap-2">
            <span className="text-purple-400 mt-0.5">•</span>
            <span>Automatically merges with existing synonyms.yml file</span>
          </li>
        </ul>
      </Card>
    </div>
  );
}

