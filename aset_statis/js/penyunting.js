/**
 * Penyunting PDF Dokuvia.
 *
 * Editor bekerja pada satu halaman setiap kali. Setiap suntingan disimpan
 * dalam daftar dengan koordinat dalam satuan poin, lalu dikirim ke server
 * untuk digambar sebagai lapisan vektor pada dokumen baru.
 */
(function () {
  "use strict";

  var JENIS_KOTAK = ["kotak", "elips", "garis", "sorot", "garis_bawah", "coret"];

  function mulai() {
    var akar = document.getElementById("editor");
    if (!akar) {
      return;
    }

    var gambar = document.getElementById("gambar-halaman");
    var lapisan = document.getElementById("lapisan");
    var nomorHalaman = document.getElementById("nomor-halaman");
    var daftarSuntingan = document.getElementById("daftar-suntingan");
    var jumlahSuntingan = document.getElementById("jumlah-suntingan");
    var statusPilihan = document.getElementById("status-pilihan");
    var pesanEditor = document.getElementById("pesan-editor");
    var tombolTerapkan = document.getElementById("tombol-terapkan");
    var tombolHapus = document.getElementById("hapus-suntingan");
    var tombolBersihkan = document.getElementById("bersihkan-semua");

    var isianTeks = document.getElementById("properti-teks");
    var isianWarna = document.getElementById("properti-warna");
    var isianUkuran = document.getElementById("properti-ukuran");
    var isianTebal = document.getElementById("properti-tebal");
    var isianOpasitas = document.getElementById("properti-opasitas");

    if (!gambar || !lapisan) {
      return;
    }

    var dasar = akar.getAttribute("data-dasar") || "";
    var urlTerapkan = akar.getAttribute("data-terapkan") || "";
    var jumlahHalaman = parseInt(akar.getAttribute("data-jumlah-halaman") || "1", 10);
    var lebarPoin = parseFloat(akar.getAttribute("data-lebar-poin") || "595");
    var tinggiPoin = parseFloat(akar.getAttribute("data-tinggi-poin") || "842");

    var alat = "pilih";
    var halaman = 1;
    var daftar = [];
    var terpilih = null;

    var sedangGambar = false;
    var mulaiX = 0;
    var mulaiY = 0;
    var sementara = null;
    var titikCoretan = [];

    /* -----------------------------------------------------------------
       Konversi koordinat
       ----------------------------------------------------------------- */

    function skala() {
      var lebarTampil = lapisan.clientWidth || 1;
      var tinggiTampil = lapisan.clientHeight || 1;
      return {
        x: lebarTampil / lebarPoin,
        y: tinggiTampil / tinggiPoin,
      };
    }

    function kePoin(peristiwa) {
      var kotak = lapisan.getBoundingClientRect();
      var s = skala();
      return {
        x: (peristiwa.clientX - kotak.left) / s.x,
        y: (peristiwa.clientY - kotak.top) / s.y,
      };
    }

    /* -----------------------------------------------------------------
       Utilitas tampilan
       ----------------------------------------------------------------- */

    function tampilkanPesan(teks, jenis) {
      if (!pesanEditor) {
        return;
      }
      pesanEditor.className =
        "rounded-xl border px-3.5 py-3 text-[0.75rem] " +
        (jenis === "galat" ? "pesan-galat" : "pesan-info");
      pesanEditor.textContent = teks;
      pesanEditor.hidden = false;
    }

    function sembunyikanPesan() {
      if (pesanEditor) {
        pesanEditor.hidden = true;
      }
    }

    function nilaiWarna() {
      return (isianWarna && isianWarna.value) || "#111827";
    }

    function angkaDari(isian, bawaan) {
      var nilai = parseFloat(isian && isian.value);
      return isNaN(nilai) ? bawaan : nilai;
    }

    /* -----------------------------------------------------------------
       Menggambar elemen
       ----------------------------------------------------------------- */

    function buatElemen(butir, indeks) {
      var s = skala();
      var simpul = document.createElement("div");
      simpul.className = "absolute";
      simpul.style.left = butir.x * s.x + "px";
      simpul.style.top = butir.y * s.y + "px";
      simpul.dataset.indeks = String(indeks);

      if (butir.jenis === "teks") {
        simpul.style.width = Math.max(butir.lebar, 40) * s.x + "px";
        simpul.style.color = butir.warna;
        simpul.style.fontSize = Math.max(6, butir.ukuran_font) * s.y + "px";
        simpul.style.lineHeight = "1.35";
        simpul.style.whiteSpace = "pre-wrap";
        simpul.style.wordBreak = "break-word";
        simpul.style.opacity = String(butir.opasitas);
        simpul.style.fontFamily = "Helvetica, Arial, sans-serif";
        simpul.textContent = butir.teks || "Teks";
      } else if (butir.jenis === "catatan") {
        simpul.style.width = Math.max(butir.lebar, 90) * s.x + "px";
        simpul.style.minHeight = Math.max(butir.tinggi, 40) * s.y + "px";
        simpul.style.background = butir.warna;
        simpul.style.color = "#78350F";
        simpul.style.fontSize = Math.max(6, butir.ukuran_font) * s.y + "px";
        simpul.style.padding = "5px 6px";
        simpul.style.borderRadius = "4px";
        simpul.style.border = "1px solid rgba(217,119,6,0.8)";
        simpul.style.opacity = String(butir.opasitas);
        simpul.style.whiteSpace = "pre-wrap";
        simpul.style.wordBreak = "break-word";
        simpul.textContent = butir.teks || "Catatan";
      } else if (butir.jenis === "kotak") {
        simpul.style.width = butir.lebar * s.x + "px";
        simpul.style.height = butir.tinggi * s.y + "px";
        simpul.style.border = Math.max(0.5, butir.tebal) * s.y + "px solid " + butir.warna;
        simpul.style.opacity = String(butir.opasitas);
      } else if (butir.jenis === "elips") {
        simpul.style.width = butir.lebar * s.x + "px";
        simpul.style.height = butir.tinggi * s.y + "px";
        simpul.style.border = Math.max(0.5, butir.tebal) * s.y + "px solid " + butir.warna;
        simpul.style.borderRadius = "50%";
        simpul.style.opacity = String(butir.opasitas);
      } else if (butir.jenis === "garis" || butir.jenis === "garis_bawah") {
        simpul.style.width = butir.lebar * s.x + "px";
        simpul.style.height = Math.max(0.5, butir.tebal) * s.y + "px";
        simpul.style.background = butir.warna;
        simpul.style.opacity = String(butir.opasitas);
      } else if (butir.jenis === "sorot") {
        simpul.style.width = butir.lebar * s.x + "px";
        simpul.style.height = butir.tinggi * s.y + "px";
        simpul.style.background = butir.warna;
        simpul.style.opacity = String(Math.min(0.6, butir.opasitas));
        simpul.style.borderRadius = "2px";
      } else if (butir.jenis === "coret") {
        simpul.style.width = butir.lebar * s.x + "px";
        simpul.style.height = Math.max(0.5, butir.tebal) * s.y + "px";
        simpul.style.background = butir.warna;
        simpul.style.opacity = String(butir.opasitas);
        simpul.style.marginTop = butir.tinggi * s.y * 0.5 + "px";
      } else if (butir.jenis === "coretan") {
        var titik = butir.titik || [];
        var svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
        svg.setAttribute("class", "absolute inset-0 h-full w-full pointer-events-none");
        var jalur = document.createElementNS("http://www.w3.org/2000/svg", "polyline");
        jalur.setAttribute(
          "points",
          titik
            .map(function (satu) {
              return satu.x * s.x + "," + satu.y * s.y;
            })
            .join(" ")
        );
        jalur.setAttribute("fill", "none");
        jalur.setAttribute("stroke", butir.warna);
        jalur.setAttribute("stroke-width", String(Math.max(0.5, butir.tebal) * s.y));
        jalur.setAttribute("stroke-linecap", "round");
        jalur.setAttribute("stroke-linejoin", "round");
        jalur.setAttribute("opacity", String(butir.opasitas));
        svg.appendChild(jalur);
        simpul.style.left = "0";
        simpul.style.top = "0";
        simpul.style.width = "100%";
        simpul.style.height = "100%";
        simpul.appendChild(svg);
      }

      if (indeks === terpilih) {
        simpul.style.outline = "2px solid #2563eb";
        simpul.style.outlineOffset = "1px";
        simpul.style.cursor = "move";
      }

      return simpul;
    }

    function gambarUlang() {
      lapisan.innerHTML = "";

      daftar.forEach(function (butir, indeks) {
        if (butir.halaman !== halaman) {
          return;
        }
        lapisan.appendChild(buatElemen(butir, indeks));
      });

      perbaruiPanel();
    }

    /* -----------------------------------------------------------------
       Panel dan daftar
       ----------------------------------------------------------------- */

    function perbaruiPanel() {
      var total = daftar.length;
      if (jumlahSuntingan) {
        jumlahSuntingan.textContent = String(total);
      }
      if (tombolTerapkan) {
        tombolTerapkan.disabled = total === 0;
      }
      if (tombolBersihkan) {
        tombolBersihkan.disabled = total === 0;
      }
      if (tombolHapus) {
        tombolHapus.disabled = terpilih === null;
      }

      var butir = terpilih !== null ? daftar[terpilih] : null;

      if (statusPilihan) {
        statusPilihan.textContent = butir
          ? "Terpilih: " + butir.jenis + " pada halaman " + butir.halaman
          : "Belum ada elemen dipilih.";
      }

      if (butir) {
        if (isianTeks && document.activeElement !== isianTeks) {
          isianTeks.value = butir.teks || "";
        }
        if (isianWarna) {
          isianWarna.value = butir.warna || "#111827";
        }
        if (isianUkuran) {
          isianUkuran.value = String(butir.ukuran_font || 14);
        }
        if (isianTebal) {
          isianTebal.value = String(butir.tebal || 2);
        }
        if (isianOpasitas) {
          isianOpasitas.value = String(butir.opasitas || 1);
        }
      }

      if (!daftarSuntingan) {
        return;
      }

      if (total === 0) {
        daftarSuntingan.innerHTML =
          '<p class="text-[0.6875rem] leading-relaxed text-teks-lemah">Pilih alat lalu gambar pada halaman untuk menambahkan elemen.</p>';
        return;
      }

      daftarSuntingan.innerHTML = daftar
        .map(function (satu, indeks) {
          var label = satu.jenis;
          if (satu.jenis === "teks" || satu.jenis === "catatan") {
            label += ": " + (satu.teks || "").slice(0, 22);
          }
          var aktif = indeks === terpilih ? " border-aksen bg-aksen-lembut" : " border-garis";
          return (
            '<button type="button" data-pilih-indeks="' +
            indeks +
            '" class="flex w-full items-center justify-between gap-2 rounded-md border px-2.5 py-1.5 text-left text-[0.6875rem] text-teks transition-colors hover:border-garis-kuat' +
            aktif +
            '">' +
            '<span class="min-w-0 truncate">' +
            label.replace(/</g, "&lt;") +
            "</span>" +
            '<span class="shrink-0 tabular-nums text-teks-lemah">hal ' +
            satu.halaman +
            "</span></button>"
          );
        })
        .join("");
    }

    /* -----------------------------------------------------------------
       Membuat suntingan baru
       ----------------------------------------------------------------- */

    function buatDasar(jenis, x, y) {
      return {
        jenis: jenis,
        halaman: halaman,
        x: x,
        y: y,
        lebar: 0,
        tinggi: 0,
        teks: "",
        warna: nilaiWarna(),
        ukuran_font: angkaDari(isianUkuran, 14),
        opasitas: angkaDari(isianOpasitas, 1),
        tebal: angkaDari(isianTebal, 2),
        titik: [],
      };
    }

    function tambahTeks(x, y, jenis) {
      var butir = buatDasar(jenis, x, y);
      butir.lebar = jenis === "catatan" ? 160 : 220;
      butir.tinggi = jenis === "catatan" ? 70 : 24;
      butir.teks = jenis === "catatan" ? "Catatan baru" : "Teks baru";
      if (jenis === "catatan") {
        butir.warna = "#FDE68A";
        butir.ukuran_font = 9;
      }
      daftar.push(butir);
      terpilih = daftar.length - 1;
      gambarUlang();
      if (isianTeks) {
        isianTeks.focus();
        isianTeks.select();
      }
    }

    /* -----------------------------------------------------------------
       Peristiwa penunjuk
       ----------------------------------------------------------------- */

    lapisan.addEventListener("pointerdown", function (peristiwa) {
      var sasaran = peristiwa.target.closest("[data-indeks]");

      if (alat === "pilih") {
        if (sasaran) {
          terpilih = parseInt(sasaran.dataset.indeks, 10);
        } else {
          terpilih = null;
        }
        gambarUlang();
        return;
      }

      peristiwa.preventDefault();
      var titik = kePoin(peristiwa);

      if (alat === "teks" || alat === "catatan") {
        tambahTeks(titik.x, titik.y, alat);
        return;
      }

      sedangGambar = true;
      mulaiX = titik.x;
      mulaiY = titik.y;

      if (alat === "coretan") {
        titikCoretan = [{ x: titik.x, y: titik.y }];
        sementara = buatDasar("coretan", 0, 0);
        sementara.titik = titikCoretan;
        daftar.push(sementara);
        terpilih = daftar.length - 1;
        gambarUlang();
        return;
      }

      sementara = buatDasar(alat, titik.x, titik.y);
      daftar.push(sementara);
      terpilih = daftar.length - 1;
    });

    lapisan.addEventListener("pointermove", function (peristiwa) {
      if (!sedangGambar || !sementara) {
        return;
      }

      peristiwa.preventDefault();
      var titik = kePoin(peristiwa);

      if (sementara.jenis === "coretan") {
        titikCoretan.push({ x: titik.x, y: titik.y });
        sementara.titik = titikCoretan;
        gambarUlang();
        return;
      }

      var kiri = Math.min(mulaiX, titik.x);
      var atas = Math.min(mulaiY, titik.y);
      sementara.x = kiri;
      sementara.y = atas;
      sementara.lebar = Math.abs(titik.x - mulaiX);
      sementara.tinggi = Math.abs(titik.y - mulaiY);

      if (sementara.jenis === "garis" || sementara.jenis === "garis_bawah" || sementara.jenis === "coret") {
        sementara.tinggi = 0;
      }

      gambarUlang();
    });

    function selesaiMenggambar() {
      if (!sedangGambar || !sementara) {
        return;
      }

      sedangGambar = false;

      var terlaluKecil =
        sementara.jenis !== "coretan" &&
        (sementara.lebar < 3 || (sementara.tinggi < 3 && sementara.jenis !== "garis"));

      if (terlaluKecil) {
        daftar.pop();
        terpilih = null;
      } else if (sementara.jenis === "sorot" && sementara.tinggi < 6) {
        sementara.tinggi = 14;
      }

      sementara = null;
      titikCoretan = [];
      gambarUlang();
    }

    lapisan.addEventListener("pointerup", selesaiMenggambar);
    lapisan.addEventListener("pointercancel", selesaiMenggambar);
    lapisan.addEventListener("pointerleave", selesaiMenggambar);

    /* -----------------------------------------------------------------
       Pemilihan alat
       ----------------------------------------------------------------- */

    var tombolAlat = akar.querySelectorAll("[data-alat]");

    Array.prototype.forEach.call(tombolAlat, function (tombol) {
      tombol.addEventListener("click", function () {
        alat = tombol.getAttribute("data-alat");
        Array.prototype.forEach.call(tombolAlat, function (lain) {
          lain.classList.toggle("tab-aktif", lain === tombol);
          lain.classList.toggle("!bg-aksen-lembut", lain === tombol);
          lain.classList.toggle("!text-aksen-kuat", lain === tombol);
        });
        lapisan.style.cursor = alat === "pilih" ? "default" : "crosshair";
        terpilih = null;
        gambarUlang();
      });
    });

    if (tombolAlat.length) {
      tombolAlat[0].click();
    }

    /* -----------------------------------------------------------------
       Properti elemen terpilih
       ----------------------------------------------------------------- */

    function terapkanProperti() {
      var butir = terpilih !== null ? daftar[terpilih] : null;
      if (!butir) {
        return;
      }

      if (isianTeks) {
        butir.teks = isianTeks.value;
      }
      if (isianWarna) {
        butir.warna = isianWarna.value;
      }
      if (isianUkuran) {
        butir.ukuran_font = angkaDari(isianUkuran, 14);
      }
      if (isianTebal) {
        butir.tebal = angkaDari(isianTebal, 2);
      }
      if (isianOpasitas) {
        butir.opasitas = Math.min(1, Math.max(0.05, angkaDari(isianOpasitas, 1)));
      }

      gambarUlang();
    }

    [isianTeks, isianWarna, isianUkuran, isianTebal, isianOpasitas].forEach(function (isian) {
      if (!isian) {
        return;
      }
      isian.addEventListener("input", terapkanProperti);
      isian.addEventListener("change", terapkanProperti);
    });

    /* -----------------------------------------------------------------
       Daftar suntingan
       ----------------------------------------------------------------- */

    if (daftarSuntingan) {
      daftarSuntingan.addEventListener("click", function (peristiwa) {
        var tombol = peristiwa.target.closest("[data-pilih-indeks]");
        if (!tombol) {
          return;
        }
        var indeks = parseInt(tombol.getAttribute("data-pilih-indeks"), 10);
        terpilih = indeks;
        var butir = daftar[indeks];
        if (butir && butir.halaman !== halaman) {
          halaman = butir.halaman;
          muatHalaman();
        }
        gambarUlang();
      });
    }

    if (tombolHapus) {
      tombolHapus.addEventListener("click", function () {
        if (terpilih === null) {
          return;
        }
        daftar.splice(terpilih, 1);
        terpilih = null;
        gambarUlang();
      });
    }

    if (tombolBersihkan) {
      tombolBersihkan.addEventListener("click", function () {
        if (!daftar.length) {
          return;
        }
        if (!window.confirm("Hapus seluruh suntingan pada dokumen ini?")) {
          return;
        }
        daftar = [];
        terpilih = null;
        gambarUlang();
      });
    }

    /* -----------------------------------------------------------------
       Navigasi halaman
       ----------------------------------------------------------------- */

    function muatHalaman() {
      gambar.src = dasar + "halaman/" + halaman + ".png?dpi=150";
      if (nomorHalaman) {
        nomorHalaman.textContent = String(halaman);
      }
    }

    var tombolSebelumnya = document.getElementById("halaman-sebelumnya");
    var tombolBerikutnya = document.getElementById("halaman-berikutnya");

    if (tombolSebelumnya) {
      tombolSebelumnya.addEventListener("click", function () {
        if (halaman > 1) {
          halaman -= 1;
          terpilih = null;
          muatHalaman();
          gambarUlang();
        }
      });
    }

    if (tombolBerikutnya) {
      tombolBerikutnya.addEventListener("click", function () {
        if (halaman < jumlahHalaman) {
          halaman += 1;
          terpilih = null;
          muatHalaman();
          gambarUlang();
        }
      });
    }

    gambar.addEventListener("load", function () {
      gambarUlang();
    });

    /* -----------------------------------------------------------------
       Menerapkan suntingan
       ----------------------------------------------------------------- */

    if (tombolTerapkan) {
      tombolTerapkan.addEventListener("click", function () {
        if (!daftar.length) {
          return;
        }

        sembunyikanPesan();
        tombolTerapkan.disabled = true;

        var teksTombol = document.getElementById("teks-terapkan");
        if (teksTombol) {
          teksTombol.textContent = "Mengirim...";
        }

        var token = akar.querySelector('input[name="csrfmiddlewaretoken"]');
        var data = new FormData();
        data.append("suntingan", JSON.stringify(daftar));
        if (token) {
          data.append("csrfmiddlewaretoken", token.value);
        }

        fetch(urlTerapkan, {
          method: "POST",
          body: data,
          credentials: "same-origin",
          headers: { "X-Requested-With": "XMLHttpRequest" },
        })
          .then(function (balasan) {
            return balasan.json().then(function (isi) {
              return { ok: balasan.ok, isi: isi };
            });
          })
          .then(function (hasil) {
            if (!hasil.ok) {
              throw new Error(hasil.isi.galat || "Suntingan gagal diterapkan.");
            }
            tampilkanPesan("Suntingan diterapkan. Mengalihkan ke status pekerjaan...", "info");
            window.location.href = hasil.isi.tautan;
          })
          .catch(function (galat) {
            tampilkanPesan(galat.message, "galat");
            tombolTerapkan.disabled = false;
            if (teksTombol) {
              teksTombol.textContent = "Terapkan suntingan";
            }
          });
      });
    }

    /* -----------------------------------------------------------------
       Pintasan papan tunas
       ----------------------------------------------------------------- */

    document.addEventListener("keydown", function (peristiwa) {
      var aktif = document.activeElement;
      if (aktif && /^(INPUT|TEXTAREA|SELECT)$/.test(aktif.tagName)) {
        return;
      }

      if ((peristiwa.key === "Delete" || peristiwa.key === "Backspace") && terpilih !== null) {
        peristiwa.preventDefault();
        daftar.splice(terpilih, 1);
        terpilih = null;
        gambarUlang();
      }

      if (peristiwa.key === "Escape") {
        terpilih = null;
        gambarUlang();
      }
    });

    window.addEventListener("resize", function () {
      gambarUlang();
    });

    perbaruiPanel();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", mulai);
  } else {
    mulai();
  }
})();
