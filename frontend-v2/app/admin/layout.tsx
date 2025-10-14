'use client';

import { useState, useEffect } from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { motion } from 'framer-motion';
import {
  Settings,
  Database,
  MessageSquare,
  Scissors,
  Brain,
  Activity,
  BookOpen,
  BarChart3,
  GitCompare,
  Shield,
} from 'lucide-react';
import { cn } from '@/lib/utils';

const adminRoutes = [
  {
    label: 'Dashboard',
    href: '/admin',
    icon: Activity,
  },
  {
    label: 'Ontology Generator',
    href: '/admin/ontology',
    icon: Database,
  },
  {
    label: 'Synonyms Builder',
    href: '/admin/synonyms',
    icon: MessageSquare,
  },
  {
    label: 'Concept Pruner',
    href: '/admin/pruner',
    icon: Scissors,
  },
  {
    label: 'RAG Studio',
    href: '/admin/rag',
    icon: Brain,
  },
  {
    label: 'SLO Metrics',
    href: '/admin/slo',
    icon: BarChart3,
  },
  {
    label: 'Runbook',
    href: '/admin/runbook',
    icon: BookOpen,
  },
  {
    label: 'Metrics',
    href: '/admin/metrics',
    icon: Activity,
  },
  {
    label: 'Version Compare',
    href: '/admin/versions',
    icon: GitCompare,
  },
];

export default function AdminLayout({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [isLoading, setIsLoading] = useState(true);
  const [adminToken, setAdminToken] = useState('');

  useEffect(() => {
    // Check if admin token exists
    const token = localStorage.getItem('gift-genie-admin-token');
    if (token) {
      setAdminToken(token);
      setIsAuthenticated(true);
    }
    setIsLoading(false);
  }, []);

  const handleLogin = (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const formData = new FormData(e.currentTarget);
    const token = formData.get('token') as string;
    
    if (token) {
      localStorage.setItem('gift-genie-admin-token', token);
      setAdminToken(token);
      setIsAuthenticated(true);
    }
  };

  const handleLogout = () => {
    localStorage.removeItem('gift-genie-admin-token');
    setAdminToken('');
    setIsAuthenticated(false);
  };

  if (isLoading) {
    return (
      <div className="min-h-screen bg-slate-950 flex items-center justify-center">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-emerald-500" />
      </div>
    );
  }

  if (!isAuthenticated) {
    return (
      <div className="min-h-screen bg-slate-950 flex items-center justify-center px-4">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="w-full max-w-md"
        >
          <div className="bg-slate-900 border border-slate-800 rounded-xl p-8 shadow-2xl">
            <div className="flex items-center justify-center mb-6">
              <div className="p-3 bg-emerald-500/10 rounded-lg">
                <Shield className="w-8 h-8 text-emerald-500" />
              </div>
            </div>
            
            <h1 className="text-2xl font-bold text-white text-center mb-2">
              Admin Access
            </h1>
            <p className="text-slate-400 text-center mb-6">
              Enter your admin token to continue
            </p>

            <form onSubmit={handleLogin} className="space-y-4">
              <div>
                <label htmlFor="token" className="block text-sm font-medium text-slate-300 mb-2">
                  Admin Token
                </label>
                <input
                  type="password"
                  name="token"
                  id="token"
                  className="w-full bg-slate-800 border border-slate-700 rounded-lg px-4 py-3 text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-emerald-500 focus:border-transparent transition-all"
                  placeholder="Enter your admin token"
                  required
                />
              </div>

              <button
                type="submit"
                className="w-full bg-emerald-600 hover:bg-emerald-500 text-white font-medium py-3 px-4 rounded-lg transition-colors focus:outline-none focus:ring-2 focus:ring-emerald-500 focus:ring-offset-2 focus:ring-offset-slate-900"
              >
                Access Admin Panel
              </button>
            </form>

            <p className="mt-6 text-xs text-slate-500 text-center">
              Token is stored locally and sent with API requests via X-Admin-Token header
            </p>
          </div>
        </motion.div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-950">
      {/* Header */}
      <header className="sticky top-0 z-50 bg-slate-900/80 backdrop-blur-xl border-b border-slate-800">
        <div className="flex items-center justify-between px-6 py-4">
          <div className="flex items-center gap-4">
            <Link href="/" className="text-slate-400 hover:text-white transition-colors">
              <Settings className="w-5 h-5" />
            </Link>
            <div>
              <h1 className="text-lg font-bold text-white">Admin Panel</h1>
              <p className="text-xs text-slate-400">Gift Genie Administration</p>
            </div>
          </div>

          <div className="flex items-center gap-4">
            <div className="text-right">
              <p className="text-xs text-slate-400">Token Active</p>
              <p className="text-xs font-mono text-emerald-400">{adminToken.substring(0, 12)}...</p>
            </div>
            <button
              onClick={handleLogout}
              className="px-4 py-2 text-sm text-slate-400 hover:text-white border border-slate-700 hover:border-slate-600 rounded-lg transition-colors"
            >
              Logout
            </button>
          </div>
        </div>
      </header>

      <div className="flex">
        {/* Sidebar */}
        <aside className="w-64 border-r border-slate-800 min-h-[calc(100vh-73px)] bg-slate-900/50">
          <nav className="p-4 space-y-1">
            {adminRoutes.map((route) => {
              const isActive = pathname === route.href;
              const Icon = route.icon;

              return (
                <Link
                  key={route.href}
                  href={route.href}
                  className={cn(
                    'flex items-center gap-3 px-4 py-3 rounded-lg transition-all relative group',
                    isActive
                      ? 'bg-emerald-500/10 text-emerald-400 shadow-lg shadow-emerald-500/10'
                      : 'text-slate-400 hover:text-white hover:bg-slate-800'
                  )}
                >
                  {isActive && (
                    <motion.div
                      layoutId="activeTab"
                      className="absolute inset-0 bg-emerald-500/10 rounded-lg border border-emerald-500/20"
                      transition={{ type: 'spring', bounce: 0.2, duration: 0.6 }}
                    />
                  )}
                  
                  <Icon className={cn('w-5 h-5 relative z-10', isActive && 'text-emerald-400')} />
                  <span className="text-sm font-medium relative z-10">{route.label}</span>
                </Link>
              );
            })}
          </nav>
        </aside>

        {/* Main Content */}
        <main className="flex-1 p-8">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.3 }}
          >
            {children}
          </motion.div>
        </main>
      </div>
    </div>
  );
}

