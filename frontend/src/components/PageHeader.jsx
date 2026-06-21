export default function PageHeader({ overline, title, subtitle, action }) {
  return (
    <div className="flex items-end justify-between gap-6 mb-10">
      <div>
        {overline && (
          <div className="text-[11px] uppercase tracking-[0.25em] text-green-deep mb-3">{overline}</div>
        )}
        <h1 className="font-serif text-4xl sm:text-5xl font-light leading-none text-ink">{title}</h1>
        {subtitle && <p className="text-muted-foreground text-sm mt-3 max-w-xl">{subtitle}</p>}
      </div>
      {action}
    </div>
  );
}
