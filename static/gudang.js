/* SeragamKu - tanggal di header, tombol cetak, dan pratinjau transaksi barang masuk/keluar. */
(function () {
  "use strict";
  var fmt = new Intl.NumberFormat("id-ID");

  function init() {
    /* Tanggal hari ini, format Indonesia */
    var t = document.querySelector("[data-tanggal]");
    if (t) t.textContent = new Date().toLocaleDateString("id-ID", { weekday: "long", day: "numeric", month: "long", year: "numeric" });

    /* Tombol cetak laporan */
    document.querySelectorAll("[data-print]").forEach(function (b) { b.addEventListener("click", function () { window.print(); }); });

    /* Pratinjau transaksi */
    var root = document.getElementById("mutasi");
    if (!root) return;
    var masuk = root.dataset.jenis === "masuk";
    var kap = JSON.parse(root.dataset.kap), stok = JSON.parse(root.dataset.stok);
    var $ = function (id) { return document.getElementById(id); };
    var fG = $("f-gudang"), fS = $("f-seragam"), fJ = $("f-jumlah"), btn = $("f-submit"), live = $("live");

    function update() {
      var g = kap[fG.value] || { maks: 0, terisi: 0 };
      var opt = fS.options[fS.selectedIndex];
      var ada = (stok[fG.value] || {})[fS.value] || 0;
      var n = parseInt(fJ.value, 10); if (isNaN(n) || n < 0) n = 0;
      var stokBaru = masuk ? ada + n : ada - n;
      var isiBaru = masuk ? g.terisi + n : g.terisi - n;
      var msg = "", bad = false;

      if (n <= 0) { msg = "Isi jumlah lebih dari 0."; bad = true; }
      else if (masuk && isiBaru > g.maks) { msg = "Melebihi kapasitas: kelebihan " + fmt.format(isiBaru - g.maks) + " pcs."; bad = true; }
      else if (!masuk && stokBaru < 0) { msg = "Stok tidak cukup: kurang " + fmt.format(-stokBaru) + " pcs."; bad = true; }
      else msg = masuk ? "Aman, muat di gudang ini." : "Aman, stok mencukupi.";

      $("live-tile").setAttribute("style", opt.dataset.style || "");
      $("live-nama").textContent = opt.textContent;
      $("live-stok").textContent = fmt.format(ada);
      $("live-stok-baru").textContent = fmt.format(Math.max(stokBaru, 0));
      $("live-isi").textContent = fmt.format(g.terisi);
      $("live-isi-baru").textContent = fmt.format(Math.max(isiBaru, 0));
      $("live-maks").textContent = fmt.format(g.maks);
      var p = g.maks ? Math.min(Math.max(isiBaru, 0) / g.maks * 100, 100) : 0;
      var bar = $("live-bar");
      bar.style.width = p + "%";
      bar.className = "fill " + (p >= 80 ? "hot" : p >= 60 ? "mid" : "");
      $("live-msg").textContent = msg;
      live.className = "live " + (bad ? "bad" : "ok");
      btn.disabled = bad;
    }
    [fG, fS, fJ].forEach(function (el) { el.addEventListener("input", update); el.addEventListener("change", update); });
    update();
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
