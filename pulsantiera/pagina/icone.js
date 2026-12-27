/* Icone dei tasti: [colore della piastrella, disegno 24x24 a tratto].
   I nomi devono essere gli stessi di ICONE in configurazione.py (lo controlla un test).
   Alcuni disegni vengono da Lucide (lucide.dev): vedi licenze/Lucide.txt. */
var ICONE = {
  telecamera: ['#2f6fed', '<rect x="2" y="6" width="13" height="12" rx="2.5"/><path d="m15 11 6-3.5v9L15 13"/>'],
  microfono: ['#8b5cf6', '<rect x="9" y="2" width="6" height="12" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v4M8 22h8"/>'],
  audio: ['#0ea5a4', '<path d="M11 5 6.5 8.5H3v7h3.5L11 19z"/><path d="M15 9a4.2 4.2 0 0 1 0 6M18 6a8.5 8.5 0 0 1 0 12"/>'],
  play: ['#ec4899', '<path d="M4 5.5v13l8.5-6.5z"/><path d="M16.5 5.5v13M20.5 5.5v13"/>'],
  annulla: ['#64748b', '<path d="M9 14 4 9l5-5"/><path d="M4 9h10.5a5.5 5.5 0 0 1 0 11H11"/>'],
  taglia: ['#f97316', '<circle cx="6" cy="6" r="3"/><circle cx="6" cy="18" r="3"/><path d="M20 4 8.1 15.9M14.5 14.5 20 20M8.1 8.1 12 12"/>'],
  copia: ['#3b82f6', '<rect x="8" y="8" width="13" height="13" rx="2.5"/><path d="M4.5 16A2 2 0 0 1 3 14V5a2 2 0 0 1 2-2h9a2 2 0 0 1 2 1.5"/>'],
  incolla: ['#22a559', '<rect x="8" y="2" width="8" height="4" rx="1.2"/><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/><path d="M12 10v7M9 14.2l3 3 3-3"/>'],
  cattura: ['#d946a6', '<path d="M3 8V5a2 2 0 0 1 2-2h3M16 3h3a2 2 0 0 1 2 2v3M21 16v3a2 2 0 0 1-2 2h-3M8 21H5a2 2 0 0 1-2-2v-3"/><circle cx="12" cy="12" r="3.5"/>'],
  blocca: ['#b45309', '<rect x="4" y="11" width="16" height="10" rx="2.5"/><path d="M8 11V7a4 4 0 0 1 8 0v4M12 15v2"/>'],
  terminale: ['#52627a', '<path d="m5 7 5 5-5 5M12.5 17H19"/>'],
  test: ['#7c3aed', '<path d="M9 3h6M10 3v6l-5.3 9A2 2 0 0 0 6.4 21h11.2a2 2 0 0 0 1.7-3L14 9V3M7.5 15h9"/>'],
  controllo: ['#0891b2', '<path d="M20 6 9 17l-5-5"/>'],
  pacchetto: ['#a16207', '<path d="m12 3 8.5 4.7v8.6L12 21l-8.5-4.7V7.7z"/><path d="M3.5 7.7 12 12.4l8.5-4.7M12 12.4V21"/>'],
  internet: ['#2563eb', '<circle cx="12" cy="12" r="9.5"/><path d="M2.5 12h19M12 2.5a14.5 14.5 0 0 1 0 19 14.5 14.5 0 0 1 0-19"/>'],
  attivita: ['#059669', '<path d="M22 12h-4l-3 8L9 4l-3 8H2"/>'],
  avvia: ['#475569', '<path d="m13 2-9 12h7l-1 8 9-12h-7z"/>'],
  cpu: ['#4f46e5', '<rect x="5" y="5" width="14" height="14" rx="2"/><rect x="9" y="9" width="6" height="6" rx="1"/><path d="M9 2v3M15 2v3M9 19v3M15 19v3M2 9h3M2 15h3M19 9h3M19 15h3"/>'],
  gpu: ['#dc2626', '<rect x="4" y="6" width="18" height="11" rx="2"/><path d="M2 4v16M8 17v3M12 17v3"/><circle cx="14.5" cy="11.5" r="2.8"/>'],
  disco: ['#0d9488', '<path d="M5.5 5.5 2.5 12v5a2 2 0 0 0 2 2h15a2 2 0 0 0 2-2v-5l-3-6.5A2 2 0 0 0 16.7 4.5H7.3a2 2 0 0 0-1.8 1z"/><path d="M2.5 12h19M6 15.5h.01M9.5 15.5h.01"/>'],
  telefono: ['#475569', '<rect x="6" y="2" width="12" height="20" rx="2.5"/><path d="M11 18.5h2"/>'],
  griglia: ['#475569', '<rect x="3.5" y="3.5" width="7" height="7" rx="1.8"/><rect x="13.5" y="3.5" width="7" height="7" rx="1.8"/><rect x="3.5" y="13.5" width="7" height="7" rx="1.8"/><rect x="13.5" y="13.5" width="7" height="7" rx="1.8"/>'],
  casa: ['#475569', '<path d="M3 11 12 3.5 21 11"/><path d="M5.5 9.2V20h13V9.2M10 20v-5.5h4V20"/>'],
  strumenti: ['#64748b', '<path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.8-3.8a6 6 0 0 1-8 8l-6.9 6.9a2.1 2.1 0 0 1-3-3l6.9-6.9a6 6 0 0 1 8-8z"/>'],
  mouse: ['#be185d', '<rect x="6" y="2.5" width="12" height="19" rx="6"/><path d="M12 6.5v4"/>'],
  tastiera: ['#c2410c', '<rect x="2" y="5.5" width="20" height="13" rx="2.5"/><path d="M6 9.5h.01M10 9.5h.01M14 9.5h.01M18 9.5h.01M6 12.5h.01M10 12.5h.01M14 12.5h.01M18 12.5h.01M8.5 15.5h7"/>'],
  schede: ['#2563eb', '<path d="M3 9v9a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V9z"/><path d="M3 9V6a2 2 0 0 1 2-2h5l1.6 5M10.5 4H16l1.6 5"/>'],
  ram: ['#7c3aed', '<rect x="2.5" y="7" width="19" height="9" rx="1.8"/><path d="M6.5 10v3M10.2 10v3M13.8 10v3M17.5 10v3M5 16v2.5M9.5 16v2.5M14.5 16v2.5M19 16v2.5"/>'],
  indicatori: ['#0891b2', '<path d="M5 18.5a9 9 0 1 1 14 0"/><path d="m12 13.5 3.8-4.3"/><circle cx="12" cy="13.5" r="1.1"/>'],
  impostazioni: ['#64748b', '<path d="M4 7h8.5M18.5 7H20M4 17h1.5M11.5 17H20"/><circle cx="15.5" cy="7" r="2.8"/><circle cx="8.5" cy="17" r="2.8"/>'],
  spegni: ['#dc2626', '<path d="M12 3v8.5"/><path d="M17.8 6.8a8 8 0 1 1-11.6 0"/>'],
  riavvia: ['#ea580c', '<path d="M20 12a8 8 0 1 1-2.4-5.7L20 8.5"/><path d="M20 3.5v5h-5"/>'],
  sospendi: ['#4f46e5', '<path d="M20.5 14A8.5 8.5 0 1 1 10 3.5a7 7 0 0 0 10.5 10.5z"/>'],
  schermo: ['#0369a1', '<rect x="2.5" y="4" width="19" height="13" rx="2"/><path d="M8.5 21h7M12 17v4"/>'],
  duplica: ['#0369a1', '<rect x="2" y="8" width="14" height="9.5" rx="2"/><path d="M6 21h6M9 17.5V21M7.5 4H20a2 2 0 0 1 2 2v7a2 2 0 0 1-2 2"/>'],
  schermo_aggiunto: ['#7c3aed', '<rect x="2.5" y="4" width="19" height="13" rx="2"/><path d="M8.5 21h7M12 17v4M12 7.5v6M9 10.5h6"/>'],
  cartella: ['#ca8a04', '<path d="M3 6.5a2 2 0 0 1 2-2h4.2l2.3 2.7H19a2 2 0 0 1 2 2V17a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>'],
  precedente: ['#db2777', '<path d="M18.5 5.5v13L9 12zM5.5 5.5v13"/>'],
  successivo: ['#db2777', '<path d="M5.5 5.5v13L15 12zM18.5 5.5v13"/>'],
  volume_giu: ['#0f766e', '<path d="M11 5 6.5 8.5H3v7h3.5L11 19zM15.5 12h6"/>'],
  volume_su: ['#0f766e', '<path d="M11 5 6.5 8.5H3v7h3.5L11 19zM15.5 12h6M18.5 9v6"/>'],
  ripeti: ['#64748b', '<path d="m15 14 5-5-5-5"/><path d="M20 9H9.5a5.5 5.5 0 0 0 0 11H13"/>'],
  salva: ['#2563eb', '<path d="M5 3.5h11.5l4 4V19a1.8 1.8 0 0 1-1.8 1.8H5A1.8 1.8 0 0 1 3.2 19V5.3A1.8 1.8 0 0 1 5 3.5z"/><path d="M7.5 3.5V8h7V3.5M7 20.5v-7h10v7"/>'],
  cerca: ['#0891b2', '<circle cx="10.5" cy="10.5" r="6.5"/><path d="m15.5 15.5 5 5"/>'],
  stampa: ['#475569', '<path d="M7 8V3.5h10V8M7 17H4.8A1.8 1.8 0 0 1 3 15.2V9.8A1.8 1.8 0 0 1 4.8 8h14.4A1.8 1.8 0 0 1 21 9.8v5.4a1.8 1.8 0 0 1-1.8 1.8H17"/><path d="M7 14h10v6.5H7z"/>'],
  note: ['#ca8a04', '<path d="M14 3H6.5A1.5 1.5 0 0 0 5 4.5v15A1.5 1.5 0 0 0 6.5 21h11a1.5 1.5 0 0 0 1.5-1.5V8z"/><path d="M14 3v5h5M8.5 12.5h7M8.5 16.5h5"/>'],
  cuore: ['#e11d48', '<path d="M12 20.5S3.5 15.5 3.5 9.3A4.6 4.6 0 0 1 12 6.8a4.6 4.6 0 0 1 8.5 2.5c0 6.2-8.5 11.2-8.5 11.2z"/>'],
  stella: ['#d97706', '<path d="m12 3 2.7 5.8 6.3.8-4.6 4.4 1.2 6.3L12 17.2l-5.6 3.1 1.2-6.3L3 9.6l6.3-.8z"/>'],
  video: ['#dc2626', '<rect x="2.5" y="5" width="19" height="14" rx="2.5"/><path d="m10 9 5 3-5 3z"/>'],
  musica: ['#c026d3', '<circle cx="6.5" cy="17.5" r="3"/><circle cx="17.5" cy="15.5" r="3"/><path d="M9.5 17.5V6l11-2v11.5"/>'],
  foto: ['#16a34a', '<rect x="3" y="4" width="18" height="16" rx="2.5"/><circle cx="8.5" cy="9.5" r="1.8"/><path d="m4 18 5.5-5 4 3.5 3-2.5 4 3.5"/>'],
  finestra: ['#0369a1', '<rect x="3" y="4" width="13" height="10" rx="2"/><path d="M19 8.5a2 2 0 0 1 2 2V18a2 2 0 0 1-2 2H10a2 2 0 0 1-2-2v-.5M3 7.5h13"/>'],
  chiudi: ['#b91c1c', '<path d="M6 6l12 12M18 6 6 18"/>'],
  posta: ['#2563eb', '<rect x="3" y="5" width="18" height="14" rx="2.5"/><path d="m3.5 7.5 8.5 6 8.5-6"/>'],
  calendario: ['#ea580c', '<rect x="3.5" y="5" width="17" height="15.5" rx="2.5"/><path d="M3.5 10h17M8 3v4M16 3v4"/>'],
  chat: ['#0d9488', '<path d="M4 4.5h16A1.5 1.5 0 0 1 21.5 6v9.5a1.5 1.5 0 0 1-1.5 1.5H11l-5 4v-4H4A1.5 1.5 0 0 1 2.5 15.5V6A1.5 1.5 0 0 1 4 4.5z"/>'],
  codice: ['#3f5f94', '<path d="m8 7-5 5 5 5M16 7l5 5-5 5M13.5 5l-3 14"/>'],
  gioco: ['#7c3aed', '<rect x="2" y="7" width="20" height="11" rx="5.5"/><path d="M7 10.5v4M5 12.5h4M15.5 13.8h.01M18 11.2h.01"/>'],
  lavoro: ['#a16207', '<rect x="3" y="7.5" width="18" height="12.5" rx="2.5"/><path d="M8.5 7.5V5.5a1.5 1.5 0 0 1 1.5-1.5h4a1.5 1.5 0 0 1 1.5 1.5v2M3 13h18"/>']
};

