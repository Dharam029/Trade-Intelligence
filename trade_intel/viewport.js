/* Shared by both Streamlit components. Only visible jobs consume frames. */
function preferredSpeed() {
  try { return sessionStorage.getItem("trade-speed") === "1" ? 1 : 0.7; }
  catch { return 0.7; }
}
function viewportMotion(prepare, duration, mount = () => {}) {
  const jobs = new Map(), active = new Set();
  const reduce = matchMedia("(prefers-reduced-motion: reduce)");
  let frame = 0, speed = preferredSpeed(), disposed = false;
  const schedule = () => {
    if (!frame && active.size && !document.hidden && !disposed)
      frame = requestAnimationFrame(tick);
  };
  const finish = el => {
    observer?.unobserve(el);
    active.delete(el);
    jobs.get(el)?.paint?.(1);
    jobs.delete(el);
    el.dataset.bpState = "done";
  };
  function tick(now) {
    frame = 0;
    for (const el of active) {
      if (!el.isConnected) { finish(el); continue; }
      const job = jobs.get(el);
      // Do not charge background time or a long main-thread stall to the reveal.
      if (job.last !== null) job.elapsed += Math.min(64, now - job.last) * speed;
      job.last = now;
      const t = Math.min(1, job.elapsed / duration);
      if (t === 1) finish(el);
      else job.paint(t * t * (3 - 2 * t));
    }
    schedule();
  }
  const observer = typeof IntersectionObserver === "undefined" ? null :
    new IntersectionObserver(entries => {
      if (disposed) return;
      for (const entry of entries) {
        const el = entry.target, job = jobs.get(el);
        if (!job) continue;
        // Begin at first visible pixels. Wait for a real intersection, not edge contact.
        const visible = entry.isIntersecting && entry.intersectionRect.width > 0 &&
          entry.intersectionRect.height > 0;
        if (!visible) {
          job.last = null;
          active.delete(el);
          if (job.paint) el.dataset.bpState = "paused";
        } else if (!active.has(el)) {
          if (!job.paint) {
            mount(el);
            job.paint = prepare(el);
            job.paint(0);
          }
          el.dataset.bpState = "drafting";
          active.add(el);
        }
      }
      schedule();
    }, {threshold: [0, 0.00001]});
  function add(el) {
    if (jobs.has(el) || disposed) return;
    if (!observer || reduce.matches || el.matches(":focus-within")) {
      mount(el);
      return finish(el);
    }
    el.dataset.bpState = "pending";
    jobs.set(el, {elapsed:0, last:null});
    observer.observe(el);
  }
  const visibility = () => {
    for (const el of active) jobs.get(el).last = null;
    if (document.hidden) { cancelAnimationFrame(frame); frame = 0; }
    else schedule();
  };
  const complete = () => { for (const el of jobs.keys()) finish(el); };
  const revealAll = () => {
    for (const [el, job] of jobs) if (!job.paint) mount(el);
    complete();
  };
  const focus = () => {
    for (const el of jobs.keys()) if (el.matches(":focus-within")) {
      if (!jobs.get(el).paint) mount(el);
      finish(el);
    }
  };
  document.addEventListener("visibilitychange", visibility);
  document.addEventListener("focusin", focus);
  window.addEventListener("beforeprint", revealAll);
  reduce.addEventListener("change", revealAll);
  return {
    add, finish, complete,
    setSpeed(value) { speed = value; },
    dispose() {
      disposed = true;
      cancelAnimationFrame(frame);
      observer?.disconnect();
      complete();
      document.removeEventListener("visibilitychange", visibility);
      document.removeEventListener("focusin", focus);
      window.removeEventListener("beforeprint", revealAll);
      reduce.removeEventListener("change", revealAll);
    }
  };
}
