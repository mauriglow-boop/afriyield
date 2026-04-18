import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowRight, Shield, Zap, Globe, TrendingUp, Users, Star, ChevronDown, ChevronUp, ExternalLink, Mail, Phone, MapPin } from 'lucide-react';
import { Button } from '../components/Forms';
import { Logo } from '../components/Logo';

interface FAQItem {
  question: string;
  answer: string;
}

interface NewsItem {
  title: string;
  date: string;
  excerpt: string;
  category: string;
  readMore?: string;
}

export function Landing() {
  const [expandedFAQ, setExpandedFAQ] = useState<number | null>(null);
  const navigate = useNavigate();

  const faqs: FAQItem[] = [
    {
      question: "What is AfriYield?",
      answer: "AfriYield is Africa's premier DeFi platform, connecting African investors with global yield opportunities through secure, user-friendly Web3 technology."
    },
    {
      question: "How do I get started?",
      answer: "Simply create an account, connect your wallet, and start exploring yield opportunities. Our platform guides you through every step with African-first design principles."
    },
    {
      question: "Is my money safe?",
      answer: "Yes! We use industry-standard security practices, multi-signature wallets, and audited smart contracts. Your funds remain in your control at all times."
    },
    {
      question: "What cryptocurrencies are supported?",
      answer: "We support major cryptocurrencies including ETH, BNB, USDC, USDT, and various African-focused tokens. More integrations are coming soon."
    },
    {
      question: "Are there any fees?",
      answer: "We charge minimal fees for transactions and premium features. Our goal is to make DeFi accessible to everyone in Africa."
    },
    {
      question: "Can I withdraw my funds anytime?",
      answer: "Yes, you maintain full control of your assets. Withdrawals are processed instantly on supported networks."
    }
  ];

  const newsItems: NewsItem[] = [
    {
      title: "AfriYield Partners with Leading African Banks",
      date: "April 10, 2026",
      excerpt: "We're excited to announce partnerships with major African financial institutions to bring DeFi to traditional banking customers.",
      category: "Partnerships",
      readMore: "#"
    },
    {
      title: "New Yield Farming Opportunities Launch",
      date: "April 5, 2026",
      excerpt: "Discover high-yield farming opportunities with our latest protocol integrations, offering up to 25% APY.",
      category: "Features",
      readMore: "#"
    },
    {
      title: "AfriYield Community Governance Goes Live",
      date: "March 28, 2026",
      excerpt: "AYC token holders can now participate in platform governance, shaping the future of African DeFi.",
      category: "Governance",
      readMore: "#"
    },
    {
      title: "Mobile App Beta Testing Begins",
      date: "March 20, 2026",
      excerpt: "Our mobile app is now in beta testing. Join our waitlist to be among the first to experience DeFi on-the-go.",
      category: "Updates",
      readMore: "#"
    }
  ];

  const toggleFAQ = (index: number) => {
    setExpandedFAQ(expandedFAQ === index ? null : index);
  };

  return (
    <div className="min-h-screen bg-afri bg-afri-gradient text-slate-100">
      {/* Background Effects */}
      <div className="absolute inset-0 bg-[radial-gradient(circle_at_top_left,_rgba(251,191,36,0.16),_transparent_25%),radial-gradient(circle_at_bottom_right,_rgba(16,185,129,0.12),_transparent_25%)] pointer-events-none"></div>

      {/* Navigation */}
      <nav className="relative z-10 border-b border-white/10 bg-slate-950/80 backdrop-blur-xl">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="flex h-16 items-center justify-between">
            <div className="flex items-center gap-3">
              <Logo size="sm" />
              <span className="text-xl font-bold text-white">AfriYield</span>
            </div>

            <div className="hidden md:flex items-center gap-8">
              <a href="#features" className="text-slate-300 hover:text-white transition">Features</a>
              <a href="#news" className="text-slate-300 hover:text-white transition">News</a>
              <a href="#faq" className="text-slate-300 hover:text-white transition">FAQ</a>
              <a href="#contact" className="text-slate-300 hover:text-white transition">Contact</a>
            </div>

            <div className="flex items-center gap-3">
              <Button
                onClick={() => navigate('/login')}
                className="bg-white/10 hover:bg-white/20 text-white border-white/20"
              >
                Login
              </Button>
              <Button
                onClick={() => navigate('/login')}
                className="bg-gradient-to-r from-gold to-emerald hover:from-gold/90 hover:to-emerald/90"
              >
                Get Started
              </Button>
            </div>
          </div>
        </div>
      </nav>

      {/* Hero Section */}
      <section className="relative px-4 py-20 sm:px-6 lg:px-8">
        <div className="mx-auto max-w-7xl text-center">
          <h1 className="text-4xl font-bold tracking-tight text-white sm:text-6xl">
            Africa's Gateway to
            <span className="block bg-gradient-to-r from-gold to-emerald bg-clip-text text-transparent">
              Global DeFi
            </span>
          </h1>

          <p className="mx-auto mt-6 max-w-2xl text-lg leading-8 text-slate-300">
            Experience the future of finance with AfriYield. Connect your wallet, explore yield opportunities,
            and grow your wealth through Africa's premier decentralized finance platform.
          </p>

          <div className="mt-10 flex items-center justify-center gap-x-6">
            <Button
              onClick={() => navigate('/login')}
              className="bg-gradient-to-r from-gold to-emerald hover:from-gold/90 hover:to-emerald/90 text-slate-950 px-8 py-4 text-lg font-semibold"
            >
              Start Earning Today
              <ArrowRight className="ml-2 h-5 w-5" />
            </Button>
            <Button
              onClick={() => document.getElementById('features')?.scrollIntoView({ behavior: 'smooth' })}
              className="border border-white/20 bg-white/5 hover:bg-white/10 px-8 py-4 text-lg font-semibold"
            >
              Learn More
            </Button>
          </div>

          {/* Stats */}
          <div className="mt-16 grid grid-cols-2 gap-8 md:grid-cols-4">
            <div className="text-center">
              <div className="text-3xl font-bold text-gold">$2.5M+</div>
              <div className="text-sm text-slate-400">TVL</div>
            </div>
            <div className="text-center">
              <div className="text-3xl font-bold text-emerald">50K+</div>
              <div className="text-sm text-slate-400">Users</div>
            </div>
            <div className="text-center">
              <div className="text-3xl font-bold text-gold">25%</div>
              <div className="text-sm text-slate-400">Avg APY</div>
            </div>
            <div className="text-center">
              <div className="text-3xl font-bold text-emerald">54</div>
              <div className="text-sm text-slate-400">Countries</div>
            </div>
          </div>
        </div>
      </section>

      {/* Features Section */}
      <section id="features" className="relative px-4 py-20 sm:px-6 lg:px-8 bg-slate-950/50">
        <div className="mx-auto max-w-7xl">
          <div className="text-center mb-16">
            <h2 className="text-3xl font-bold text-white sm:text-4xl">Why Choose AfriYield?</h2>
            <p className="mt-4 text-lg text-slate-300">
              Built for Africa, by Africans - experience DeFi designed with your needs in mind
            </p>
          </div>

          <div className="grid gap-8 md:grid-cols-2 lg:grid-cols-3">
            <div className="rounded-2xl bg-slate-900/50 p-8 border border-white/10">
              <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-gold/20 mb-4">
                <Shield className="h-6 w-6 text-gold" />
              </div>
              <h3 className="text-xl font-semibold text-white mb-3">Bank-Grade Security</h3>
              <p className="text-slate-300">
                Multi-signature wallets, audited contracts, and institutional-grade security protocols protect your assets.
              </p>
            </div>

            <div className="rounded-2xl bg-slate-900/50 p-8 border border-white/10">
              <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-emerald/20 mb-4">
                <Zap className="h-6 w-6 text-emerald" />
              </div>
              <h3 className="text-xl font-semibold text-white mb-3">High-Yield Opportunities</h3>
              <p className="text-slate-300">
                Access premium yield farming, staking, and lending opportunities across multiple protocols.
              </p>
            </div>

            <div className="rounded-2xl bg-slate-900/50 p-8 border border-white/10">
              <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-blue-500/20 mb-4">
                <Globe className="h-6 w-6 text-blue-400" />
              </div>
              <h3 className="text-xl font-semibold text-white mb-3">African-First Design</h3>
              <p className="text-slate-300">
                Intuitive interface designed for African users, with local languages and payment methods support.
              </p>
            </div>

            <div className="rounded-2xl bg-slate-900/50 p-8 border border-white/10">
              <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-purple-500/20 mb-4">
                <TrendingUp className="h-6 w-6 text-purple-400" />
              </div>
              <h3 className="text-xl font-semibold text-white mb-3">Real-Time Analytics</h3>
              <p className="text-slate-300">
                Advanced portfolio tracking, yield optimization, and risk management tools.
              </p>
            </div>

            <div className="rounded-2xl bg-slate-900/50 p-8 border border-white/10">
              <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-green-500/20 mb-4">
                <Users className="h-6 w-6 text-green-400" />
              </div>
              <h3 className="text-xl font-semibold text-white mb-3">Community Driven</h3>
              <p className="text-slate-300">
                Governance tokens, community rewards, and collaborative decision-making.
              </p>
            </div>

            <div className="rounded-2xl bg-slate-900/50 p-8 border border-white/10">
              <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-orange-500/20 mb-4">
                <Star className="h-6 w-6 text-orange-400" />
              </div>
              <h3 className="text-xl font-semibold text-white mb-3">24/7 Support</h3>
              <p className="text-slate-300">
                Round-the-clock customer support with dedicated African language assistance.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* News Section */}
      <section id="news" className="relative px-4 py-20 sm:px-6 lg:px-8">
        <div className="mx-auto max-w-7xl">
          <div className="text-center mb-16">
            <h2 className="text-3xl font-bold text-white sm:text-4xl">Latest News & Events</h2>
            <p className="mt-4 text-lg text-slate-300">
              Stay updated with the latest developments in African DeFi
            </p>
          </div>

          <div className="grid gap-8 md:grid-cols-2">
            {newsItems.map((item, index) => (
              <div key={index} className="rounded-2xl bg-slate-900/50 p-6 border border-white/10">
                <div className="flex items-start justify-between mb-4">
                  <span className="inline-flex items-center rounded-full bg-gold/20 px-3 py-1 text-sm font-medium text-gold">
                    {item.category}
                  </span>
                  <span className="text-sm text-slate-400">{item.date}</span>
                </div>
                <h3 className="text-xl font-semibold text-white mb-3">{item.title}</h3>
                <p className="text-slate-300 mb-4">{item.excerpt}</p>
                <a
                  href={item.readMore}
                  className="inline-flex items-center gap-2 text-gold hover:text-gold/80 transition"
                >
                  Read More <ExternalLink className="h-4 w-4" />
                </a>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* FAQ Section */}
      <section id="faq" className="relative px-4 py-20 sm:px-6 lg:px-8 bg-slate-950/50">
        <div className="mx-auto max-w-4xl">
          <div className="text-center mb-16">
            <h2 className="text-3xl font-bold text-white sm:text-4xl">Frequently Asked Questions</h2>
            <p className="mt-4 text-lg text-slate-300">
              Everything you need to know about getting started with AfriYield
            </p>
          </div>

          <div className="space-y-4">
            {faqs.map((faq, index) => (
              <div key={index} className="rounded-2xl bg-slate-900/50 border border-white/10 overflow-hidden">
                <button
                  onClick={() => toggleFAQ(index)}
                  className="w-full px-6 py-4 text-left flex items-center justify-between hover:bg-slate-800/50 transition"
                >
                  <span className="text-lg font-medium text-white">{faq.question}</span>
                  {expandedFAQ === index ? (
                    <ChevronUp className="h-5 w-5 text-slate-400" />
                  ) : (
                    <ChevronDown className="h-5 w-5 text-slate-400" />
                  )}
                </button>
                {expandedFAQ === index && (
                  <div className="px-6 pb-4">
                    <p className="text-slate-300">{faq.answer}</p>
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* CTA Section */}
      <section className="relative px-4 py-20 sm:px-6 lg:px-8">
        <div className="mx-auto max-w-4xl text-center">
          <h2 className="text-3xl font-bold text-white sm:text-4xl mb-6">
            Ready to Start Your DeFi Journey?
          </h2>
          <p className="text-lg text-slate-300 mb-8">
            Join thousands of African investors already earning yields through AfriYield.
            Your financial future starts here.
          </p>
          <Button
            onClick={() => navigate('/login')}
            className="bg-gradient-to-r from-gold to-emerald hover:from-gold/90 hover:to-emerald/90 text-slate-950 px-12 py-4 text-xl font-semibold"
          >
            Get Started Now
            <ArrowRight className="ml-2 h-6 w-6" />
          </Button>
        </div>
      </section>

      {/* Footer */}
      <footer id="contact" className="relative border-t border-white/10 bg-slate-950/80">
        <div className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:px-8">
          <div className="grid gap-8 md:grid-cols-4">
            <div className="md:col-span-2">
              <div className="flex items-center gap-3 mb-4">
                <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-gold to-emerald">
                  <span className="text-lg font-bold text-slate-950">A</span>
                </div>
                <span className="text-xl font-bold text-white">AfriYield</span>
              </div>
              <p className="text-slate-300 mb-6 max-w-md">
                Africa's premier decentralized finance platform, connecting investors with global yield opportunities through secure, user-friendly Web3 technology.
              </p>
              <div className="flex gap-4">
                <a href="#" className="text-slate-400 hover:text-white transition">
                  <Mail className="h-5 w-5" />
                </a>
                <a href="#" className="text-slate-400 hover:text-white transition">
                  <Phone className="h-5 w-5" />
                </a>
                <a href="#" className="text-slate-400 hover:text-white transition">
                  <MapPin className="h-5 w-5" />
                </a>
              </div>
            </div>

            <div>
              <h3 className="text-lg font-semibold text-white mb-4">Platform</h3>
              <ul className="space-y-2">
                <li><a href="#features" className="text-slate-400 hover:text-white transition">Features</a></li>
                <li><a href="#news" className="text-slate-400 hover:text-white transition">News</a></li>
                <li><a href="#faq" className="text-slate-400 hover:text-white transition">FAQ</a></li>
                <li><a href="/login" className="text-slate-400 hover:text-white transition">Login</a></li>
              </ul>
            </div>

            <div>
              <h3 className="text-lg font-semibold text-white mb-4">Support</h3>
              <ul className="space-y-2">
                <li><a href="#" className="text-slate-400 hover:text-white transition">Help Center</a></li>
                <li><a href="#" className="text-slate-400 hover:text-white transition">Contact Us</a></li>
                <li><a href="#" className="text-slate-400 hover:text-white transition">Community</a></li>
                <li><a href="#" className="text-slate-400 hover:text-white transition">Status</a></li>
              </ul>
            </div>
          </div>

          <div className="mt-8 pt-8 border-t border-white/10 flex flex-col sm:flex-row justify-between items-center">
            <p className="text-slate-400 text-sm">
              © 2026 AfriYield. All rights reserved.
            </p>
            <div className="flex gap-6 mt-4 sm:mt-0">
              <a href="/terms" className="text-slate-400 hover:text-white text-sm transition">Privacy Policy</a>
              <a href="/terms" className="text-slate-400 hover:text-white text-sm transition">Terms of Service</a>
              <a href="/terms" className="text-slate-400 hover:text-white text-sm transition">Cookie Policy</a>
            </div>
          </div>
        </div>
      </footer>
    </div>
  );
}