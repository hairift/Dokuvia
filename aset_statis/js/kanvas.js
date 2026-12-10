/**
 * Kanvas goresan untuk alat gambar bebas.
 *
 * Goresan disimpan sebagai daftar garis dengan koordinat ternormalisasi
 * antara 0 dan 1, sehingga hasilnya tetap sebanding berapa pun ukuran
 * kanvas pada layar pengguna.
 */
(function () {
  "use strict";

  function mulai() {
    var kanvas = document.getElementById("kanvas-gores");
    if (!kanvas) {
      return;
    }

    var isian = document.getElementById("id_coretan");
    var status = document.getElementById("kanvas-status");
    var tombolHapus = document.getElementById("kanvas-hapus");
    var konteks = kanvas.getContext("2d");

    var garis = [];
    var sedangMenggambar = false;
    var garisAktif = null;
    var skala = window.devicePixelRatio || 1;

    function ukuranLayar() {
      var kotak = kanvas.getBoundingClientRect();
      kanvas.width = Math.max(1, Math.round(kotak.width * skala));
      kanvas.height = Math.max(1, Math.round(kotak.height * skala));
      konteks.setTransform(skala, 0, 0, skala, 0, 0);
      lukisUlang();
    }

    function lukisUlang() {
      var kotak = kanvas.getBoundingClientRect();
      konteks.clearRect(0, 0, kotak.width, kotak.height);

      konteks.strokeStyle = "#1d4ed8";
      konteks.lineWidth = 2;
      konteks.lineCap = "round";
      konteks.lineJoin = "round";

      garis.forEach(function (satu) {
        if (satu.length < 2) {
          return;
        }
        konteks.beginPath();
        satu.forEach(function (titik, urutan) {
          var x = titik.x * kotak.width;
          var y = titik.y * kotak.height;
          if (urutan === 0) {
            konteks.moveTo(x, y);
          } else {
            konteks.lineTo(x, y);
          }
        });
        konteks.stroke();
      });
    }

    function koordinat(peristiwa) {
      var kotak = kanvas.getBoundingClientRect();
      return {
        x: Math.min(1, Math.max(0, (peristiwa.clientX - kotak.left) / kotak.width)),
        y: Math.min(1, Math.max(0, (peristiwa.clientY - kotak.top) / kotak.height)),
      };
    }

    function perbarui() {
      if (isian) {
        isian.value = JSON.stringify({ garis: garis });
      }
      if (status) {
        var jumlahTitik = garis.reduce(function (total, satu) {
          return total + satu.length;
        }, 0);
        status.textContent =
          garis.length === 0
            ? "Belum ada goresan"
            : garis.length + " goresan, " + jumlahTitik + " titik";
      }
    }

    function mulaiGores(peristiwa) {
      peristiwa.preventDefault();
      sedangMenggambar = true;
      garisAktif = [koordinat(peristiwa)];
      garis.push(garisAktif);
      if (kanvas.setPointerCapture && peristiwa.pointerId !== undefined) {
        try {
          kanvas.setPointerCapture(peristiwa.pointerId);
        } catch (galat) {
          /* Penangkapan penunjuk tidak selalu tersedia. */
        }
      }
    }

    function lanjutGores(peristiwa) {
      if (!sedangMenggambar || !garisAktif) {
        return;
      }
      peristiwa.preventDefault();
      garisAktif.push(koordinat(peristiwa));
      lukisUlang();
    }

    function hentikanGores() {
      if (!sedangMenggambar) {
        return;
      }
      sedangMenggambar = false;
      garisAktif = null;
      perbarui();
    }

    kanvas.addEventListener("pointerdown", mulaiGores);
    kanvas.addEventListener("pointermove", lanjutGores);
    kanvas.addEventListener("pointerup", hentikanGores);
    kanvas.addEventListener("pointercancel", hentikanGores);
    kanvas.addEventListener("pointerleave", hentikanGores);

    if (tombolHapus) {
      tombolHapus.addEventListener("click", function () {
        garis = [];
        garisAktif = null;
        sedangMenggambar = false;
        lukisUlang();
        perbarui();
      });
    }

    var penunda = null;
    window.addEventListener("resize", function () {
      window.clearTimeout(penunda);
      penunda = window.setTimeout(ukuranLayar, 160);
    });

    ukuranLayar();
    perbarui();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", mulai);
  } else {
    mulai();
  }
})();
