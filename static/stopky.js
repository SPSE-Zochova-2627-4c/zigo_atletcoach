// Stopky s virtuálnou fotobunkou. Beží v prehliadači, server len uloží výsledok.
//
// Kamera sníma dráhu z boku a vo videu sú zvislé čiary (štart a cieľ). Na každej snímke porovnáme úzky pásik obrazu
// na čiare s pozadím, teda s tým, ako pásik vyzeral, keď cez čiaru nikto nebežal. Keď sa zmení veľká časť pásika,
// bežec pretol čiaru. Rovnako to robí aj stopky.py pri nahranom videu.

const SIRKA = 320;            // snímku zmenšíme na šírku 320 bodov: na čiaru to stačí a je to rýchle
const PRAH_JASU = 30;         // bod sa zmenil, keď sa jeho jas líši od pozadia o viac ako 30 (z 255)
const RYCHLOST_ZVUKU = 343;   // m/s, zvuk štartu letí od štartu k mobilu
const PRAH_ZVUKU = 0.3;       // hlasitosť (0 až 1), od ktorej je zvuk štartom (tlesknutie, píšťalka)

// Nakreslí čiary cez video. polohy = poloha čiar v % šírky obrazu, posledná je cieľ (červená), štart je zelený.
function nakresliCiary(platno, polohy) {
  platno.width = platno.clientWidth;
  platno.height = platno.clientHeight;
  const ctx = platno.getContext("2d");
  ctx.clearRect(0, 0, platno.width, platno.height);
  polohy.forEach((poloha, i) => {
    const x = poloha / 100 * platno.width;
    ctx.strokeStyle = i === polohy.length - 1 ? "#dc3545" : "#198754";
    ctx.lineWidth = 3;
    ctx.beginPath();
    ctx.moveTo(x, 0);
    ctx.lineTo(x, platno.height);
    ctx.stroke();
  });
}


// ---------- Živé stopky s kamerou (stránka /stopky) ----------

