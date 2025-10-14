'use client';

import * as React from 'react';
import { motion } from 'framer-motion';
import { 
  Sparkles, 
  Zap, 
  Brain, 
  Target, 
  ArrowRight, 
  Check,
  Star,
  TrendingUp,
  Shield,
  Globe
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';

export default function HomePage() {
  return (
    <div className="flex min-h-screen flex-col">
      {/* Header - Ultra Professional (Linear style) */}
      <header className="sticky top-0 z-50 w-full border-b border-border/40 bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60">
        <div className="container flex h-14 max-w-screen-2xl items-center">
          <div className="mr-4 flex">
            <a className="mr-6 flex items-center space-x-2" href="/">
              <Sparkles className="h-6 w-6 text-primary" />
              <span className="hidden font-bold sm:inline-block">Gift Genie</span>
            </a>
          </div>
          <div className="flex flex-1 items-center justify-between space-x-2 md:justify-end">
            <nav className="flex items-center space-x-6 text-sm font-medium">
              <a
                href="#features"
                className="transition-colors hover:text-foreground/80 text-foreground/60"
              >
                Features
              </a>
              <a
                href="#pricing"
                className="transition-colors hover:text-foreground/80 text-foreground/60"
              >
                Pricing
              </a>
              <a
                href="#about"
                className="transition-colors hover:text-foreground/80 text-foreground/60"
              >
                About
              </a>
            </nav>
            <div className="flex items-center gap-2">
              <Button variant="ghost" size="sm">
                Sign In
              </Button>
              <a href="/search">
                <Button size="sm">
                  Get Started
                  <ArrowRight className="ml-2 h-4 w-4" />
                </Button>
              </a>
            </div>
          </div>
        </div>
      </header>

      {/* Hero Section - Vercel/Linear style */}
      <section className="container flex flex-col items-center gap-4 pb-8 pt-16 md:py-24 lg:py-32">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5 }}
          className="flex flex-col items-center gap-4 text-center"
        >
          <Badge variant="secondary" className="px-4 py-1">
            <Sparkles className="mr-1 h-3 w-3" />
            Powered by Advanced AI
          </Badge>
          
          <h1 className="max-w-4xl text-4xl font-bold tracking-tight lg:text-6xl">
            Find the Perfect Gift
            <br />
            <span className="text-primary">with AI Intelligence</span>
          </h1>
          
          <p className="max-w-2xl text-lg text-muted-foreground">
            Revolutionary AI platform that understands context, preferences, and emotions
            to recommend gifts that truly matter. Built for scale, designed for perfection.
          </p>
          
          <div className="flex gap-3 mt-4">
            <a href="/search">
              <Button size="lg">
                Start Discovering
                <ArrowRight className="ml-2 h-4 w-4" />
              </Button>
            </a>
            <Button size="lg" variant="outline">
              Watch Demo
            </Button>
          </div>
          
          {/* Social Proof */}
          <div className="mt-8 flex items-center gap-8 text-sm text-muted-foreground">
            <div className="flex items-center gap-2">
              <Star className="h-4 w-4 fill-primary text-primary" />
              <span className="font-semibold text-foreground">4.9/5</span>
              <span>from 10K+ users</span>
            </div>
            <div className="flex items-center gap-2">
              <Check className="h-4 w-4 text-primary" />
              <span>1M+ gifts discovered</span>
            </div>
            <div className="flex items-center gap-2">
              <Zap className="h-4 w-4 text-primary" />
              <span>&lt;2s response time</span>
            </div>
          </div>
        </motion.div>
      </section>

      {/* Features Grid - Professional Cards */}
      <section id="features" className="container py-16 md:py-24">
        <div className="mx-auto flex max-w-5xl flex-col items-center gap-4 text-center">
          <Badge variant="secondary">Features</Badge>
          <h2 className="text-3xl font-bold tracking-tight lg:text-4xl">
            Built for Scale & Performance
          </h2>
          <p className="max-w-2xl text-muted-foreground">
            Enterprise-grade AI platform with revolutionary features designed for
            professional use.
          </p>
        </div>

        <div className="mx-auto mt-12 grid max-w-6xl gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {[
            {
              icon: Brain,
              title: 'Advanced AI Engine',
              description: 'Multi-domain ontology system with hybrid generation and real-time learning.',
              color: 'text-purple-500',
            },
            {
              icon: Zap,
              title: 'Lightning Fast',
              description: 'Sub-second response times with intelligent caching and optimization.',
              color: 'text-yellow-500',
            },
            {
              icon: Target,
              title: 'Precision Matching',
              description: 'ML-powered ranking with BERT classification and LightGBM scoring.',
              color: 'text-blue-500',
            },
            {
              icon: Shield,
              title: 'Enterprise Security',
              description: 'Production-grade reliability with circuit breakers and graceful degradation.',
              color: 'text-green-500',
            },
            {
              icon: TrendingUp,
              title: 'Real-time Analytics',
              description: 'Comprehensive monitoring with Prometheus metrics and health checks.',
              color: 'text-orange-500',
            },
            {
              icon: Globe,
              title: 'Multi-Platform',
              description: 'Universal adapter system supporting e-commerce, procurement, and more.',
              color: 'text-cyan-500',
            },
          ].map((feature, index) => (
            <motion.div
              key={feature.title}
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.5, delay: index * 0.1 }}
            >
              <Card className="h-full transition-all hover:-translate-y-1">
                <CardHeader>
                  <feature.icon className={`h-10 w-10 ${feature.color}`} />
                  <CardTitle className="mt-4">{feature.title}</CardTitle>
                  <CardDescription>{feature.description}</CardDescription>
                </CardHeader>
              </Card>
            </motion.div>
          ))}
        </div>
      </section>

      {/* Stats Section - Stripe style */}
      <section className="border-t border-border bg-muted/30 py-16 md:py-24">
        <div className="container">
          <div className="mx-auto grid max-w-6xl gap-8 sm:grid-cols-2 lg:grid-cols-4">
            {[
              { label: 'Requests/Day', value: '10M+' },
              { label: 'Average Response', value: '<2s' },
              { label: 'Uptime SLA', value: '99.9%' },
              { label: 'Active Users', value: '50K+' },
            ].map((stat) => (
              <div key={stat.label} className="flex flex-col items-center gap-2">
                <div className="text-4xl font-bold text-primary">{stat.value}</div>
                <div className="text-sm text-muted-foreground">{stat.label}</div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* CTA Section */}
      <section className="container py-16 md:py-24">
        <Card className="mx-auto max-w-4xl border-primary/20 bg-gradient-to-r from-primary/5 to-primary/10">
          <CardHeader className="text-center">
            <CardTitle className="text-3xl">Ready to Get Started?</CardTitle>
            <CardDescription className="text-base">
              Join thousands of users discovering perfect gifts with AI
            </CardDescription>
          </CardHeader>
          <CardContent className="flex justify-center gap-4">
            <Button size="lg">
              Start Free Trial
              <ArrowRight className="ml-2 h-4 w-4" />
            </Button>
            <Button size="lg" variant="outline">
              Talk to Sales
            </Button>
          </CardContent>
        </Card>
      </section>

      {/* Footer - Professional */}
      <footer className="border-t border-border bg-muted/30 py-12">
        <div className="container">
          <div className="grid gap-8 lg:grid-cols-4">
            <div>
              <div className="flex items-center gap-2">
                <Sparkles className="h-6 w-6 text-primary" />
                <span className="font-bold">Gift Genie</span>
              </div>
              <p className="mt-4 text-sm text-muted-foreground">
                Revolutionary AI platform for personalized gift discovery.
              </p>
            </div>
            <div>
              <h3 className="font-semibold">Product</h3>
              <ul className="mt-4 space-y-2 text-sm text-muted-foreground">
                <li>
                  <a href="#" className="hover:text-foreground transition-colors">
                    Features
                  </a>
                </li>
                <li>
                  <a href="#" className="hover:text-foreground transition-colors">
                    Pricing
                  </a>
                </li>
                <li>
                  <a href="#" className="hover:text-foreground transition-colors">
                    API
                  </a>
                </li>
              </ul>
            </div>
            <div>
              <h3 className="font-semibold">Company</h3>
              <ul className="mt-4 space-y-2 text-sm text-muted-foreground">
                <li>
                  <a href="#" className="hover:text-foreground transition-colors">
                    About
                  </a>
                </li>
                <li>
                  <a href="#" className="hover:text-foreground transition-colors">
                    Blog
                  </a>
                </li>
                <li>
                  <a href="#" className="hover:text-foreground transition-colors">
                    Careers
                  </a>
                </li>
              </ul>
            </div>
            <div>
              <h3 className="font-semibold">Legal</h3>
              <ul className="mt-4 space-y-2 text-sm text-muted-foreground">
                <li>
                  <a href="#" className="hover:text-foreground transition-colors">
                    Privacy
                  </a>
                </li>
                <li>
                  <a href="#" className="hover:text-foreground transition-colors">
                    Terms
                  </a>
                </li>
                <li>
                  <a href="#" className="hover:text-foreground transition-colors">
                    Security
                  </a>
                </li>
              </ul>
            </div>
          </div>
          <div className="mt-12 border-t border-border pt-8 text-center text-sm text-muted-foreground">
            <p>© 2025 Gift Genie. All rights reserved.</p>
          </div>
        </div>
      </footer>
    </div>
  );
}

