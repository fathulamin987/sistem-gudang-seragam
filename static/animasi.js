/* SeragamKu - efek animasi: hitung naik angka, jeda baris tabel, tilt kartu, bersihkan splash. */
(function () {
  "use strict";
  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* 1. Angka berhitung naik (format Indonesia: 1.520 dan 33,3%) */
  function countUp(el, delay) {
    var node = null;
    for (var i = 0; i < el.childNodes.length; i++) {
      var n = el.childNodes[i];
      if (n.nodeType === 3 && /\d/.test(n.nodeValue)) { node = n; break; }
    }
    if (!node) return;
    var original = node.nodeValue;
    var m = original.trim().match(/^([\d.]+)(?:,(\d+))?(%?)$/);
    if (!m) return;
    var dec = m[2] ? m[2].length : 0;
    var target = parseFloat(m[1].replace(/\./g, "") + (m[2] ? "." + m[2] : ""));
    var fmt = new Intl.NumberFormat("id-ID", { minimumFractionDigits: dec, maximumFractionDigits: dec });
    var lead = original.match(/^\s*/)[0], tail = original.match(/\s*$/)[0];
    var dur = 1400, t0 = null;
    node.nodeValue = lead + fmt.format(0) + m[3] + tail;
    function step(ts) {
      if (t0 === null) t0 = ts;
      var k = Math.min((ts - t0) / dur, 1), e = 1 - Math.pow(1 - k, 3);
      node.nodeValue = k < 1 ? lead + fmt.format(target * e) + m[3] + tail : original;
      if (k < 1) requestAnimationFrame(step);
    }
    setTimeout(function () { requestAnimationFrame(step); }, delay);
  }

  function init() {
    if (!reduce) {
      var els = document.querySelectorAll(".stat strong.num, .donut .hole, [data-count]");
      els.forEach(function (el, i) { countUp(el, 350 + i * 60); });

      /* 2. Baris tabel muncul berurutan */
      document.querySelectorAll("tbody tr").forEach(function (tr, i) {
        tr.style.animationDelay = (0.3 + Math.min(i, 14) * 0.045) + "s";
      });

      /* 3. Tilt 3D halus pada kartu statistik (hanya mouse) */
      if (window.matchMedia("(hover: hover)").matches) {
        document.querySelectorAll(".stat").forEach(function (card) {
          card.addEventListener("mousemove", function (e) {
            var r = card.getBoundingClientRect();
            var x = (e.clientX - r.left) / r.width - 0.5, y = (e.clientY - r.top) / r.height - 0.5;
            card.style.setProperty("--ry", (x * 8).toFixed(2) + "deg");
            card.style.setProperty("--rx", (-y * 8).toFixed(2) + "deg");
          });
          card.addEventListener("mouseleave", function () {
            card.style.setProperty("--rx", "0deg");
            card.style.setProperty("--ry", "0deg");
          });
        });
      }
    }

    /* 4. Bersihkan splash setelah selesai */
    var s = document.querySelector(".splash");
    if (s) setTimeout(function () { s.remove(); document.documentElement.classList.remove("splash-on"); }, 2700);
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();