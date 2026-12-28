/* Pagine, tasti, cartelle, schede, volumi, indicatori e collegamento con il PC. */
'use strict';

const TOKEN = document.querySelector('meta[name="token"]').content;
const TESTI = { fermo: '', in_corso: tr('in corso…'), ok: tr('riuscito'), errore: tr('errore'), acceso: '', spento: '' };
const SPIE = { acceso: 'ON', spento: 'OFF' };
const pagine = trova('pagine');
trova('attesa').firstChild.data = tr('In attesa del PC…');
trova('attesa').lastChild.textContent = tr('Quando il PC è acceso e la pulsantiera è avviata, il telefono si ricollega da solo.');
const barra = trova('barra');
barra.setAttribute('aria-label', tr('Pagine'));

/* Ciò che il PC ha mandato e ciò che si sta guardando. */
const vista = {
  pagine: [], mac: false, tasti: {}, info: {}, attuale: 0, cartella: null, daBordo: false, novita: -1
};

/* --- Tasti e cartelle --- */

function disegnoTasto(t) {
  if (t.tasti && t.tasti.length) {
    const mini = crea('span', 'icona mini');
    t.tasti.slice(0, 4).forEach((d) => mini.appendChild(d.logo ? creaLogo(d.logo) : creaIcona(d.icona)));
    return mini;
  }
  return t.logo ? creaLogo(t.logo) : creaIcona(t.icona);
}

/* Ogni piastrella è tinta appena del colore della sua icona: si riconosce anche senza leggere. */
const tinteLogo = {}; // logo -> colore, già cercato

function tingi(tasto, t) {
  if (t.tasti && t.tasti.length) return;
  const metti = (colore) => tasto.style.setProperty('--tinta', colore + '3d');
  if (!t.logo) metti((ICONE[t.icona] || ICONE.avvia)[0]);
  else if (tinteLogo[t.logo]) metti(tinteLogo[t.logo]);
  else {
    const img = tasto.querySelector('img.icona');
    img.addEventListener('load', () => metti(tinteLogo[t.logo] = coloreLogo(img)), { once: true });
  }
}

/* Il colore che in un logo si nota di più: fra dodici tinte, quella con più pixel vivaci. */
function coloreLogo(img) {
  const lato = 16;
  const tela = crea('canvas');
  tela.width = tela.height = lato;
  const disegno = tela.getContext('2d');
  disegno.drawImage(img, 0, 0, lato, lato);
  const p = disegno.getImageData(0, 0, lato, lato).data;
  const tinte = Array.from({ length: 12 }, () => [0, 0, 0, 0]);
  for (let i = 0; i < p.length; i += 4) {
    const rgb = [p[i], p[i + 1], p[i + 2]];
    const alto = Math.max.apply(null, rgb), vivo = alto - Math.min.apply(null, rgb);
    if (vivo < 40) continue;
    const k = rgb.indexOf(alto);
    const angolo = (k * 2 + (rgb[(k + 1) % 3] - rgb[(k + 2) % 3]) / vivo + 6) % 6;
    const t = tinte[Math.floor(angolo * 2) % 12];
    const peso = vivo * p[i + 3];
    rgb.forEach((v, n) => { t[n] += v * peso; });
    t[3] += peso;
  }
  const t = tinte.reduce((a, b) => (b[3] > a[3] ? b : a));
  if (!t[3]) return '#94a3b8';
  return '#' + t.slice(0, 3).map((v) => ('0' + Math.round(v / t[3]).toString(16)).slice(-2)).join('');
}

function creaTasto(t) {
  const tasto = crea('button', 'tasto');
  tasto.dataset.id = t.id;
  tasto.appendChild(disegnoTasto(t));
  tingi(tasto, t);
  const scritte = crea('span', 'scritte');
  scritte.appendChild(crea('span', 'nome', t.nome));
  scritte.appendChild(crea('span', 'dettaglio'));
  tasto.appendChild(scritte);
  tasto.appendChild(crea('span', 'spia'));
  const togli = crea('span', 'togli');
  togli.appendChild(creaSegno('chiudi'));
  togli.setAttribute('role', 'button');
  togli.setAttribute('aria-label', tr('Elimina {nome}', { nome: t.nome }));
  togli.addEventListener('pointerdown', (e) => e.stopPropagation()); // non è una presa
  togli.addEventListener('click', (e) => { e.stopPropagation(); vibra(); chiediElimina(t); });
  tasto.appendChild(togli);
  mostra(tasto, t);

  let lungo = null, x = 0, y = 0;
  const ferma = () => { clearTimeout(lungo); lungo = null; };
  tasto.addEventListener('pointerdown', (e) => {
    if (modifica.attiva) { inizia(tasto, e); return; }
    x = e.clientX;
    y = e.clientY;
    tasto.dataset.tenuto = '';
    lungo = setTimeout(() => { tasto.dataset.tenuto = 'si'; if (t.volume) foglioVolume(); else apriModifica(); }, 600);
  });
  tasto.addEventListener('pointermove', (e) => {
    if (lungo && Math.hypot(e.clientX - x, e.clientY - y) > 10) ferma();
  });
  tasto.addEventListener('pointerup', ferma);
  tasto.addEventListener('pointercancel', ferma);
  tasto.addEventListener('click', () => {
    if (modifica.attiva) { toccaInModifica(tasto); return; }
    if (tasto.dataset.tenuto) return;
    vibra();
    tasto.classList.add('toccato');
    premi(t);
  });
  tasto.addEventListener('animationend', () => tasto.classList.remove('toccato'));
  return tasto;
}

function premi(t) {
  if (t.tasti) apriCartella(t.id);
  else if (t.domanda) {
    chiedi(t.domanda, t.nota, t.nome,
      () => manda({ premuto: t.id, confermato: true }));
  } else manda({ premuto: t.id });
}

function mostra(tasto, t) {
  const copia = tasto.classList.contains('capofila') ? ' copia capofila' : tasto.classList.contains('copia') ? ' copia' : '';
  tasto.className = 'tasto ' + (t.tasti ? 'raccoglie' : t.stato) + copia;
  tasto.querySelector('.spia').textContent = (!t.tasti && SPIE[t.stato]) || '';
  tasto.querySelector('.dettaglio').textContent = t.tasti
    ? tr(t.tasti.length === 1 ? '{n} pulsante' : '{n} pulsanti', { n: t.tasti.length })
    : [TESTI[t.stato], t.dettaglio].filter(Boolean).join(' · ');
}

/* L'ultima piastrella di ogni griglia, grande come le altre: apre lo stesso foglio anche senza la modifica. */
function creaAggiungi() {
  const nuovo = crea('button', 'aggiungi');
  nuovo.appendChild(creaSegno('piu'));
  nuovo.appendChild(crea('span', 'scritte', tr('Aggiungi')));
  nuovo.addEventListener('pointerdown', () => { nuovo.dataset.tenuto = ''; });
  nuovo.addEventListener('click', () => {
    if (nuovo.dataset.tenuto) return; // il dito ha solo fermato la lista
    vibra();
    foglioNuovo();
  });
  return nuovo;
}

