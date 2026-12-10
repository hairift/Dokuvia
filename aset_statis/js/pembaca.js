/**
 * Pembaca PDF Dokuvia.
 *
 * Menangani perbesaran halaman, pencarian teks di seluruh dokumen, dan
 * pemuatan informasi teknis dokumen. Seluruh data diambil dari endpoint
 * yang sama yang sudah memeriksa hak akses berkas.
 */
(function () {
  "use strict";

  function mulai() {
    var akar = document.getElementById("pembaca");
    if (!akar) {
      return;
    }

    var dasar = akar.getAttribute("data-dasar") || "";
    var wadah = document.getElementById("wadah-halaman");
    var labelZoom = document.getElementById("label-zoom");
    var isianCari = document.getElementById("cari-teks");
    var hasilCari = document.getElementById("hasil-cari");
    var daftarHasil = document.getElementById("daftar-hasil");
    var infoDokumen = document.getElementById("info-dokumen");

    /* ---------------------------------------------------------------
       Perbesaran halaman
       --------------------------------------------------------------- */

    var tingkat = 100;
    var BATAS_BAWAH = 50;
    var BATAS_ATAS = 250;

    function terapkanZoom() {
      if (!wadah) {
        return;
      }
      var gambar = wadah.querySelectorAll(".halaman-gambar");
      Array.prototype.forEach.call(gambar, function (satu) {
        satu.style.width = tingkat + "%";
      });
      if (labelZoom) {
        labelZoom.textContent = tingkat + "%";
      }
    }

    var tombolPerbesar = document.getElementById("perbesar");
    var tombolPerkecil = document.getElementById("perkecil");

    if (tombolPerbesar) {
      tombolPerbesar.addEventListener("click", function () {
        tingkat = Math.min(BATAS_ATAS, tingkat + 25);
        terapkanZoom();
      });
    }

    if (tombolPerkecil) {
      tombolPerkecil.addEventListener("click", function () {
        tingkat = Math.max(BATAS_BAWAH, tingkat - 25);
        terapkanZoom();
      });
    }

    terapkanZoom();

    /* ---------------------------------------------------------------
       Pencarian teks
       --------------------------------------------------------------- */

    var teksHalaman = null;
    var sedangMemuat = false;

    function muatTeks() {
      if (teksHalaman || sedangMemuat) {
        return Promise.resolve(teksHalaman);
      }

      sedangMemuat = true;
      return fetch(dasar + "teks.json", { credentials: "same-origin" })
        .then(function (balasan) {
          if (!balasan.ok) {
            throw new Error("gagal");
          }
          return balasan.json();
        })
        .then(function (data) {
          teksHalaman = (data && data.halaman) || [];
          sedangMemuat = false;
          return teksHalaman;
        })
        .catch(function () {
          teksHalaman = [];
          sedangMemuat = false;
          return teksHalaman;
        });
    }

    function sorot(teks, kata) {
      if (!kata) {
        return teks;
      }
      var aman = kata.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
      var pola = new RegExp("(" + aman + ")", "gi");
      return teks.replace(pola, '<mark class="rounded bg-[var(--peringatan-lembut)] px-0.5 text-[var(--peringatan)]">$1</mark>');
    }

    function tampilkanHasil(kata) {
      if (!daftarHasil) {
        return;
      }

      if (!kata || kata.length < 2) {
        hasilCari.textContent = "";
        daftarHasil.innerHTML =
          '<p class="text-[0.6875rem] leading-relaxed text-teks-lemah">Ketik kata kunci pada kotak pencarian untuk menemukan halaman yang memuatnya.</p>';
        return;
      }

      hasilCari.textContent = "Mencari...";

      muatTeks().then(function (daftar) {
        var cocok = [];

        daftar.forEach(function (halaman) {
          var teks = String(halaman.teks || "");
          var posisi = teks.toLowerCase().indexOf(kata.toLowerCase());
          if (posisi !== -1) {
            cocok.push({
              nomor: halaman.nomor,
              cuplikan: teks.slice(Math.max(0, posisi - 45), posisi + 90),
            });
          }
        });

        hasilCari.textContent = cocok.length + " halaman";

        if (cocok.length === 0) {
          daftarHasil.innerHTML =
            '<p class="text-[0.6875rem] leading-relaxed text-teks-lemah">Kata kunci tidak ditemukan pada teks dokumen. Dokumen hasil pindaian mungkin memerlukan OCR.</p>';
          return;
        }

        daftarHasil.innerHTML = cocok
          .map(function (butir) {
            return (
              '<a href="#halaman-' +
              butir.nomor +
              '" data-lompat="' +
              butir.nomor +
              '" class="block rounded-md border border-garis px-2.5 py-2 transition-colors hover:border-garis-kuat hover:bg-permukaan-redup">' +
              '<span class="text-[0.625rem] font-semibold text-aksen-kuat">Halaman ' +
              butir.nomor +
              "</span>" +
              '<span class="mt-0.5 block text-[0.6875rem] leading-snug text-teks-redup">...' +
              sorot(
                butir.cuplikan.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;"),
                kata
              ) +
              "...</span></a>"
            );
          })
          .join("");
      });
    }

    var penunda = null;
    if (isianCari) {
      isianCari.addEventListener("input", function () {
        var kata = isianCari.value.trim();
        window.clearTimeout(penunda);
        penunda = window.setTimeout(function () {
          tampilkanHasil(kata);
        }, 220);
      });
    }

    if (daftarHasil) {
      daftarHasil.addEventListener("click", function (peristiwa) {
        var tautan = peristiwa.target.closest("[data-lompat]");
        if (!tautan) {
          return;
        }
        peristiwa.preventDefault();
        var sasaran = document.getElementById("halaman-" + tautan.getAttribute("data-lompat"));
        if (sasaran) {
          sasaran.scrollIntoView({ behavior: "smooth", block: "start" });
          sasaran.classList.add("ring-2", "ring-[var(--aksen)]");
          window.setTimeout(function () {
            sasaran.classList.remove("ring-2", "ring-[var(--aksen)]");
          }, 1600);
        }
      });
    }

    /* ---------------------------------------------------------------
       Informasi dokumen
       --------------------------------------------------------------- */

    if (infoDokumen) {
      fetch(dasar + "info.json", { credentials: "same-origin" })
        .then(function (balasan) {
          return balasan.ok ? balasan.json() : null;
        })
        .then(function (data) {
          if (!data) {
            return;
          }
          var baris = [
            ["Orientasi", data.orientasi === "lanskap" ? "Lanskap" : "Potret"],
            ["Ukuran halaman", Math.round(data.lebar_poin) + " x " + Math.round(data.tinggi_poin) + " pt"],
            ["Terenkripsi", data.terenkripsi ? "Ya" : "Tidak"],
          ];

          if (data.metadata && data.metadata.judul) {
            baris.push(["Judul", data.metadata.judul]);
          }
          if (data.metadata && data.metadata.penulis) {
            baris.push(["Penulis", data.metadata.penulis]);
          }

          var tambahan = baris
            .map(function (pasangan) {
              return (
                '<div class="flex items-start justify-between gap-3">' +
                '<dt class="text-teks-redup">' +
                pasangan[0] +
                "</dt>" +
                '<dd class="max-w-[60%] truncate text-right font-medium text-teks" title="' +
                String(pasangan[1]).replace(/"/g, "&quot;") +
                '">' +
                String(pasangan[1]).replace(/</g, "&lt;") +
                "</dd></div>"
              );
            })
            .join("");

          var pembungkus = infoDokumen.querySelector("div:last-child");
          if (pembungkus) {
            pembungkus.outerHTML = tambahan;
          } else {
            infoDokumen.insertAdjacentHTML("beforeend", tambahan);
          }
        })
        .catch(function () {
          /* Informasi tambahan bersifat pelengkap. */
        });
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", mulai);
  } else {
    mulai();
  }
})();