/* Segni dei comandi della pagina: non si possono scegliere per un tasto. */
var SEGNI = {
  altro: '<circle cx="6" cy="6" r="2.2"/><circle cx="18" cy="6" r="2.2"/><circle cx="6" cy="18" r="2.2"/><circle cx="18" cy="18" r="2.2"/>',
  termometro: '<path d="M14.5 14V5a2.5 2.5 0 0 0-5 0v9a4.5 4.5 0 1 0 5 0z"/><path d="M12 9v8"/>',
  indietro: '<path d="M19 12H5M11 6l-6 6 6 6"/>',
  avanti: '<path d="M5 12h14M13 6l6 6-6 6"/>',
  piu: '<path d="M12 5v14M5 12h14"/>',
  meno: '<path d="M5 12h14"/>',
  chiudi: '<path d="M6.5 6.5l11 11M17.5 6.5l-11 11"/>',
  wifi: '<path d="M2.5 9.5a14 14 0 0 1 19 0M6 13.2a9 9 0 0 1 12 0M9.3 16.8a4 4 0 0 1 5.4 0M12 20h.01"/>',
  cavo: '<path d="M9 3v5M15 3v5M6.5 8h11v3.5a5.5 5.5 0 0 1-11 0zM12 17v4"/>',
  maiuscole: '<path d="M12 4 4.5 12H8.5v7h7v-7h4z"/>',
  cancella: '<path d="M8.5 5.5H20a1.5 1.5 0 0 1 1.5 1.5v10a1.5 1.5 0 0 1-1.5 1.5H8.5L2.5 12z"/><path d="m11.5 9.5 5 5M16.5 9.5l-5 5"/>',
  invio: '<path d="M20 5.5v6a2.5 2.5 0 0 1-2.5 2.5H4.5M9 9.5 4.5 14 9 18.5"/>',
  sotto: '<path d="m6 9 6 6 6-6"/>',
  su: '<path d="M12 19V5M6 11l6-6 6 6"/>',
  giu: '<path d="M12 5v14M6 13l6 6 6-6"/>',
  win: '<path d="M4 6.3 11 5.3v6.2H4zM13 5l7-1v7.5h-7zM4 13h7v6.2l-7-1zM13 13h7v7.5l-7-1z" fill="currentColor" stroke="none"/>',
  comando: '<path d="M9 9V6.5A2.5 2.5 0 1 0 6.5 9H9h6h2.5A2.5 2.5 0 1 0 15 6.5V9v6v2.5a2.5 2.5 0 1 0 2.5-2.5H15H9H6.5A2.5 2.5 0 1 0 9 17.5V15z"/>',
  opzione: '<path d="M3.5 6.5h5l7 11h5M14 6.5h6.5"/>',
  muto: '<path d="M11 5 6.5 8.5H3v7h3.5L11 19z"/><path d="m15.5 9.5 5 5M20.5 9.5l-5 5"/>',
  matita: '<path d="m4 20 1-4.5L16 4.5l3.5 3.5L8.5 19z"/>',
  cestino: '<path d="M4 6.5h16M9 6.5V4h6v2.5M6.5 6.5l1 13.5h9l1-13.5M10 10.5v6M14 10.5v6"/>',
  sposta: '<path d="M12 3v18M3 12h18M12 3 9.5 5.5M12 3l2.5 2.5M12 21l-2.5-2.5M12 21l2.5-2.5M3 12l2.5-2.5M3 12l2.5 2.5M21 12l-2.5-2.5M21 12l-2.5 2.5"/>'
};

function creaSegno(nome) {
  var segno = document.createElement('span');
  segno.className = 'segno';
  segno.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true">' + (SEGNI[nome] || ICONE[nome][1]) + '</svg>';
  return segno;
}

function creaIcona(nome) {
  var icona = ICONE[nome] || ICONE.avvia;
  var piastrella = document.createElement('span');
  piastrella.className = 'icona';
  piastrella.style.backgroundColor = icona[0];
  // Il disegno viene solo dall'elenco qui sopra, mai dai dati ricevuti.
  piastrella.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true">' + icona[1] +
    '<path class="barra" d="M3 3 21 21"/></svg>';
  return piastrella;
}

/* dopo: l'immagine si carica più tardi, vedi foglioCatalogo. */
function creaLogo(chiave, dopo) {
  var logo = document.createElement('img');
  logo.className = 'icona';
  logo.alt = '';
  logo.draggable = false;
  var indirizzo = '/logo/' + encodeURIComponent(chiave);
  if (dopo) logo.dataset.src = indirizzo; else logo.src = indirizzo;
  return logo;
}