function riempiGriglia(elemento, tasti) {
  tasti.forEach((t) => elemento.appendChild(creaTasto(t)));
  if (tasti.length < MASSIMO) elemento.appendChild(creaAggiungi());
  elemento.elenco = tasti;
  preparaLista(elemento);
}

/* --- Scorrimento della lista --- */

const SCHERMATA = 8; // tasti visibili insieme, sia in verticale sia in orizzontale
const MASSIMO = 24; // tasti in una pagina o in una cartella, come nel PC

/* Le piastrelle della griglia, senza copie: i tasti e, finché c'è posto, "Aggiungi". */
const quante = (g) => g.elenco.length + (g.elenco.length < MASSIMO ? 1 : 0);

/* Distanza in pixel fra due tasti della lista, contati dall'inizio. */
function distanza(g, tasto) {
  return tasto ? tasto.offsetTop - g.querySelector('.tasto').offsetTop : 0;
}

/* "Infinita": la lista è ripetuta una seconda volta e, arrivati in fondo alla prima, si riparte
   da capo senza che si veda. Serve che riempia lo schermo, o lo stesso tasto comparirebbe due
   volte. Con "infinita" e "a schermate" il gesto è guidato da qui sotto, non dal browser;
   durante la modifica la lista è una sola e scorre normalmente. */
function preparaLista(g) {
  const eraFerma = g.classList.contains('schermate');
  cancelAnimationFrame(inerzia);
  corre = false;
  if (scatto && scatto.g === g) scatto = null;
  g.querySelectorAll('.copia, .segnaposto').forEach((c) => c.remove());
  // La riga dopo sporge: si vede che continua. A schermate lo dicono i punti a lato.
  g.classList.toggle('lunga', opzioni.lista !== 'schermate' && quante(g) > SCHERMATA);
  const lunga = modifica.attiva ? 0 : quante(g);
  const infinita = opzioni.lista === 'infinita' && lunga >= SCHERMATA;
  g.classList.toggle('infinita', infinita);
  const aSchermate = opzioni.lista === 'schermate' && lunga > SCHERMATA;
  g.classList.toggle('schermate', aSchermate);
  g.classList.toggle('guidata', infinita || aSchermate);
  if (aSchermate) {
    // Anche l'ultima schermata è intera, così ogni scatto è lungo uguale.
    for (let i = lunga; i % SCHERMATA; i++) g.appendChild(crea('div', 'segnaposto'));
    fissaSchermata(g, eraFerma ? g.schermata : Math.round(g.scrollTop / (altaSchermata(g) || 1)));
  } else if (eraFerma) g.style.transform = '';
  if (!infinita) return;
  g.elenco.forEach((t, i) => {
    const copia = creaTasto(t);
    copia.classList.add('copia');
    if (!i) copia.classList.add('capofila');
    g.appendChild(copia);
  });
  if (lunga > g.elenco.length) g.appendChild(creaAggiungi()).classList.add('copia');
}

/* Porta in vista l'ultimo tasto, quello appena creato. */
function mostraUltimo(g) {
  const ultimo = g.elenco.length - 1;
  if (g.classList.contains('schermate')) fissaSchermata(g, Math.floor(ultimo / SCHERMATA));
  else if (g.classList.contains('infinita')) portaLista(g, distanza(g, g.querySelectorAll('.tasto')[ultimo]));
  else g.scrollTop = g.scrollHeight;
}

function portaLista(g, y) {
  const giro = distanza(g, g.querySelector('.capofila'));
  g.scrollTop = giro ? ((y % giro) + giro) % giro : y;
}

/* Lasciata la lista infinita, prosegue e rallenta da sola. spinta in pixel al millisecondo. */
let inerzia = 0;
let corre = false;
function lancia(g, spinta) {
  let y = g.scrollTop;
  let v = spinta;
  let prima = performance.now();
  const avanti = (ora) => {
    const dt = Math.min(Math.max(ora - prima, 0), 50);
    prima = ora;
    v *= Math.exp(-dt / 325);
    y += v * dt;
    portaLista(g, y);
    corre = Math.abs(v) > 0.03;
    if (corre) inerzia = requestAnimationFrame(avanti);
  };
  corre = true;
  inerzia = requestAnimationFrame(avanti);
}

/* --- "A schermate": otto tasti per volta --- */

/* La lista segue il dito e, lasciata, scatta sulla schermata vicina come una molla appena smorzata.
   g.y è dove si trova, in pixel, e può uscire dai bordi: lì la lista si tira come un elastico. */
let scatto = null; // {g, resto}: la molla in corso, e quanto manca all'arrivo
const MOLLA = 0.02; // rigidità, in radianti al millisecondo
const FRENO = 0.8; // sotto 1 supera di poco l'arrivo e torna

const altaSchermata = (g) => distanza(g, g.querySelectorAll('.tasto, .aggiungi')[SCHERMATA]);
const ultimaSchermata = (g) => Math.ceil(quante(g) / SCHERMATA) - 1;

function portaSchermata(g, y) {
  const dentro = Math.max(0, Math.min(y, ultimaSchermata(g) * altaSchermata(g)));
  g.y = y;
  g.scrollTop = dentro;
  g.style.transform = y === dentro ? '' : 'translateY(' + (dentro - y) + 'px)';
}

function fissaSchermata(g, quale) {
  g.schermata = Math.max(0, Math.min(quale || 0, ultimaSchermata(g)));
  portaSchermata(g, g.schermata * altaSchermata(g));
}

function scatta(g, quale, spinta) {
  const meta = Math.max(0, Math.min(quale, ultimaSchermata(g)));
  if (meta !== g.schermata) vibra(12);
  g.schermata = meta;
  segnaPunti();
  const mio = scatto = { g: g, resto: g.y - meta * altaSchermata(g) };
  let v = spinta;
  let prima = performance.now();
  const avanti = (ora) => {
    if (scatto !== mio || !g.isConnected) return;
    for (let dt = Math.min(Math.max(ora - prima, 0), 50); dt > 0; dt -= 4) {
      const h = Math.min(dt, 4);
      v -= (MOLLA * MOLLA * mio.resto + 2 * FRENO * MOLLA * v) * h;
      mio.resto += v * h;
    }
    prima = ora;
    if (Math.abs(mio.resto) < 0.5 && Math.abs(v) < 0.02) {
      scatto = null;
      fissaSchermata(g, meta);
      return;
    }
    portaSchermata(g, meta * altaSchermata(g) + mio.resto);
    requestAnimationFrame(avanti);
  };
  requestAnimationFrame(avanti);
}