const kamera = document.getElementById("kamera");
if (kamera) {
  const platno = document.getElementById("ciary");
  const fotofinis = document.getElementById("fotofinis");     // obrázok ako z cieľovej kamery
  const analyza = document.createElement("canvas");          // zmenšená snímka, z ktorej čítame jas (nie je vidieť)
  const ctxAnalyzy = analyza.getContext("2d", { willReadFrequently: true });
  const ctxFotofinisu = fotofinis.getContext("2d");
  const start = document.getElementById("sposob-startu");     // tlacidlo, zvuk alebo ciara
  const ciaraStart = document.getElementById("ciara-start");
  const ciaraCiel = document.getElementById("ciara-ciel");
  const citlivost = document.getElementById("citlivost");     // koľko % čiary musí bežec zakryť
  const vzdialenost = document.getElementById("vzdialenost"); // koľko metrov je mobil od štartu
  const casText = document.getElementById("cas");
  const stav = document.getElementById("stav");
  const tlacidlo = document.getElementById("hlavne-tlacidlo");
  const ulozenie = document.getElementById("ulozenie");

  let rezim = "vypnute";        // vypnute → pripravene → caka (na štart) → bezi (čaká na cieľ) → hotovo
  let startCas = null;          // kedy bol štart (milisekundy, rovnaké hodiny ako performance.now)
  let pozadie = {};             // pásik pozadia pre štartovú a cieľovú čiaru
  let mikrofon = null;          // analyzátor zvuku pri štarte na zvuk
  let poCieli = 0;              // koľko snímok sme do fotofinišu pridali po zastavení

  // Pásik obrazu na čiare: jas bodov 5 bodov širokého pásika po celej výške
  function pasik(polohaPercent) {
    const x = Math.round(polohaPercent / 100 * (analyza.width - 1));
    const body = ctxAnalyzy.getImageData(Math.max(0, x - 2), 0, 5, analyza.height).data;   // R, G, B, A, R, G…
    const jas = [];
    for (let i = 0; i < body.length; i += 4) {
      jas.push((body[i] + body[i + 1] + body[i + 2]) / 3);
    }
    return jas;
  }

  // Pretol niekto čiaru? Porovná pásik s pozadím. Kým je čiara voľná, pozadie sa pomaly prispôsobuje
  // (mraky, svetlo), aby fotobunku nespustila zmena osvetlenia.
  function pretol(kluc, polohaPercent) {
    const novy = pasik(polohaPercent);
    if (!pozadie[kluc]) {
      pozadie[kluc] = novy;
      return false;
    }
    let zmenene = 0;
    for (let i = 0; i < novy.length; i++) {
      if (Math.abs(novy[i] - pozadie[kluc][i]) > PRAH_JASU) zmenene++;
    }
    const zakrytie = zmenene / novy.length;                    // 0 = nič, 1 = celá čiara
    const prah = citlivost.value / 100;
    if (zakrytie < prah / 3) {
      pozadie[kluc] = pozadie[kluc].map((jas, i) => 0.9 * jas + 0.1 * novy[i]);
    }
    return zakrytie >= prah;
  }

  // Do fotofinišu pridá stĺpec z cieľovej čiary: obrázok sa posunie o 2 body doľava a vpravo pribudne nový stĺpec
  function pridajDoFotofinisu() {
    const x = Math.round(ciaraCiel.value / 100 * (analyza.width - 1));
    ctxFotofinisu.drawImage(fotofinis, 2, 0, fotofinis.width - 2, fotofinis.height, 0, 0, fotofinis.width - 2, fotofinis.height);
    ctxFotofinisu.drawImage(analyza, x, 0, 1, analyza.height, fotofinis.width - 2, 0, 2, fotofinis.height);
  }

  function zastav(cas) {
    const sekundy = (cas - startCas) / 1000;
    rezim = "hotovo";
    poCieli = 0;
    casText.textContent = sekundy.toFixed(2) + " s";
    stav.textContent = "Bežec pretol cieľovú čiaru.";
    tlacidlo.textContent = "Znova";
    document.getElementById("cas-input").value = sekundy.toFixed(2);
    ulozenie.hidden = false;
  }

  // Spracuje jednu snímku z kamery. cas = kedy kamera snímku zachytila (milisekundy).
  function spracuj(cas) {
    nakresliCiary(platno, start.value === "ciara" ? [ciaraStart.value, ciaraCiel.value] : [ciaraCiel.value]);
    ctxAnalyzy.drawImage(kamera, 0, 0, analyza.width, analyza.height);
    const vStarte = start.value === "ciara" && pretol("start", ciaraStart.value);
    const vCieli = pretol("ciel", ciaraCiel.value);
    if (rezim === "caka" && vStarte) {                           // štart: bežec pretol štartovú čiaru
      startCas = cas;
      rezim = "bezi";
      stav.textContent = "Beží…";
    }
    if (rezim !== "hotovo") {
      pridajDoFotofinisu();
    } else if (poCieli < 20) {                                   // po cieli ešte 20 snímok, nech je bežec celý
      pridajDoFotofinisu();
      poCieli++;
      const x = fotofinis.width - 2 * poCieli - 1;               // stĺpec, na ktorom sa čas zastavil
      ctxFotofinisu.fillStyle = "#dc3545";
      ctxFotofinisu.fillRect(x, 0, 2, fotofinis.height);
    }
    if (rezim === "bezi") {
      casText.textContent = ((cas - startCas) / 1000).toFixed(2) + " s";
      if (vCieli) zastav(cas);
    }
  }

  // Ďalšia snímka z kamery. requestVideoFrameCallback povie aj čas, kedy kamera snímku zachytila.
  function dalsiaSnimka() {
    if ("requestVideoFrameCallback" in kamera) {
      kamera.requestVideoFrameCallback((teraz, info) => {
        spracuj(info.captureTime || teraz);
        dalsiaSnimka();
      });
    } else {
      requestAnimationFrame((teraz) => {
        spracuj(teraz);
        dalsiaSnimka();
      });
    }
  }

  // Štart na zvuk: každých 5 ms pozrieme posledné vzorky z mikrofónu. Keď je niektorá hlasná, vypočítame,
  // kedy presne zaznela, a odpočítame čas, za ktorý zvuk doletel od štartu k mobilu.
  function pocuvaj() {
    if (rezim !== "caka" || start.value !== "zvuk" || !mikrofon) return;
    const vzorky = new Float32Array(mikrofon.fftSize);
    mikrofon.getFloatTimeDomainData(vzorky);
    const prva = vzorky.findIndex((v) => Math.abs(v) > PRAH_ZVUKU);
    if (prva >= 0) {
      const pred = (vzorky.length - prva) / mikrofon.context.sampleRate * 1000;   // ako dávno zaznel (ms)
      const letZvuku = (Number(vzdialenost.value) || 0) / RYCHLOST_ZVUKU * 1000;
      startCas = performance.now() - pred - letZvuku;
      rezim = "bezi";
      stav.textContent = "Beží…";
    }
  }
  setInterval(pocuvaj, 5);

  async function zapniKameru() {
    if (!window.isSecureContext || !navigator.mediaDevices) {
      stav.textContent = "Kamera funguje len cez https:// alebo na tomto počítači (localhost).";
      return;
    }
    try {
      kamera.srcObject = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: "environment", frameRate: { ideal: 60 } },   // zadná kamera, čo najviac snímok
      });
      await kamera.play();
    } catch (chyba) {
      stav.textContent = "Kameru sa nepodarilo zapnúť: " + chyba.message;
      return;
    }
    try {                                                        // mikrofón treba len na štart zvukom
      const zvuk = new AudioContext();
      await zvuk.resume();
      mikrofon = zvuk.createAnalyser();
      mikrofon.fftSize = 2048;                                   // posledných 2048 vzoriek (asi 43 ms)
      zvuk.createMediaStreamSource(await navigator.mediaDevices.getUserMedia({ audio: true })).connect(mikrofon);
    } catch (chyba) {
      mikrofon = null;                                           // bez mikrofónu štart zvukom nepôjde
    }
    analyza.width = SIRKA;
    analyza.height = Math.round(SIRKA * kamera.videoHeight / kamera.videoWidth);
    fotofinis.height = analyza.height;
    rezim = "pripravene";
    tlacidlo.textContent = "Štart";
    stav.textContent = "Kamera je zapnutá. Nastav čiary a stlač Štart.";
    dalsiaSnimka();
  }

  tlacidlo.addEventListener("click", () => {
    if (rezim === "vypnute") {
      zapniKameru();
    } else if (start.value === "zvuk" && !mikrofon) {
      stav.textContent = "Mikrofón nie je povolený, vyber iný spôsob štartu.";
    } else if (rezim === "pripravene" || rezim === "hotovo") {
      ulozenie.hidden = true;
      casText.textContent = "0.00 s";
      ctxFotofinisu.clearRect(0, 0, fotofinis.width, fotofinis.height);
      tlacidlo.textContent = "Zrušiť";
      if (start.value === "tlacidlo") {
        startCas = performance.now();
        rezim = "bezi";
        stav.textContent = "Beží…";
      } else {
        rezim = "caka";
        stav.textContent = start.value === "zvuk" ? "Čakám na zvuk štartu…" : "Čakám, kým bežec pretne štartovú čiaru…";
      }
    } else {                                                     // počas merania tlačidlo meranie zruší
      rezim = "pripravene";
      tlacidlo.textContent = "Štart";
      stav.textContent = "Meranie je zrušené.";
    }
  });
}


// ---------- Náhľad nahraného videa s čiarami (stránka /stopky/video) ----------

const nahled = document.getElementById("nahled");
if (nahled) {
  const platno = document.getElementById("ciary");
  const subor = document.getElementById("video");
  const pocet = document.getElementById("pocet");
  const ciaraCiel = document.getElementById("ciara1");
  const ciaraStart = document.getElementById("ciara2");

  function prekresli() {
    document.getElementById("so-startom").hidden = pocet.value !== "2";
    nakresliCiary(platno, pocet.value === "2" ? [ciaraStart.value, ciaraCiel.value] : [ciaraCiel.value]);
  }
  subor.addEventListener("change", () => {                       // video sa ukáže hneď, ešte pred odoslaním
    if (subor.files.length) {
      nahled.src = URL.createObjectURL(subor.files[0]);
      document.getElementById("nahled-obal").hidden = false;
    }
  });
  nahled.addEventListener("loadeddata", prekresli);
  [pocet, ciaraCiel, ciaraStart].forEach((prvok) => prvok.addEventListener("input", prekresli));
  window.addEventListener("resize", prekresli);
  prekresli();
}
