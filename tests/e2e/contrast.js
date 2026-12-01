() => {
  const parse = (c) => { const m = c.match(/[\d.]+/g); return m ? m.map(Number) : [0,0,0,0]; };
  const lum = ([r,g,b]) => { const f = (v) => { v/=255; return v <= .03928 ? v/12.92 : ((v+.055)/1.055)**2.4; }; return .2126*f(r)+.7152*f(g)+.0722*f(b); };
  const bgOf = (el) => { while (el) { const c = parse(getComputedStyle(el).backgroundColor); if ((c[3] ?? 1) > .5 && getComputedStyle(el).backgroundImage === "none") return c; if (getComputedStyle(el).backgroundImage !== "none") return null; el = el.parentElement; } return [255,255,255,1]; };
  const out = [];
  for (const el of document.querySelectorAll(".app *")) {
    if (![...el.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim())) continue;
    const r = el.getBoundingClientRect(); if (!r.width || !r.height) continue;
    const cs = getComputedStyle(el); if (cs.visibility === "hidden" || +cs.opacity < .5) continue;
    if (el.closest("[disabled]")) continue;
    const bg = bgOf(el); if (!bg) continue;
    const fg = parse(cs.color); const a = lum(fg), b = lum(bg); const cr = (Math.max(a,b)+.05)/(Math.min(a,b)+.05);
    if (cr < 4.5) out.push(`${cr.toFixed(2)} "${el.textContent.trim().slice(0,40)}" ${cs.color} on rgb(${bg.slice(0,3)})`);
  }
  return out;
}