/* Il dito tira la lista, al più di una schermata per volta. */
function tiraSchermata(g, y) {
  const alta = altaSchermata(g);
  const fondo = ultimaSchermata(g) * alta;
  const voluta = Math.max((g.schermata - 1) * alta, Math.min(y, (g.schermata + 1) * alta));
  const dentro = Math.max(0, Math.min(voluta, fondo));
  portaSchermata(g, dentro + (voluta - dentro) / 3);
}

/* spinta è la velocità del dito quando lascia: un colpetto basta, se va dalla parte in cui ha tirato. */
function lasciaSchermata(g, spinta) {
  const tirata = g.y / altaSchermata(g) - g.schermata;
  const verso = Math.sign(tirata);
  const passo = Math.abs(spinta) > 0.3 ? (Math.sign(spinta) === verso ? verso : 0) : Math.abs(tirata) > 0.3 ? verso : 0;
  scatta(g, g.schermata + passo, Math.max(-4, Math.min(spinta, 4)));
}

/* Un punto per schermata, sul bordo destro. */
function segnaPunti() {
  const punti = trova('punti');
  const g = griglia();
  const quanti = g && g.classList.contains('schermate') ? ultimaSchermata(g) + 1 : 0;
  punti.hidden = !quanti;
  while (punti.children.length > quanti) punti.lastChild.remove();
  while (punti.children.length < quanti) punti.appendChild(crea('i'));
  Array.prototype.forEach.call(punti.children, (p, i) => { p.className = i === g.schermata ? 'qui' : ''; });
}

function preparaListe() {
  document.querySelectorAll('.griglia').forEach(preparaLista);
  segnaPunti();
}
window.addEventListener('resize', preparaListe);

/* La griglia che si sta guardando: la cartella aperta o la pagina, null se non ha tasti. */
function griglia() {
  if (vista.cartella) return trova('cartella').querySelector('.griglia');
  const pagina = pagine.children[vista.attuale];
  return pagina && pagina.classList.contains('tasti') ? pagina : null;
}

function apriCartella(id) {
  const cartella = vista.tasti[id];
  const zona = trova('cartella');
  if (!cartella || !cartella.tasti) { chiudiCartella(); return; }
  vista.cartella = id;
  zona.textContent = '';
  const capo = crea('div', 'capo-cartella');
  const torna = bottone('tondo', '', chiudiCartella, 'indietro');
  torna.id = 'torna';
  torna.setAttribute('aria-label', tr('Torna alla pagina'));
  capo.appendChild(torna);
  capo.appendChild(crea('h2', '', cartella.nome));
  const matita = bottone('tondo rinomina', '', () => { vibra(); foglioNome(cartella); }, 'matita');
  matita.setAttribute('aria-label', tr('Nome e icona della cartella'));
  capo.appendChild(matita);
  const g = crea('div', 'griglia');
  g.dataset.cartella = id;
  riempiGriglia(g, cartella.tasti);
  zona.appendChild(capo);
  zona.appendChild(g);
  if (!cartella.tasti.length) {
    g.insertBefore(vuoto('cartella', tr('Cartella vuota. Aggiungi un pulsante, oppure trascinane uno sulla cartella dalla pagina.')), g.firstChild);
    g.classList.add('senza-tasti');
  }
  zona.hidden = false;
  segnaPunti();
}

function chiudiCartella() {
  vista.cartella = null;
  trova('cartella').hidden = true;
  trova('cartella').textContent = '';
  segnaPunti();
}

COSTRUISCI.tasti = (pagina, p) => {
  pagina.classList.add('griglia');
  pagina.dataset.pagina = p.id;
  riempiGriglia(pagina, p.tasti);
};

/* --- Volumi --- */

function creaVolume(r) {
  const nome = tr(r.nome); // solo "Suoni di sistema" ha una traduzione
  const principale = r.dove === 'uscita principale'; // il volume di tutto il PC: in cima, più grande
  const riga = crea('section');
  const zittisci = crea('button', 'zittisci');
  const corpo = crea('div', 'corpo');
  const testa = crea('div', 'testa');
  const titolo = crea('span', 'titolo', principale ? tr('Volume del PC') : nome);
  const valore = crea('span', 'valore');
  const c = crea('input');
  const v = { riga: riga, cursore: c, valore: valore, zittisci: zittisci, fino: 0,
    classe: principale ? 'riga principale' : 'riga' };
  let attesaInvio = null;

  zittisci.appendChild(r.logo ? creaLogo(r.logo) : creaIcona('audio'));
  if (r.logo) { // sul logo un altoparlante dice che toccandolo si silenzia
    const audio = crea('span', 'audio');
    audio.appendChild(creaSegno('audio'));
    audio.appendChild(creaSegno('muto'));
    zittisci.appendChild(audio);
  }
  zittisci.addEventListener('click', () => { vibra(); manda({ volume: r.id, muto: true }); });
  titolo.appendChild(crea('span', 'dove', principale ? nome : tr(r.dove)));
  testa.appendChild(titolo);
  testa.appendChild(valore);
  c.type = 'range';
  c.min = 0;
  c.max = 100;
  c.setAttribute('aria-label', tr('Volume {nome}', { nome: nome }));
  seguiCursore(c, () => {
    // Mentre si trascina comanda il dito, non il valore che arriva dal PC.
    v.fino = Date.now() + 1500;
    scriviLivello(v, Number(c.value));
  }, () => {
    if (attesaInvio) return;
    attesaInvio = setTimeout(() => {
      attesaInvio = null;
      manda({ volume: r.id, livello: Number(c.value) });
    }, 60);
  });
  corpo.appendChild(testa);
  corpo.appendChild(c);
  riga.appendChild(zittisci);
  riga.appendChild(corpo);
  return v;
}

function scriviLivello(v, livello) {
  v.cursore.value = livello;
  v.cursore.style.setProperty('--pieno', livello + '%');
  v.valore.textContent = v.muto ? tr('muto') : livello + '%';
}

/* Ricrea le righe solo se cambia l'elenco: così un dito già appoggiato non le perde. */
function seCambia(pagina, righe, chiave, crea1, vuota) {
  const ordine = righe.map(chiave).join('|');
  if (pagina.dataset.ordine !== ordine || !pagina.elementi) {
    pagina.dataset.ordine = ordine;
    pagina.textContent = '';
    pagina.elementi = {};
    righe.forEach((r) => {
      pagina.elementi[r.id] = crea1(r);
      pagina.appendChild(pagina.elementi[r.id].riga);
    });
    if (!righe.length) pagina.appendChild(vuota());
  }
  return pagina.elementi;
}

