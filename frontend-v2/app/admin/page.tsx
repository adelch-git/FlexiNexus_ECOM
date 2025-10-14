'use client';

import { motion } from 'framer-motion';
import Link from 'next/link';
import {
  Database,
  MessageSquare,
  Scissors,
  Brain,
  Activity,
  BookOpen,
  BarChart3,
  GitCompare,
  ArrowRight,
  Sparkles,
} from 'lucide-react';
import { Card } from '@/components/ui/card';

const adminTools = [
  {
    title: 'Ontology Generator',
    description: 'Generate ontologies for eBay, Amazon, and Shopify using ML clustering',
    href: '/admin/ontology',
    icon: Database,
    color: 'from-blue-500 to-cyan-500',
    stats: { label: 'Platforms', value: '3' },
  },
  {
    title: 'Synonyms Builder',
    description: 'Build and manage synonyms for concepts across all platforms',
    href: '/admin/synonyms',
    icon: MessageSquare,
    color: 'from-purple-500 to-pink-500',
    stats: { label: 'Auto-generated', value: 'Yes' },
  },
  {
    title: 'Concept Pruner',
    description: 'Prune underperforming concepts based on coverage and CTR metrics',
    href: '/admin/pruner',
    icon: Scissors,
    color: 'from-orange-500 to-red-500',
    stats: { label: 'Min CTR', value: '5%' },
  },
  {
    title: 'RAG Studio',
    description: 'Manage RAG system facets, promote candidates, and run assimilation',
    href: '/admin/rag',
    icon: Brain,
    color: 'from-emerald-500 to-teal-500',
    stats: { label: 'Sources', value: 'Reviews' },
  },
  {
    title: 'SLO Metrics',
    description: 'Monitor Service Level Objectives and performance metrics',
    href: '/admin/slo',
    icon: BarChart3,
    color: 'from-violet-500 to-purple-500',
    stats: { label: 'Uptime', value: '99.9%' },
  },
  {
    title: 'Runbook',
    description: 'Operational documentation and troubleshooting guides',
    href: '/admin/runbook',
    icon: BookOpen,
    color: 'from-amber-500 to-orange-500',
    stats: { label: 'Guides', value: '12+' },
  },
  {
    title: 'Metrics Dashboard',
    description: 'Lightweight metrics and performance monitoring',
    href: '/admin/metrics',
    icon: Activity,
    color: 'from-green-500 to-emerald-500',
    stats: { label: 'Real-time', value: 'Yes' },
  },
  {
    title: 'Version Compare',
    description: 'Compare different versions of ontologies and configurations',
    href: '/admin/versions',
    icon: GitCompare,
    color: 'from-cyan-500 to-blue-500',
    stats: { label: 'Versions', value: 'All' },
  },
];

export default function AdminDashboard() {
  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="space-y-2">
        <motion.div
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
          className="flex items-center gap-3"
        >
          <div className="p-2 bg-emerald-500/10 rounded-lg">
            <Sparkles className="w-6 h-6 text-emerald-500" />
          </div>
          <div>
            <h1 className="text-3xl font-bold text-white">Admin Dashboard</h1>
            <p className="text-slate-400">Manage ontologies, RAG, and system configurations</p>
          </div>
        </motion.div>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        {[
          { label: 'Total Concepts', value: '200+', color: 'text-blue-400' },
          { label: 'Active Platforms', value: '3', color: 'text-emerald-400' },
          { label: 'Synonyms', value: '500+', color: 'text-purple-400' },
          { label: 'RAG Candidates', value: '50+', color: 'text-orange-400' },
        ].map((stat, index) => (
          <motion.div
            key={stat.label}
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: index * 0.1 }}
          >
            <Card className="bg-slate-900/50 border-slate-800 p-4 hover:border-slate-700 transition-colors">
              <p className="text-sm text-slate-400 mb-1">{stat.label}</p>
              <p className={`text-2xl font-bold ${stat.color}`}>{stat.value}</p>
            </Card>
          </motion.div>
        ))}
      </div>

      {/* Tools Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {adminTools.map((tool, index) => {
          const Icon = tool.icon;
          
          return (
            <motion.div
              key={tool.href}
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.1 + index * 0.05 }}
            >
              <Link href={tool.href}>
                <Card className="group bg-slate-900/50 border-slate-800 p-6 hover:border-slate-700 hover:shadow-xl hover:shadow-emerald-500/5 transition-all cursor-pointer h-full">
                  {/* Icon with gradient */}
                  <div className="relative mb-4">
                    <div className={`absolute inset-0 bg-gradient-to-br ${tool.color} opacity-20 blur-xl group-hover:opacity-30 transition-opacity`} />
                    <div className={`relative p-3 bg-gradient-to-br ${tool.color} rounded-xl w-fit`}>
                      <Icon className="w-6 h-6 text-white" />
                    </div>
                  </div>

                  {/* Content */}
                  <h3 className="text-lg font-semibold text-white mb-2 group-hover:text-emerald-400 transition-colors">
                    {tool.title}
                  </h3>
                  <p className="text-sm text-slate-400 mb-4 line-clamp-2">
                    {tool.description}
                  </p>

                  {/* Stats */}
                  <div className="flex items-center justify-between pt-4 border-t border-slate-800">
                    <div>
                      <p className="text-xs text-slate-500">{tool.stats.label}</p>
                      <p className="text-sm font-medium text-slate-300">{tool.stats.value}</p>
                    </div>
                    <ArrowRight className="w-5 h-5 text-slate-600 group-hover:text-emerald-400 group-hover:translate-x-1 transition-all" />
                  </div>
                </Card>
              </Link>
            </motion.div>
          );
        })}
      </div>

      {/* Quick Actions */}
      <Card className="bg-slate-900/50 border-slate-800 p-6">
        <h2 className="text-xl font-semibold text-white mb-4">Quick Actions</h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <Link
            href="/admin/ontology"
            className="flex items-center gap-3 p-4 bg-slate-800/50 hover:bg-slate-800 rounded-lg transition-colors group"
          >
            <Database className="w-5 h-5 text-blue-400" />
            <div>
              <p className="text-sm font-medium text-white group-hover:text-blue-400 transition-colors">
                Generate Ontology
              </p>
              <p className="text-xs text-slate-400">Create new ontology files</p>
            </div>
          </Link>

          <Link
            href="/admin/rag"
            className="flex items-center gap-3 p-4 bg-slate-800/50 hover:bg-slate-800 rounded-lg transition-colors group"
          >
            <Brain className="w-5 h-5 text-emerald-400" />
            <div>
              <p className="text-sm font-medium text-white group-hover:text-emerald-400 transition-colors">
                Run RAG Assimilation
              </p>
              <p className="text-xs text-slate-400">Process review data</p>
            </div>
          </Link>

          <Link
            href="/admin/pruner"
            className="flex items-center gap-3 p-4 bg-slate-800/50 hover:bg-slate-800 rounded-lg transition-colors group"
          >
            <Scissors className="w-5 h-5 text-orange-400" />
            <div>
              <p className="text-sm font-medium text-white group-hover:text-orange-400 transition-colors">
                Prune Concepts
              </p>
              <p className="text-xs text-slate-400">Remove underperformers</p>
            </div>
          </Link>
        </div>
      </Card>
    </div>
  );
}

