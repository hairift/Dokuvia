/**
 * Komponen Alpine.js untuk Dokuvia.
 *
 * Proyek ini memakai versi CSP dari Alpine sehingga seluruh ekspresi pada
 * atribut direktif harus berupa nama properti atau nama metode yang sudah
 * terdaftar. Pendekatan ini menjaga kebijakan keamanan konten tetap ketat
 * tanpa memerlukan 'unsafe-eval'.
 */
(function () {
  "use strict";

  function buatKomponenMenu() {
    return {
      buka: false,
      alihkan: function () {
        this.buka = !this.buka;
      },
      tutup: function () {
        this.buka = false;
      },
    };
  }

  function daftarKomponen() {
    if (typeof window.Alpine === "undefined" || typeof window.Alpine.data !== "function") {
      return;
    }

    window.Alpine.data("menu", buatKomponenMenu);
    window.Alpine.data("menuSeluler", buatKomponenMenu);

    window.Alpine.data("pesan", function () {
      return {
        tampil: true,
        tutup: function () {
          this.tampil = false;
        },
      };
    });
  }

  document.addEventListener("alpine:init", daftarKomponen);
})();