AGGIORNA.volumi = (pagina, righe) => {
  // Con una sola uscita audio è inutile ripeterla su ogni programma.
  const uscite = righe.filter((r) => r.dove.indexOf('uscita') === 0).length;
  pagina.classList.toggle('una-uscita', uscite < 2);
  const volumi = seCambia(pagina, righe, (r) => r.id + r.nome + r.logo + r.dove, creaVolume,
    () => vuoto('audio', tr('Lettura dei volumi…')));
  righe.forEach((r) => {
    const v = volumi[r.id];
    v.muto = r.muto;
    v.riga.className = v.classe + (r.muto ? ' muto' : '');
    v.zittisci.setAttribute('aria-label', tr(r.muto ? 'Riattiva {nome}' : 'Silenzia {nome}', { nome: tr(r.nome) }));
    scriviLivello(v, Date.now() < v.fino ? Number(v.cursore.value) : r.livello);
  });
};

/* --- Volume a tutto schermo, tenendo premuto Audio --- */

const ALZA_ANCORA = 420, ALZA_OGNI = 110; // ms: tenendo premuto + o - il volume continua a muoversi
const VOLUME_RESTA = 10000; // ms senza tocchi, poi la schermata si chiude da sola
let mostraVolume = null; // scrive il livello nella schermata aperta

/* Due tasti grandi sopra la pagina, che si intravede sotto: toccarla chiude, come in ogni foglio. */
function foglioVolume() {
  chiudiFoglio();
  gesto = null; // il dito è ancora giù: se si sposta non deve cambiare pagina
  vibra(30);
  const foglio = trova('foglio');
  const livello = crea('div', 'livello');
  const numero = crea('p', 'numero');
  const linea1 = crea('div', 'linea-volume');
  const pieno = crea('i');
  linea1.appendChild(pieno);
  livello.appendChild(numero);
  livello.appendChild(linea1);
  livello.setAttribute('role', 'status');

  let ancora = null;
  const ferma = () => { clearTimeout(ancora); clearInterval(ancora); };
  let sparisce = null;
  const aspetta = () => { clearTimeout(sparisce); sparisce = setTimeout(chiudiFoglio, VOLUME_RESTA); };
  const tasti = [['meno', tr('Abbassa il volume'), -5], ['piu', tr('Alza il volume'), 5]].map(([segno, nome, passo]) => {
    const b = bottone('alza', '', () => {}, segno);
    b.setAttribute('aria-label', nome);
    const muovi = () => { aspetta(); vibra(8); manda({ alza: passo }); };
    b.addEventListener('pointerdown', () => {
      ferma();
      b.classList.add('premuto');
      muovi();
      ancora = setTimeout(() => { ancora = setInterval(muovi, ALZA_OGNI); }, ALZA_ANCORA);
    });
    ['pointerup', 'pointercancel'].forEach((tipo) => b.addEventListener(tipo, () => {
      ferma();
      b.classList.remove('premuto');
    }));
    return b;
  });
  [tasti[0], livello, tasti[1]].forEach((e) => foglio.appendChild(e));
  foglio.className = 'volume';
  foglio.hidden = false;
  alChiudere = () => { ferma(); clearTimeout(sparisce); mostraVolume = null; };
  aspetta();
  mostraVolume = (m) => {
    const si = m.livello !== null;
    foglio.classList.toggle('zitto', !si || m.muto);
    numero.textContent = !si ? tr('Questa uscita non si regola da qui') : m.muto ? tr('Muto') : m.livello + '%';
    numero.classList.toggle('spiega', !si);
    linea1.hidden = !si;
    pieno.style.width = (m.livello || 0) + '%';
    tasti.forEach((b) => { b.disabled = !si; });
    if (!si) ferma();
  };
  manda({ alza: 0 }); // solo per sapere a che punto è
}

/* --- Schede di Chrome --- */

const TINTE = ['#3b6fd4', '#0f8f86', '#b4541c', '#9a3fb5', '#b83255', '#4d7c2a', '#5b54c9', '#946a12'];

/* "Titolo - Sito" si divide in due righe; la lettera e il colore vengono dal sito. */
function dividi(titolo) {
  const parti = titolo.split(/\s[-–—|]\s/);
  const sito = parti.length > 1 ? parti.pop() : '';
  return { titolo: sito ? titolo.slice(0, titolo.lastIndexOf(sito)).replace(/\s[-–—|]\s$/, '') : titolo, sito: sito };
}

function creaScheda(r) {
  const riga = crea('div', 'scheda-web');
  const apri = crea('button', 'apri');
  const lettera = crea('span', 'lettera');
  const testi = crea('span', 'testi');
  const titolo = crea('span', 'nome-voce');
  const sito = crea('span', 'spiega');
  testi.appendChild(titolo);
  testi.appendChild(sito);
  apri.appendChild(lettera);
  apri.appendChild(testi);
  apri.addEventListener('click', () => { vibra(); manda({ scheda: r.id }); });
  riga.appendChild(apri);
  if (r.id.indexOf('finestra-') !== 0) {
    const x = bottone('tondo', '', () => { vibra(); manda({ scheda: r.id, chiudi: true }); }, 'chiudi');
    x.setAttribute('aria-label', tr('Chiudi la scheda'));
    riga.appendChild(x);
  }
  return { riga: riga, lettera: lettera, titolo: titolo, sito: sito };
}

COSTRUISCI.schede = (pagina) => {
  const comandi = crea('div', 'comandi');
  [['nuova', 'piu', tr('Nuova'), tr('Nuova scheda')], ['riapri', 'annulla', tr('Riapri'), tr('Riapri l\'ultima chiusa')],
    ['indietro', 'indietro', tr('Indietro'), tr('Pagina indietro')], ['avanti', 'avanti', tr('Avanti'), tr('Pagina avanti')],
    ['ricarica', 'riavvia', tr('Ricarica'), tr('Ricarica la pagina')]].forEach(([comando, segno, nome, intero]) => {
    const b = bottone('', nome, () => { vibra(); manda({ browser: comando }); }, segno);
    b.setAttribute('aria-label', intero);
    comandi.appendChild(b);
  });
  pagina.appendChild(comandi);
  pagina.appendChild(crea('div', 'elenco-schede'));
};

AGGIORNA.schede = (pagina, righe) => {
  const elenco = pagina.querySelector('.elenco-schede');
  pagina.querySelectorAll('.comandi button').forEach((b) => { b.disabled = !righe.length; }); // senza Chrome non farebbero nulla
  const finestre = new Set(righe.map((r) => r.finestra)).size;
  const schede = seCambia(elenco, righe, (r) => r.id, creaScheda,
    () => vuoto('schede', tr('Nessuna scheda aperta. Quando apri Chrome sul PC le trovi qui.')));
  righe.forEach((r) => {
    const s = schede[r.id];
    const d = dividi(r.titolo);
    const chi = d.sito || d.titolo;
    s.titolo.textContent = d.titolo;
    s.sito.textContent = [d.sito, finestre > 1 ? tr('finestra {n}', { n: r.finestra }) : '', r.suono ? tr('audio') : ''].filter(Boolean).join(' · ');
    s.lettera.textContent = (chi.match(/[\p{L}\p{N}]/u) || ['·'])[0].toUpperCase();
    let somma1 = 0;
    for (let i = 0; i < chi.length; i++) somma1 += chi.charCodeAt(i);
    s.lettera.style.backgroundColor = TINTE[somma1 % TINTE.length];
    s.riga.className = r.attiva ? 'scheda-web attiva' : 'scheda-web';
  });
};

