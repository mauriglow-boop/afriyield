import { Link } from 'react-router-dom';

export function Terms() {
  return (
    <section className="min-h-screen px-4 py-14 sm:px-6 lg:px-8">
      <div className="mx-auto max-w-5xl space-y-8">
        <div className="rounded-3xl border border-white/10 bg-slate-950/80 p-8 shadow-glass backdrop-blur-xl">
          <h1 className="text-4xl font-semibold text-white">Terms of Service</h1>
          <p className="mt-4 text-slate-400">Last updated: April 12, 2026</p>
        </div>

        <div className="space-y-8 rounded-3xl border border-white/10 bg-slate-900/70 p-8 shadow-glass backdrop-blur-xl">
          <section className="space-y-4">
            <h2 className="text-2xl font-semibold text-white">1. Acceptance of Terms</h2>
            <p className="text-slate-300">
              By connecting your wallet and using AfriYield, you agree to these Terms of Service.
              If you do not agree with any part of these terms, do not proceed with the wallet connection or platform use.
            </p>
          </section>

          <section className="space-y-4">
            <h2 className="text-2xl font-semibold text-white">2. Wallet Connection and Access</h2>
            <p className="text-slate-300">
              Connecting a wallet is required to access DeFi features on AfriYield. Wallet authentication is provided through your wallet provider, and AfriYield does not store your private keys.
            </p>
            <p className="text-slate-300">
              You are responsible for maintaining the security of your wallet, credentials, and connected device. AfriYield is not liable for losses caused by compromised wallets or unauthorized access.
            </p>
          </section>

          <section className="space-y-4">
            <h2 className="text-2xl font-semibold text-white">3. User Responsibilities</h2>
            <p className="text-slate-300">
              You agree to use AfriYield only for lawful purposes and in compliance with all applicable laws and regulations.
              You must not use the platform for fraudulent activity, money laundering, or any action that violates third-party rights.
            </p>
          </section>

          <section className="space-y-4">
            <h2 className="text-2xl font-semibold text-white">4. Risk and Liability</h2>
            <p className="text-slate-300">
              DeFi interactions carry risk. Token balances, market prices, and network conditions may change rapidly. AfriYield does not guarantee investment returns.
            </p>
            <p className="text-slate-300">
              AfriYield is provided "as is" without warranties of any kind. To the fullest extent permitted by law, AfriYield is not responsible for losses arising from smart contract failures, network outages, or user errors.
            </p>
          </section>

          <section className="space-y-4">
            <h2 className="text-2xl font-semibold text-white">5. Privacy and Data</h2>
            <p className="text-slate-300">
              AfriYield collects only the information necessary to provide the service, such as wallet address and transaction data required for portfolio display.
              We do not collect private keys or seed phrases.
            </p>
          </section>

          <section className="space-y-4">
            <h2 className="text-2xl font-semibold text-white">6. Termination</h2>
            <p className="text-slate-300">
              AfriYield may suspend or terminate access to the service if you violate these Terms of Service or if your account is involved in prohibited activity.
            </p>
          </section>

          <section className="space-y-4">
            <h2 className="text-2xl font-semibold text-white">7. Contact</h2>
            <p className="text-slate-300">
              For questions about these terms, please contact support through the platform.
            </p>
            <p className="text-slate-300">
              Return to the <Link to="/app/wallet" className="text-blue-400 hover:text-blue-300">AfriYield homepage</Link> at any time.
            </p>
          </section>
        </div>
      </div>
    </section>
  );
}
