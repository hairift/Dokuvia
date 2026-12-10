/**
 * Perilaku antarmuka Dokuvia.
 *
 * Berkas ini menangani hal-hal kecil yang dipakai berulang di banyak halaman:
 * penggambaran ikon Lucide, penampil sandi, area jatuh berkas, penyalinan teks,
 * dan pembaruan tema. Seluruh fungsi dibuat defensif agar tidak menimbulkan
 * galat ketika elemen terkait tidak ada pada halaman tertentu.
 */
(function () {
  "use strict";

  /* ---------------------------------------------------------------------
     Ikon Lucide
     --------------------------------------------------------------------- */

  function gambarIkon(akar) {
    if (typeof window.lucide === "undefined" || typeof window.lucide.createIcons !== "function") {
      return;
    }
    try {
      window.lucide.createIcons({
        attrs: { "stroke-width": 1.75 },
        nameAttr: "data-lucide",
        root: akar || document,
      });
    } catch (galat) {
      /* Ikon bersifat hiasan sehingga kegagalan tidak boleh menghentikan halaman. */
    }
  }

  window.gambarIkon = gambarIkon;

  /* ---------------------------------------------------------------------
     Penampil sandi
     --------------------------------------------------------------------- */

  var IKON_LIHAT =
    '<svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M2.062 12.348a1 1 0 0 1 0-.696 10.75 10.75 0 0 1 19.876 0 1 1 0 0 1 0 .696 10.75 10.75 0 0 1-19.876 0"/><circle cx="12" cy="12" r="3"/></svg>';
  var IKON_SEMBUNYI =
    '<svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M10.733 5.076a10.744 10.744 0 0 1 11.205 6.575 1 1 0 0 1 0 .696 10.747 10.747 0 0 1-1.444 2.49"/><path d="M14.084 14.158a3 3 0 0 1-4.242-4.242"/><path d="M17.479 17.499a10.75 10.75 0 0 1-15.417-5.151 1 1 0 0 1 0-.696 10.75 10.75 0 0 1 4.446-5.143"/><path d="m2 2 20 20"/></svg>';

  function pasangPenampilSandi(akar) {
    var tombol = (akar || document).querySelectorAll("[data-lihat-sandi]");

    Array.prototype.forEach.call(tombol, function (kendali) {
      if (kendali.dataset.terpasang === "1") {
        return;
      }
      kendali.dataset.terpasang = "1";

      var sasaran = kendali.getAttribute("data-lihat-sandi");
      var isian = sasaran
        ? document.getElementById(sasaran)
        : kendali.parentElement.querySelector("input");

      if (!isian) {
        return;
      }

      kendali.innerHTML = IKON_LIHAT;
      kendali.setAttribute("aria-label", "Tampilkan sandi");
      kendali.setAttribute("aria-pressed", "false");
      kendali.setAttribute("type", "button");

      kendali.addEventListener("click", function (peristiwa) {
        peristiwa.preventDefault();

        var sedangTerlihat = isian.getAttribute("type") === "text";
        isian.setAttribute("type", sedangTerlihat ? "password" : "text");
        kendali.innerHTML = sedangTerlihat ? IKON_LIHAT : IKON_SEMBUNYI;
        kendali.setAttribute("aria-label", sedangTerlihat ? "Tampilkan sandi" : "Sembunyikan sandi");
        kendali.setAttribute("aria-pressed", sedangTerlihat ? "false" : "true");
        isian.focus({ preventScroll: true });

        var kursor = isian.value.length;
        try {
          isian.setSelectionRange(kursor, kursor);
        } catch (galat) {
          /* Sebagian jenis isian tidak mendukung pemilihan teks. */
        }
      });
    });
  }

  /* ---------------------------------------------------------------------
     Area jatuh berkas
     --------------------------------------------------------------------- */

  function formatUkuran(byte) {
    var satuan = ["B", "KB", "MB", "GB"];
    var nilai = Number(byte) || 0;
    var indeks = 0;
    while (nilai >= 1024 && indeks < satuan.length - 1) {
      nilai = nilai / 1024;
      indeks += 1;
    }
    if (indeks === 0) {
      return Math.round(nilai) + " B";
    }
    return nilai.toFixed(1).replace(".", ",") + " " + satuan[indeks];
  }

  function pasangAreaJatuh(akar) {
    var wadah = (akar || document).querySelectorAll("[data-jatuh]");

    Array.prototype.forEach.call(wadah, function (kotak) {
      if (kotak.dataset.terpasang === "1") {
        return;
      }
      kotak.dataset.terpasang = "1";

      var idIsian = kotak.getAttribute("data-jatuh");
      var isian = idIsian ? document.getElementById(idIsian) : kotak.querySelector("input[type=file]");
      if (!isian) {
        return;
      }

      var daftar = kotak.querySelector("[data-daftar-berkas]");
      var maksimal = parseInt(kotak.getAttribute("data-maksimal") || "1", 10);

      function perbaruiDaftar() {
        if (!daftar) {
          return;
        }

        var berkas = isian.files;
        if (!berkas || berkas.length === 0) {
          daftar.innerHTML = "";
          daftar.hidden = true;
          return;
        }

        var potongan = [];
        for (var i = 0; i < berkas.length; i += 1) {
          var nama = String(berkas[i].name)
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/"/g, "&quot;");
          potongan.push(
            '<li class="flex items-center justify-between gap-3 px-3 py-2 text-xs">' +
              '<span class="truncate font-medium text-teks">' +
              nama +
              "</span>" +
              '<span class="shrink-0 tabular-nums text-teks-redup">' +
              formatUkuran(berkas[i].size) +
              "</span>" +
              "</li>"
          );
        }

        daftar.innerHTML = potongan.join("");
        daftar.hidden = false;
      }

      isian.addEventListener("change", perbaruiDaftar);

      // Klik pada area jatuh membuka dialog pemilih berkas.
      kotak.addEventListener("click", function (peristiwa) {
        if (peristiwa.target === isian) {
          return;
        }
        if (peristiwa.target.closest("label")) {
          return;
        }
        isian.click();
      });

      kotak.setAttribute("role", "button");
      kotak.setAttribute("tabindex", "0");
      kotak.addEventListener("keydown", function (peristiwa) {
        if (peristiwa.key === "Enter" || peristiwa.key === " ") {
          peristiwa.preventDefault();
          isian.click();
        }
      });

      ["dragenter", "dragover"].forEach(function (nama) {
        kotak.addEventListener(nama, function (peristiwa) {
          peristiwa.preventDefault();
          peristiwa.stopPropagation();
          kotak.classList.add("jatuh-aktif");
        });
      });

      ["dragleave", "drop"].forEach(function (nama) {
        kotak.addEventListener(nama, function (peristiwa) {
          peristiwa.preventDefault();
          peristiwa.stopPropagation();
          kotak.classList.remove("jatuh-aktif");
        });
      });

      kotak.addEventListener("drop", function (peristiwa) {
        var berkas = peristiwa.dataTransfer && peristiwa.dataTransfer.files;
        if (!berkas || berkas.length === 0) {
          return;
        }

        if (maksimal <= 1) {
          isian.files = berkas;
        } else {
          var pengalih = new DataTransfer();
          var batas = Math.min(berkas.length, maksimal);
          for (var i = 0; i < batas; i += 1) {
            pengalih.items.add(berkas[i]);
          }
          isian.files = pengalih.files;
        }

        perbaruiDaftar();
        isian.dispatchEvent(new Event("change", { bubbles: true }));
      });
    });
  }

  /* ---------------------------------------------------------------------
     Penyalin teks
     --------------------------------------------------------------------- */

  function pasangPenyalin(akar) {
    var tombol = (akar || document).querySelectorAll("[data-salin]");

    Array.prototype.forEach.call(tombol, function (kendali) {
      if (kendali.dataset.terpasang === "1") {
        return;
      }
      kendali.dataset.terpasang = "1";

      kendali.addEventListener("click", function () {
        var teks = kendali.getAttribute("data-salin") || "";
        var asli = kendali.getAttribute("data-label-asli") || kendali.textContent;

        function selesai() {
          kendali.textContent = "Tersalin";
          window.setTimeout(function () {
            kendali.textContent = asli;
          }, 1600);
        }

        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(teks).then(selesai).catch(function () {
            /* Penyalinan ditolak; pengguna masih dapat menyalin secara manual. */
          });
          return;
        }

        var sementara = document.createElement("textarea");
        sementara.value = teks;
        sementara.setAttribute("readonly", "readonly");
        sementara.style.position = "fixed";
        sementara.style.opacity = "0";
        document.body.appendChild(sementara);
        sementara.select();
        try {
          document.execCommand("copy");
          selesai();
        } catch (galat) {
          /* Diabaikan. */
        }
        document.body.removeChild(sementara);
      });
    });
  }

  /* ---------------------------------------------------------------------
     Pemilih tema
     --------------------------------------------------------------------- */

  function pasangPemilihTema(akar) {
    var tombol = (akar || document).querySelectorAll("[data-pilih-tema]");

    Array.prototype.forEach.call(tombol, function (kendali) {
      if (kendali.dataset.terpasang === "1") {
        return;
      }
      kendali.dataset.terpasang = "1";

      kendali.addEventListener("click", function () {
        var nilai = kendali.getAttribute("data-pilih-tema");
        if (window.DokuviaTema) {
          window.DokuviaTema.simpan(nilai);
        }

        var kelompok = kendali.closest("[data-kelompok-tema]");
        if (kelompok) {
          Array.prototype.forEach.call(
            kelompok.querySelectorAll("[data-pilih-tema]"),
            function (butir) {
              var aktif = butir === kendali;
              butir.setAttribute("aria-pressed", aktif ? "true" : "false");
              butir.classList.toggle("tab-aktif", aktif);
            }
          );
        }

        var isian = document.getElementById("id_tema");
        if (isian) {
          isian.value = nilai;
        }

        var formulir = kendali.closest("form[data-kirim-tema]");
        if (formulir && typeof formulir.requestSubmit === "function") {
          formulir.requestSubmit();
        }
      });
    });
  }

  /* ---------------------------------------------------------------------
     Hitungan waktu surut
     --------------------------------------------------------------------- */

  function pasangHitungMundur(akar) {
    var elemen = (akar || document).querySelectorAll("[data-hitung-mundur]");

    Array.prototype.forEach.call(elemen, function (kendali) {
      if (kendali.dataset.terpasang === "1") {
        return;
      }
      kendali.dataset.terpasang = "1";

      var sisa = parseInt(kendali.getAttribute("data-hitung-mundur") || "0", 10);
      if (!sisa || sisa <= 0) {
        return;
      }

      function tampilkan() {
        if (sisa <= 0) {
          kendali.textContent = "Sudah berakhir";
          return;
        }

        var jam = Math.floor(sisa / 3600);
        var menit = Math.floor((sisa % 3600) / 60);
        var detik = sisa % 60;

        if (jam >= 24) {
          var hari = Math.floor(jam / 24);
          kendali.textContent = hari + " hari " + (jam % 24) + " jam";
        } else if (jam > 0) {
          kendali.textContent = jam + " jam " + menit + " menit";
        } else {
          kendali.textContent =
            menit + " menit " + String(detik).padStart(2, "0") + " detik";
        }

        sisa -= 1;
      }

      tampilkan();
      window.setInterval(tampilkan, 1000);
    });
  }

  /* ---------------------------------------------------------------------
     Penanda muat pada formulir
     --------------------------------------------------------------------- */

  function pasangPenandaKirim(akar) {
    var formulir = (akar || document).querySelectorAll("form[data-sekali-kirim]");

    Array.prototype.forEach.call(formulir, function (bentuk) {
      if (bentuk.dataset.terpasang === "1") {
        return;
      }
      bentuk.dataset.terpasang = "1";

      bentuk.addEventListener("submit", function () {
        var tombol = bentuk.querySelector("[data-tombol-kirim]");
        if (!tombol) {
          return;
        }
        window.setTimeout(function () {
          tombol.setAttribute("aria-disabled", "true");
          tombol.disabled = true;
          var teks = tombol.querySelector("[data-teks-tombol]");
          if (teks) {
            teks.textContent = tombol.getAttribute("data-teks-proses") || "Memproses";
          }
        }, 10);
      });
    });
  }

  /* ---------------------------------------------------------------------
     Inisialisasi
     --------------------------------------------------------------------- */

  function pasangSemua(akar) {
    pasangPenampilSandi(akar);
    pasangAreaJatuh(akar);
    pasangPenyalin(akar);
    pasangPemilihTema(akar);
    pasangHitungMundur(akar);
    pasangPenandaKirim(akar);
    gambarIkon(akar);
  }

  document.addEventListener("DOMContentLoaded", function () {
    pasangSemua(document);
  });

  document.addEventListener("htmx:afterSwap", function (peristiwa) {
    pasangSemua(peristiwa.target || document);
  });

  document.addEventListener("htmx:afterSettle", function (peristiwa) {
    gambarIkon(peristiwa.target || document);
  });

  window.DokuviaAntarmuka = { pasangSemua: pasangSemua, gambarIkon: gambarIkon };
})();