/* --- Indicatori e temperature --- */

let storia = {}; // ultimi valori di ogni indicatore: li tiene il PC
const PUNTI = 60;

function linea(id, percento) {
  const s = storia[id] || [];
  const massimo = percento === null ? Math.max(60, Math.max.apply(null, s) * 1.2) : 100;
  const punti = s.map((v, i) => (PUNTI - s.length + i) + ',' + (30 - (v / massimo) * 28).toFixed(1));
  if (punti.length < 2) return '';
  return 'M' + punti.join('L');
}

function creaIndicatore(r) {
  const riga = crea('section', 'indicatore');
  const capo = crea('div', 'capo');
  capo.appendChild(creaIcona(r.icona));
  capo.appendChild(crea('span', 'nome', r.nome));
  const valore = crea('p', 'gradi');
  const numero = crea('span');
  valore.appendChild(numero);
  valore.appendChild(crea('small', '', r.unita));
  const dettaglio = crea('p', 'spiega');
  const grafico = crea('div', 'grafico');
  grafico.innerHTML = '<svg viewBox="0 0 59 30" preserveAspectRatio="none" aria-hidden="true"><path class="area"/><path class="linea"/></svg>';
  [capo, valore, dettaglio, grafico].forEach((e) => riga.appendChild(e));
  return { riga: riga, numero: numero, dettaglio: dettaglio, linea: grafico.querySelector('.linea'), area: grafico.querySelector('.area') };
}

COSTRUISCI.temperature = (pagina) => {
  pagina.appendChild(crea('div', 'indicatori'));
  pagina.appendChild(crea('div', 'gradi-elenco'));
};

AGGIORNA.carichi = (pagina, righe) => {
  const zona = pagina.querySelector('.indicatori');
  const elementi = seCambia(zona, righe, (r) => r.id, creaIndicatore, () => vuoto('indicatori', tr('Lettura dei sensori…')));
  righe.forEach((r) => {
    const e = elementi[r.id];
    const d = linea(r.id, r.percento);
    e.numero.textContent = r.valore;
    e.dettaglio.textContent = r.dettaglio;
    e.riga.classList.toggle('alto', r.percento !== null && r.percento >= 90);
    e.linea.setAttribute('d', d);
    e.area.setAttribute('d', d && d + 'V30H' + d.slice(1).split(',')[0] + 'Z');
  });
};

function creaTermometro(r) {
  const riga = crea('section');
  const testi = crea('span', 'testi');
  const t = { riga: riga, dettaglio: crea('span', 'spiega'), gradi: crea('span', 'gradi'), scala: crea('span', 'scala'), pieno: crea('i') };
  t.scala.appendChild(t.pieno);
  testi.appendChild(crea('span', 'nome-voce', r.nome));
  testi.appendChild(t.dettaglio);
  [creaIcona(r.icona), testi, t.gradi, t.scala].forEach((e) => riga.appendChild(e));
  return t;
}

AGGIORNA.temperature = (pagina, righe) => {
  righe.forEach((r, i) => { r.id = i; }); // due dischi possono avere lo stesso nome
  const elementi = seCambia(pagina.querySelector('.gradi-elenco'), righe, (r) => r.nome + r.icona, creaTermometro,
    () => vuoto('termometro', tr('Lettura delle temperature…')));
  righe.forEach((r) => {
    const t = elementi[r.id];
    t.riga.className = 'termometro ' + r.stato;
    t.dettaglio.textContent = r.dettaglio;
    t.gradi.textContent = r.gradi === null ? tr('n.d.') : r.gradi + '°';
    t.scala.hidden = r.gradi === null;
    t.pieno.style.width = Math.max(2, Math.min(100, (r.gradi - 20) / 0.8)) + '%';
  });
};

function aggiorna(tipo, righe) {
  const classe = tipo === 'carichi' ? 'temperature' : tipo;
  pagine.querySelectorAll('.pagina.' + classe).forEach((p) => AGGIORNA[tipo](p, righe));
}

/* --- Testata --- */

function dueCifre(n) { return (n < 10 ? '0' : '') + n; }

function disegnaTestata() {
  const p = vista.pagine[vista.attuale];
  const zona = trova('info');
  const azioni = trova('azioni-modifica');
  trova('titolo').textContent = modifica.attiva ? tr('Modifica') : p ? p.nome : '';
  zona.hidden = modifica.attiva;
  azioni.hidden = !modifica.attiva;
  if (modifica.attiva) {
    azioni.textContent = '';
    const nuovo = bottone('tondo', '', () => { vibra(); foglioNuovo(); }, 'piu');
    nuovo.setAttribute('aria-label', tr('Aggiungi'));
    azioni.appendChild(nuovo);
    azioni.appendChild(bottone('piccolo primario', tr('Fine'), () => { vibra(); chiudiModifica(); }));
    return;
  }
  zona.textContent = '';
  const i = vista.info;
  if (i.cpu) {
    const caldo = i.cpu >= 75 ? ' caldo' : '';
    zona.appendChild(creaSegno('termometro'));
    zona.lastChild.className += caldo;
    zona.appendChild(crea('span', caldo, i.cpu + '°'));
  }
  if (i.via) {
    const segno = creaSegno(i.via === 'cavo' ? 'cavo' : 'wifi');
    segno.setAttribute('aria-label', tr('Collegato via {via}', { via: tr(i.via) }));
    zona.appendChild(segno);
  }
  if (i.batteria !== null && i.batteria !== undefined) {
    zona.appendChild(crea('span', i.batteria <= 15 ? 'caldo' : '', i.batteria + '%'));
  }
  const ora = new Date();
  zona.appendChild(crea('b', '', ora.getHours() + ':' + dueCifre(ora.getMinutes())));
}
/* L'orologio si ridisegna una volta al minuto, allo scatto. */
(function orologio() {
  setTimeout(() => {
    if (!modifica.attiva && !document.hidden) disegnaTestata();
    orologio();
  }, 60050 - Date.now() % 60000);
})();

/* --- Pagine --- */

/* La posizione si misura in pagine: 2.5 è a metà fra la terza e la quarta. Con il giro
   infinito può uscire dall'elenco: ogni pagina si mette allora dalla parte più vicina. */
let posizione = 0;

function disponi(nuova) {
  const quante = pagine.children.length;
  posizione = nuova;
  pagine.style.transform = 'translateX(' + (-100 * nuova) + '%)';
  Array.prototype.forEach.call(pagine.children, (p, i) => {
    const giri = opzioni.infinito ? Math.round((nuova - i) / quante) : 0;
    const posto = giri ? 'translateX(' + (giri * quante * 100) + '%)' : '';
    if (p.style.transform !== posto) p.style.transform = posto;
    p.distante = Math.abs(i + giri * quante - nuova);
  });
}

