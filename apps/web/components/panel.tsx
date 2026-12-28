import type { ReactNode } from "react";

export function Panel({ title, eyebrow, action, children, className = "" }: { title: string; eyebrow?: string; action?: ReactNode; children: ReactNode; className?: string }) {
  return (
    <section className={`panel ${className}`}>
      <div className="panel-header">
        <div>{eyebrow ? <div className="panel-eyebrow">{eyebrow}</div> : null}<h2>{title}</h2></div>
        {action ? <div className="panel-action">{action}</div> : null}
      </div>
      <div className="panel-body">{children}</div>
    </section>
  );
}

export function EmptyState({ title, description, code }: { title: string; description: string; code?: string }) {
  return (
    <div className="empty-state">
      <div className="empty-symbol">—</div>
      <strong>{title}</strong>
      <p>{description}</p>
      {code ? <code>{code}</code> : null}
    </div>
  );
}
