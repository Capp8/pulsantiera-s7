/* Il sito si legge anche senza questo file: qui ci sono solo il telefono da toccare e i pulsanti "Copia". */
'use strict';

/* --- Il telefono in apertura: schermate vere, con le zone che si possono toccare --- */

const telefono = document.querySelector('.telefono[data-nomi]');
if (telefono) {
  const nomi = JSON.parse(telefono.dataset.nomi);
  const schermo = telefono.querySelector('.schermo');
  const foto = schermo.querySelector('img');
  const cartella = foto.getAttribute('src').replace(/[^/]+$/, '');

  // Posizioni in percentuale dello schermo: sinistra, alto, larghezza, altezza.
  const BARRA = [['home', 0.6, 2, 10.8, 17], ['mouse', 0.6, 21.5, 10.8, 17], ['tastiera', 0.6, 41, 10.8, 17],
    ['schede', 0.6, 60.5, 10.8, 17], ['altro', 0.6, 80, 10.8, 18]];
  const ZONE = {
    altro: [['volumi', 20.6, 34, 13.5, 27.6], ['monitor', 35.7, 34, 13.6, 27.6], ['guida', 60.2, 11.4, 11.7, 12],
      ['home', 88.7, 11.4, 7, 12]],
    guida: [['altro', 88.7, 9.4, 7, 12]]
  };

  const apri = (nome, conFuoco) => {
    foto.src = cartella + nome + '.png';
    foto.alt = nomi[nome][1];
    schermo.querySelectorAll('.zona').forEach((z) => z.remove());
    (ZONE[nome] || BARRA).forEach(([meta, x, y, w, h]) => {
      const z = document.createElement('button');
      z.type = 'button';
      z.className = ZONE[nome] ? 'zona' : 'zona barra';
      z.setAttribute('aria-label', nomi[meta][0]);
      z.style.cssText = 'left:' + x + '%;top:' + y + '%;width:' + w + '%;height:' + h + '%';
      z.addEventListener('click', (e) => apri(meta, e.detail === 0)); // detail 0: premuto da tastiera
      schermo.appendChild(z);
    });
    if (conFuoco) schermo.querySelector('.zona').focus();
  };
  apri('home');

  // Le altre schermate si scaricano quando il telefono sta per essere toccato.
  telefono.addEventListener('pointerenter', () => {
    Object.keys(nomi).forEach((nome) => { new Image().src = cartella + nome + '.png'; });
  }, { once: true });
}

/* --- Copia dei comandi --- */

document.querySelectorAll('.comando').forEach((riquadro) => {
  const b = document.createElement('button');
  const [copia, copiato] = document.body.dataset.copia.split('|');
  b.type = 'button';
  b.className = 'copia';
  b.textContent = copia;
  b.addEventListener('click', () => {
    navigator.clipboard.writeText(riquadro.querySelector('code').textContent).then(() => {
      b.textContent = copiato;
      b.classList.add('fatto');
      setTimeout(() => { b.textContent = copia; b.classList.remove('fatto'); }, 1800);
    });
  });
  riquadro.appendChild(b);
});

/* --- Menu e collegamenti --- */

const menu = document.querySelector('.menu');
document.addEventListener('click', (e) => {
  if (menu.open && (e.target.closest('.menu a') || !e.target.closest('.menu'))) menu.open = false;
});

/* Un collegamento a una guida o a una domanda la apre. */
function apriMeta() {
  const meta = location.hash && document.getElementById(decodeURIComponent(location.hash.slice(1)));
  if (meta && meta.tagName === 'DETAILS') { meta.open = true; meta.scrollIntoView(); }
}
window.addEventListener('hashchange', apriMeta);
apriMeta();