/* Solo le pagine vicine restano disegnate: le altre peserebbero sulla memoria dei telefoni più vecchi. Si sceglie
   da fermi, e due per lato: farlo mentre scorrono vuol dire disegnarle in quel momento, a scatti. */
function scegliVicine() {
  Array.prototype.forEach.call(pagine.children, (p) => p.classList.toggle('lontana', p.distante > 2.5));
}

function limita(p) {
  const ultima = pagine.children.length - 1;
  return opzioni.infinito ? p : Math.max(0, Math.min(p, ultima));
}

/* Porta la posizione dentro l'elenco: da fermi non cambia nulla di ciò che si vede. */
function assesta() {
  const quante = pagine.children.length;
  pagine.classList.remove('anima');
  if (posizione < 0 || posizione > quante - 1) disponi(((posizione % quante) + quante) % quante);
  scegliVicine();
  const arrivati = daMostrare;
  daMostrare = {};
  Object.keys(arrivati).forEach((tipo) => aggiorna(tipo, arrivati[tipo]));
}

/* I dati che arrivano mentre le pagine scorrono aspettano la fine: ridisegnare farebbe scattare. */
let daMostrare = {};
function appenaFermo(tipo, righe) {
  delete daMostrare[tipo];
  if (pagine.classList.contains('anima') || (gesto && gesto.asse)) daMostrare[tipo] = righe;
  else aggiorna(tipo, righe);
}

/* Il PC manda volumi, temperature e schede solo a chi li guarda, e a schermo spento quasi niente. */
function diCosaVedo() {
  const p = vista.pagine[vista.attuale];
  if (p) manda({ vedo: document.hidden ? '' : p.tipo });
}
document.addEventListener('visibilitychange', () => {
  diCosaVedo();
  if (document.hidden) return;
  controllaFilo();
  if (!modifica.attiva) disegnaTestata();
});

function segnaPagina(indice) {
  vista.attuale = indice;
  if (vista.novita === indice) vista.novita = -1;
  segnaBarra();
  const p = vista.pagine[indice];
  sessionStorage.setItem('pagina', p.id);
  if (modifica.attiva && p.tipo !== 'tasti') chiudiModifica();
  disegnaTestata();
  segnaPunti();
  diCosaVedo();
}

/* Gli schermi del PC che si possono aprire: "copia" per ogni monitor vero, "aggiuntivo" per quello che esiste solo
   per il telefono. Li mostra l'app: nel browser, o con un'app vecchia, nessuno. */
function schermi() {
  return window.Telefono && window.Telefono.schermo ? vista.info.schermi || [] : [];
}

/* Le parole sono quelle di Windows: chi duplica vede lo stesso monitor, chi aggiunge ne ha uno in più. */
function nomeSchermo(n) {
  if (schermi()[n] === 'aggiuntivo') return tr('Schermo aggiuntivo');
  return schermi().filter((tipo) => tipo === 'copia').length > 1 ? tr('Duplica monitor {n}', { n: n + 1 }) : tr('Duplica monitor');
}

/* Nella barra stanno al massimo cinque voci, con il nome: le prime quattro pagine di config.yaml
   (si riordinano dal telefono, vedi foglioOrdine) e "Altro" con le restanti e gli schermi del PC. Durante la modifica ci sono solo le pagine con i pulsanti, così
   se ne può trascinare uno su ognuna. */
const VOCI = 5;

function inBarra() {
  const indici = vista.pagine.map((p, i) => i);
  if (modifica.attiva) return indici.filter((i) => vista.pagine[i].tipo === 'tasti');
  return indici.length + (schermi().length ? 1 : 0) > VOCI ? indici.slice(0, VOCI - 1) : indici;
}

const nomeBreve = (nome) => (nome.length > 11 ? nome.split(' ')[0] : nome);

function linguetta(nome, segno, azione) {
  const l = bottone('linguetta', '', () => { vibra(10); azione(); }, segno);
  l.appendChild(crea('span', 'scritta', nomeBreve(nome)));
  l.setAttribute('aria-label', nome);
  if (!modifica.attiva) tieniPremuto(l, foglioOrdine);
  barra.appendChild(l);
  return l;
}

function disegnaBarra() {
  const indici = inBarra();
  barra.textContent = '';
  indici.forEach((i) => {
    linguetta(vista.pagine[i].nome, vista.pagine[i].icona, () => vaiA(i, true)).dataset.indice = i;
  });
  if (!modifica.attiva && (indici.length < vista.pagine.length || schermi().length)) {
    linguetta(tr('Altro'), 'altro', foglioAltro).id = 'altro';
  }
  segnaBarra();
}

/* Accende la voce della pagina che si guarda; il pallino segnala un avviso di Claude non visto. */
function segnaBarra() {
  const voci = Array.from(barra.children);
  const voce1 = (indice) => voci.find((v) => v.dataset.indice === String(indice)) || trova('altro');
  const qui = voce1(vista.attuale);
  const nuova = vista.novita < 0 ? null : voce1(vista.novita);
  voci.forEach((v) => {
    v.classList.toggle('attiva', v === qui);
    v.classList.toggle('novita', v === nuova);
    v.setAttribute('aria-current', v === qui ? 'page' : 'false');
  });
}

function creaTessera(nome, icona, segni) {
  const t = crea('button', 'tessera' + segni);
  t.appendChild(creaIcona(icona));
  t.appendChild(crea('span', 'scritta', nome));
  return t;
}

function foglioAltro() {
  const barra1 = inBarra();
  apriFoglio(tr('Altro'), (corpo) => {
    let mosaico;
    const zona = (titolo, classe) => {
      if (schermi().length) corpo.appendChild(crea('h3', '', titolo));
      mosaico = crea('div', 'mosaico ' + classe);
      corpo.appendChild(mosaico);
    };
    const tessera = (nome, icona, segni, azione) => {
      const t = creaTessera(nome, icona, segni);
      tieniPremuto(t, foglioOrdine);
      t.addEventListener('click', () => {
        vibra(10);
        chiudiFoglio();
        azione();
      });
      mosaico.appendChild(t);
      return t;
    };
    zona(tr('Pagine'), '');
    vista.pagine.forEach((p, i) => {
      if (barra1.indexOf(i) >= 0) return;
      tessera(p.nome, p.icona, (i === vista.attuale ? ' scelto' : '') + (i === vista.novita ? ' novita' : ''), () => {
        const ora = vista.pagine.findIndex((x) => x.id === p.id); // config.yaml può essere cambiato
        if (ora >= 0) vaiA(ora, false);
      });
    });
    if (schermi().length) zona(tr('Schermi del PC'), 'schermi');
    schermi().forEach((tipo, n) => {
      const copia = tipo === 'copia';
      tessera(nomeSchermo(n), copia ? 'duplica' : 'schermo_aggiunto', '', () => window.Telefono.schermo(n + 1))
        .lastChild.appendChild(crea('span', 'spiega', copia ? tr('Vedi e tocchi lo stesso monitor') : tr('Spazio in più per le finestre')));
    });
    trova('foglio').className = 'largo';
    nelTitolo(bottone('piccolo', tr('Guida'), () => { vibra(); foglioGuida(); }));
    nelTitolo(bottone('piccolo', tr('Riordina'), () => { vibra(); foglioOrdine(); }));
  });
}

