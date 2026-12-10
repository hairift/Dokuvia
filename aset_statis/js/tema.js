/**
 * Penerapan tema awal.
 *
 * Berkas ini dimuat secara sinkron pada bagian head agar tema yang dipilih
 * pengguna sudah berlaku sebelum halaman dilukis. Tanpa langkah ini, halaman
 * akan berkedip terang sesaat ketika pengguna memakai tema gelap.
 */
(function () {
  "use strict";

  var KUNCI = "dokuvia-tema";
  var tersimpan = null;

  try {
    tersimpan = window.localStorage.getItem(KUNCI);
  } catch (galat) {
    tersimpan = null;
  }

  var tema = tersimpan || document.documentElement.getAttribute("data-tema") || "sistem";

  if (tema !== "terang" && tema !== "gelap" && tema !== "sistem") {
    tema = "sistem";
  }

  document.documentElement.setAttribute("data-tema", tema);
  document.documentElement.style.colorScheme = tema === "sistem" ? "light dark" : tema;

  window.DokuviaTema = {
    kunci: KUNCI,
    ambil: function () {
      return document.documentElement.getAttribute("data-tema") || "sistem";
    },
    simpan: function (nilai) {
      if (nilai !== "terang" && nilai !== "gelap" && nilai !== "sistem") {
        nilai = "sistem";
      }
      document.documentElement.setAttribute("data-tema", nilai);
      document.documentElement.style.colorScheme = nilai === "sistem" ? "light dark" : nilai;
      try {
        window.localStorage.setItem(KUNCI, nilai);
      } catch (galat) {
        /* Penyimpanan lokal dapat ditolak oleh peramban. Tema tetap berlaku. */
      }
    },
  };
})();
