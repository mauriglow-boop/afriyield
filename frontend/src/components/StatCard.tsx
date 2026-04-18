interface StatCardProps {
  title: string;
  value: string;
  caption: string;
  accent: 'gold' | 'emerald' | 'sunset' | 'coral';
}

const accentClasses: Record<StatCardProps['accent'], string> = {
  gold: 'bg-gold-300/90 text-slate-950',
  emerald: 'bg-emerald-300/90 text-slate-950',
  sunset: 'bg-sunset-300/90 text-slate-950',
  coral: 'bg-coral-300/90 text-slate-950',
};

export function StatCard({ title, value, caption, accent }: StatCardProps) {
  return (
    <article className="section-card p-6">
      <div className="flex items-center justify-between gap-4">
        <div>
          <p className="text-sm uppercase tracking-[0.3em] text-slate-400">{title}</p>
          <p className="mt-3 text-3xl font-semibold text-white">{value}</p>
        </div>
        <div className={`rounded-3xl px-4 py-2 text-sm font-semibold ${accentClasses[accent]}`}>
          {caption}
        </div>
      </div>
    </article>
  );
}