/* indice può essere -1 o oltre l'ultima: con il giro infinito si prosegue dall'altra parte. */
function vaiA(indice, anima) {
  const quante = pagine.children.length;
  if (!quante) return;
  const meta = limita(indice);
  if (vista.cartella) chiudiCartella();
  const corta = anima && Math.abs(meta - posizione) <= 1 && meta !== posizione;
  pagine.classList.toggle('anima', corta);
  disponi(meta);
  if (!corta) assesta();
  segnaPagina(((meta % quante) + quante) % quante);
}
pagine.addEventListener('transitionend', (e) => { if (e.target === pagine) assesta(); });

function creaPagine(m) {
  const cartella = vista.cartella;
  const vecchia = pagine.children[vista.attuale];
  const scorrimento = vecchia ? vecchia.scrollTop : 0;
  const schermata = vecchia ? vecchia.schermata : 0;
  vista.pagine = m.pagine;
  vista.mac = m.sistema === 'macos';
  vista.lingua = m.lingua; // null: nessuno l'ha ancora scelta
  vista.info = m.info || {};
  vista.tasti = {};
  storia = m.carichi.storia;
  m.pagine.forEach((p) => p.tasti.forEach((t) => {
    vista.tasti[t.id] = t;
    (t.tasti || []).forEach((d) => { vista.tasti[d.id] = d; });
  }));
  presa = null;
  if (claude.visto === null) arrivaClaude(m.claude); // solo i dati: gli avvisi vecchi non suonano
  pagine.textContent = '';
  vista.novita = -1;
  m.pagine.forEach((p, i) => {
    const pagina = crea('section', 'pagina ' + p.tipo);
    pagina.setAttribute('aria-label', p.nome);
    COSTRUISCI[p.tipo] && COSTRUISCI[p.tipo](pagina, p);
    if (AGGIORNA[p.tipo]) AGGIORNA[p.tipo](pagina, p.righe);
    if (p.tipo === 'temperature') AGGIORNA.carichi(pagina, m.carichi.righe);
    pagine.appendChild(pagina);
  });
  disegnaBarra();
  const salvata = m.pagine.findIndex((p) => p.id === sessionStorage.getItem('pagina'));
  vaiA(salvata < 0 ? vista.attuale : salvata, false);
  const unita = modifica.unito && Object.keys(vista.tasti).find((id) =>
    (vista.tasti[id].tasti || []).some((d) => d.id === modifica.unito));
  modifica.unito = null;
  if (cartella || unita) apriCartella(unita || cartella);
  else if (griglia() && griglia().classList.contains('schermate')) fissaSchermata(griglia(), schermata);
  else if (pagine.children[vista.attuale]) pagine.children[vista.attuale].scrollTop = scorrimento;
  if (modifica.creato && griglia()) mostraUltimo(griglia());
  modifica.creato = false;
  segnaPunti();
  if (vista.ordine) vista.ordine();
  if (claude.daAprire) window.apriClaude();
}

COSTRUISCI.volumi = () => {};

/* Swipe orizzontale: una pagina per gesto, anche dalle due barre e dai bordi del trackpad.
   Cursori, trackpad, tastiera e scorrimento verticale restano liberi. Il gesto
   verticale è guidato da qui solo con la lista "infinita" o "a schermate" (otto tasti per volta). */
let gesto = null;

function inizioGesto(e) {
  if (gesto && gesto.asse) return; // un secondo dito non interrompe lo swipe
  if (corre) { // il dito ferma la lista che corre: non è un tocco sul tasto che passava
    cancelAnimationFrame(inerzia);
    corre = false;
    const tasto = e.target.closest('.tasto, .aggiungi');
    if (tasto) tasto.dataset.tenuto = 'si';
  }
  if (scatto && Math.abs(scatto.resto) > 30) { // idem, se non è quasi arrivata
    const tasto = e.target.closest('.tasto, .aggiungi');
    if (tasto) tasto.dataset.tenuto = 'si';
  }
  const nogesti = e.target.closest('.nogesti');
  const pad = Boolean(e.target.closest('.pad'));
  const libero = e.touches.length === 1 && e.target.tagName !== 'INPUT' && !modifica.attiva && (!nogesti || pad);
  const g = e.target.closest('.griglia.guidata');
  gesto = libero ? {
    x: e.touches[0].clientX, y: e.touches[0].clientY, dx: 0, dy: 0, ora: Date.now(), asse: '',
    da: posizione, pad: pad, lista: g, alto: g ? g.scrollTop : 0, spinta: 0, ultimo: 0, istante: 0
  } : null;
}

function seguiGesto(e) {
  if (!gesto || modifica.attiva || (gesto.pad && !vista.daBordo)) return;
  gesto.dx = e.touches[0].clientX - gesto.x;
  gesto.dy = e.touches[0].clientY - gesto.y;
  if (!gesto.asse) {
    const verticale = Math.abs(gesto.dy) > Math.abs(gesto.dx);
    if (Math.max(Math.abs(gesto.dx), Math.abs(gesto.dy)) < 12) return;
    if (verticale ? !gesto.lista : vista.cartella) { gesto = null; return; }
    gesto.asse = verticale ? 'y' : 'x';
    if (scatto && !verticale) { fissaSchermata(scatto.g, scatto.g.schermata); }
    if (!verticale) { assesta(); gesto.da = posizione; }
    if (verticale && gesto.lista.classList.contains('schermate')) { // da qui, senza saltare i primi pixel
      gesto.y = e.touches[0].clientY;
      gesto.dy = 0;
      gesto.alto = gesto.lista.y;
    }
    scatto = null;
  }
  if (gesto.asse === 'y') {
    const ora = performance.now();
    if (gesto.istante) {
      const v = (gesto.ultimo - gesto.dy) / Math.max(ora - gesto.istante, 4);
      gesto.spinta = gesto.spinta * 0.4 + v * 0.6;
    }
    gesto.ultimo = gesto.dy;
    gesto.istante = ora;
    if (gesto.lista.classList.contains('schermate')) tiraSchermata(gesto.lista, gesto.alto - gesto.dy);
    else portaLista(gesto.lista, gesto.alto - gesto.dy);
    return;
  }
  const voluta = gesto.da - gesto.dx / pagine.clientWidth;
  // Oltre il bordo si tira come un elastico.
  disponi(limita(voluta) + (voluta - limita(voluta)) / 4);
}

