// Tiny synchronous event bus. Names and payloads are listed in docs/CONTRACT.md.
export class Events {
  constructor() { this.m = new Map(); }
  on(n, f) { if (!this.m.has(n)) this.m.set(n, []); this.m.get(n).push(f); return () => this.off(n, f); }
  off(n, f) { const a = this.m.get(n); if (a) { const i = a.indexOf(f); if (i >= 0) a.splice(i, 1); } }
  emit(n, p = {}) { const a = this.m.get(n); if (a) for (let i = 0; i < a.length; i++) a[i](p); }
}
