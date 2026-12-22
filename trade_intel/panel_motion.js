  function preparePanel(panel) {
    const content = panel.querySelector(".bp-content");
    const frame = svgEl("svg", {class:"bp-layer", "aria-hidden":true});
    const border = svgEl("rect", {
      width:"100%", height:"100%", rx:11, pathLength:1,
      fill:"none", stroke:"#2e6fff", "stroke-width":1.4, "stroke-dasharray":1
    });
    frame.append(border);
    panel.append(frame);
    const counters = [];
    for (const node of panel.querySelectorAll("[data-count]")) {
      const target = node.dataset.count;
      // Codes, names and denominators are identifiers, not measurements.
      if (!/[0-9]/.test(target) || /[a-z]-\d/i.test(target) ||
          node.hasAttribute("data-identifier")) continue;
      const value = document.createElement("span");
      node.replaceChildren(value);
      node.classList.add("bp-counting");
      counters.push({node, target, value});
    }
    const bars = panel.querySelectorAll("[data-plot-bar],.bp-funnel-ramp");
    const chartWrap = panel.querySelector(".bp-chart-wrap");
    const chartH = Number(chartWrap?.dataset.chartH) || 162;
    const area = panel.querySelector("[data-area]");
    const curves = Array.from(panel.querySelectorAll("[data-curve]"), line => {
      const pts = JSON.parse(line.dataset.pts), flat = JSON.parse(line.dataset.flatPts);
      const dots = pts.map((point,i) => point && chartWrap?.querySelector(
        `.bp-vertex[data-series="${line.dataset.curve}"][data-index="${i}"]`
      ));
      return {line, pts, flat, dots};
    });
    return p => {
      const done = p === 1;
      border.style.strokeDashoffset = 1 - Math.min(1, p * 2.2);
      frame.style.opacity = 1 - p ** 3;
      content.style.opacity = done ? "" : Math.min(1, 0.55 + p * 3);
      panel.style.setProperty("--sketch", 1 - p);
      for (const {node, target, value} of counters) {
        if (done) {
          node.classList.remove("bp-counting");
          node.textContent = target;
        } else {
          value.textContent = target.replace(/\d[\d,]*(?:\.\d+)?/, n => {
            const decimals = n.split(".")[1]?.length || 0;
            const amount = Number(n.replaceAll(",", "")) * p;
            return n.includes(",") ? amount.toLocaleString("en-US", {
              minimumFractionDigits:decimals, maximumFractionDigits:decimals
            }) : amount.toFixed(decimals);
          });
        }
      }
      for (const bar of bars) {
        bar.style.transform = done ? "" : bar.hasAttribute("data-grow") ?
          "scaleX(" + p + ")" : "scaleY(" + p + ")";
      }
      for (const {line, pts, flat, dots} of curves) {
        const points = pts.map((pt,i) => {
          if (!pt) return null;
          const y = flat[i].y + (pt.y - flat[i].y) * p;
          if (dots[i]) {
            dots[i].style.top = (done ? (pt.y / chartH) * 100 : (y / chartH) * 100).toFixed(3) + "%";
          }
          return {x:pt.x, y};
        });
        line.setAttribute("d", done ? line.dataset.real : buildSmoothPath(points));
        if (line.dataset.curve === "primary" && area) {
          area.setAttribute("d", done ? area.dataset.realArea : buildSmoothPath(points, chartH));
          area.style.opacity = done ? "" : p;
        }
      }
      if (chartWrap) {
        chartWrap.style.clipPath = done ? "" : "inset(-10px calc(" + (100 - p * 100) + "% - " + (10*p) + "px) -10px -65px)";
      }
      if (done) {
        panel.style.removeProperty("--sketch");
        frame.remove();
      }
    };
  }
  const motion = viewportMotion(preparePanel, 900, mountPlot);
  let tempo = preferredSpeed();
  function armScrollReveal() {
    motion.complete();
    motion.setSpeed(tempo);
    root.querySelectorAll(".bp-panel").forEach(motion.add);
  }