function fineGesto() {
  const g = gesto;
  gesto = null;
  if (!g || !g.asse) return;
  if (g.asse === 'y') {
    const spinta = performance.now() - g.istante < 80 ? g.spinta : 0; // fermo prima di lasciare: nessuna
    if (g.lista.classList.contains('schermate')) lasciaSchermata(g.lista, spinta);
    else if (spinta) lancia(g.lista, Math.max(-4, Math.min(spinta, 4)));
    return;
  }
  const veloce = Math.abs(g.dx) > 40 && Date.now() - g.ora < 300;
  const passo = veloce || Math.abs(g.dx) > pagine.clientWidth / 4 ? (g.dx < 0 ? 1 : -1) : 0;
  vaiA(Math.round(g.da) + passo, true);
}

[pagine, trova('testata'), barra, trova('cartella')].forEach((zona) => {
  zona.addEventListener('touchstart', inizioGesto, { passive: true });
  zona.addEventListener('touchmove', seguiGesto, { passive: true });
  zona.addEventListener('touchend', fineGesto);
  zona.addEventListener('touchcancel', fineGesto);
});

document.addEventListener('contextmenu', (e) => e.preventDefault());

/* Tasto Indietro di Android: vero se c'era qualcosa da chiudere (lo chiede l'app). */
window.indietro = () => {
  if (!trova('foglio').hidden) chiudiFoglio();
  else if (vista.cartella) chiudiCartella();
  else if (modifica.attiva) chiudiModifica();
  else return false;
  return true;
};

/* --- Conto alla rovescia dello spegnimento --- */

let contoAperto = false;
function mostraConto(m) {
  if (!m.secondi) {
    if (contoAperto) chiudiFoglio();
    return;
  }
  if (!contoAperto) {
    apriPopup(m.nome, (corpo) => {
      corpo.appendChild(crea('p', 'conto'));
      corpo.appendChild(bottone('grande', tr('Annulla'), () => manda({ annulla: true })));
    }, () => { contoAperto = false; manda({ annulla: true }); });
    contoAperto = true;
  }
  trova('foglio').querySelector('.conto').textContent = m.secondi;
  vibra(40);
}

/* --- Collegamento --- */

// Quando il PC torna si ricarica la pagina: il token cambia a ogni avvio.
function riprova() {
  setTimeout(() => {
    // Anche questa richiesta può finire su un canale morto: dopo un po' si lascia e se ne apre un altro.
    const ferma = new AbortController();
    const scade = setTimeout(() => ferma.abort(), 4000);
    fetch('/vivo', { cache: 'no-store', signal: ferma.signal }).then((r) => {
      clearTimeout(scade);
      if (r.ok) location.reload(); else riprova();
    }, () => { clearTimeout(scade); riprova(); });
  }, 1500);
}

const ws = new WebSocket('ws://' + location.host + '/ws', ['pulsantiera', TOKEN]);
manda = (messaggio) => {
  if (ws.readyState === WebSocket.OPEN) ws.send(JSON.stringify(messaggio));
};

/* Mentre il telefono dorme via Wi-Fi il PC può chiudere questo canale senza che qui si sappia: l'app vede il PC, che
   risponde su un altro canale, ma i tocchi vanno persi. Perciò allo sblocco, e al tocco dopo un silenzio, si chiede
   un'eco: se non arriva ci si ricollega. */
const SILENZIO = 5000, ATTESA_ECO = 3000;
let conosceEco = false; // una pulsantiera avviata prima di un aggiornamento non risponderebbe
let sentito = 0;
let attesaEco = null;
function controllaFilo() {
  if (!conosceEco || attesaEco || ws.readyState !== WebSocket.OPEN) return;
  manda({ eco: true });
  attesaEco = setTimeout(() => {
    attesaEco = null;
    if (document.hidden) return; // riaddormentato prima della risposta: si ricontrolla allo sblocco
    conosceEco = false;
    ws.onclose = null; // su un canale morto arriverebbe troppo tardi
    ws.close();
    trova('attesa').hidden = false;
    riprova();
  }, ATTESA_ECO);
}
document.addEventListener('pointerdown', () => { if (Date.now() - sentito > SILENZIO) controllaFilo(); }, true);

ws.onmessage = (evento) => {
  const m = JSON.parse(evento.data);
  sentito = Date.now();
  clearTimeout(attesaEco);
  attesaEco = null;
  if (m.tipo === 'pagine') {
    conosceEco = m.eco === true;
    if (m.lingua && m.lingua !== LINGUA) { location.reload(); return; } // scelta adesso: tutti i testi cambiano
    creaPagine(m);
    if (m.lingua === null) chiediLingua();
    else if (m.lingua && window.Telefono && window.Telefono.lingua) window.Telefono.lingua(m.lingua);
    if (window.Telefono && m.mac) window.Telefono.ricordaPc(m.mac);
    trova('attesa').hidden = true;
  } else if (m.tipo === 'stato') {
    const t = vista.tasti[m.id];
    if (!t) return;
    t.stato = m.stato;
    t.dettaglio = m.dettaglio;
    document.querySelectorAll('.tasto[data-id="' + m.id + '"]').forEach((e) => mostra(e, t));
  } else if (m.tipo === 'logo') {
    const t = vista.tasti[m.id];
    if (!t) return;
    t.logo = m.logo;
    t.icona = null;
    document.querySelectorAll('.tasto[data-id="' + m.id + '"]').forEach((e) => e.replaceChild(creaLogo(m.logo), e.firstChild));
  } else if (m.tipo === 'scheda_davanti') {
    if (quandoArriva) quandoArriva(m);
  } else if (m.tipo === 'info') {
    const prima = String(schermi());
    vista.info = m;
    if (modifica.attiva) return;
    disegnaTestata();
    if (String(schermi()) !== prima) disegnaBarra();
  } else if (m.tipo === 'claude') {
    arrivaClaude(m);
  } else if (m.tipo === 'avviso') {
    avvisa(m.testo);
  } else if (m.tipo === 'volume') {
    if (mostraVolume) mostraVolume(m);
  } else if (m.tipo === 'conto') {
    mostraConto(m);
  } else if (m.tipo === 'catalogo') {
    catalogo = m;
    if (quandoArriva) quandoArriva(m);
  } else if (AGGIORNA[m.tipo]) {
    if (m.storia) storia = m.storia;
    appenaFermo(m.tipo, m.righe);
  }
};
/* Solo l'app conosce la batteria del telefono: via Wi-Fi il PC non può chiederla. */
function mandaBatteria() {
  if (!window.Telefono || !window.Telefono.batteria) return;
  const b = window.Telefono.batteria().split(' ').map(Number);
  manda({ batteria: { gradi: b[0], livello: b[1] } });
}
ws.onopen = mandaBatteria;
setInterval(mandaBatteria, 60000);

ws.onclose = () => {
  trova('attesa').hidden = false;
  riprova();
};
