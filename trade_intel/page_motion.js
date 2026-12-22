  const scope = parentElement.closest?.(".st-key-trade_body") ||
    document.querySelector(".st-key-trade_body");
  if (!scope) return;
  const selector = '[data-testid="stElementContainer"]';
  const visual = 'canvas, [data-testid*="Chart"], .ati-link, .ati-share';
  const tracked = new Set();
  const motion = viewportMotion(el => p => {
    if (p === 1) {
      el.style.removeProperty("--bp-progress");
      el.style.removeProperty("--bp-inset");
    } else {
      el.style.setProperty("--bp-progress", p);
      // Open quickly at the leading edge, then ease into the final points.
      el.style.setProperty("--bp-inset", (100 * (1 - Math.sqrt(p)) ** 2) + "%");
    }
  }, 340);
  const scan = () => {
    for (const el of tracked) {
      if (!scope.contains(el)) {
        motion.finish(el);
        tracked.delete(el);
      }
    }
    for (const el of scope.querySelectorAll(selector)) {
      if (tracked.has(el) || !el.firstElementChild ||
          el.matches('[class*="st-key-bp_"],.st-key-ati_page_scroll_bp') ||
          el.querySelector("style, st-custom-component-v2, [data-testid*='CustomComponent'], [data-testid*='BidiComponent']") ||
          el.contains(parentElement) || el.querySelector(selector)) continue;
      if (el.querySelector('[data-testid="stDataFrame"], [data-testid="stDataEditor"]') || !el.querySelector(visual)) continue;
      tracked.add(el);
      motion.add(el);
    }
  };
  // Batch Streamlit's incremental DOM updates into one scan per frame.
  let scanFrame = 0;
  const mutations = new MutationObserver(records => {
    if (scanFrame) return;
    if (records.some(r => [...r.addedNodes, ...r.removedNodes].some(n =>
      n.nodeType === 1 && (n.matches(visual) || n.querySelector(visual))))) {
      scanFrame = requestAnimationFrame(() => { scanFrame = 0; scan(); });
    }
  });
  mutations.observe(scope, {childList:true, subtree:true});
  scan();
  const replay = event => {
    motion.complete();
    motion.setSpeed(event.detail === 1 ? 1 : 0.7);
    tracked.forEach(motion.add);
  };
  const setSpeed = event => motion.setSpeed(event.detail === 1 ? 1 : 0.7);
  scope.addEventListener("trade-speed", setSpeed);
  scope.addEventListener("trade-replay", replay);
  return () => {
    scope.removeEventListener("trade-speed", setSpeed);
    scope.removeEventListener("trade-replay", replay);
    mutations.disconnect();
    if (scanFrame) cancelAnimationFrame(scanFrame);
    motion.dispose();
    for (const el of tracked) delete el.dataset.bpState;
  };
