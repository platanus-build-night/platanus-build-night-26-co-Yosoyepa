/* ==========================================================================
   CloudPath — capa de pulido (se carga DESPUÉS de cloudpath.js, con defer)
   Boot loader, transiciones entre páginas, reveal on scroll y parallax del
   video de fondo. Sin dependencias; todo falla en silencio si falta algo.
   ========================================================================== */
(function () {
  'use strict';

  var reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  function $(sel, root) { return (root || document).querySelector(sel); }
  function $all(sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); }

  /* sessionStorage puede lanzar (file://, modo privado); se degrada a memoria */
  var memStore = {};
  function storeGet(key) {
    try { return window.sessionStorage.getItem(key); }
    catch (e) { return memStore[key] || null; }
  }
  function storeSet(key, value) {
    try { window.sessionStorage.setItem(key, value); }
    catch (e) { memStore[key] = value; }
  }
  function storeDel(key) {
    try { window.sessionStorage.removeItem(key); }
    catch (e) { delete memStore[key]; }
  }

  /* ─── boot loader: solo primera visita por sesión, máximo ~1100 ms ─────── */
  function initBoot() {
    if (!document.body || storeGet('cp-booted') === '1') return;
    storeSet('cp-booted', '1');

    var el = document.createElement('div');
    el.className = 'boot-loader';
    el.setAttribute('role', 'status');
    el.setAttribute('aria-label', 'Cargando CloudPath');
    el.innerHTML =
      '<img class="boot-loader-logo" src="assets/cloudpath-logo.svg" alt="">' +
      '<span class="boot-loader-bar" aria-hidden="true"><span class="boot-loader-bar-fill"></span></span>' +
      '<span class="boot-loader-status"></span>';
    document.body.appendChild(el);

    var statusEl = $('.boot-loader-status', el);
    var lines = [
      'estableciendo enlace con el mentor…',
      'sincronizando tu ruta de aprendizaje…',
      'enlace establecido'
    ];
    var li = 0;
    if (statusEl) statusEl.textContent = lines[0];
    var lineTimer = window.setInterval(function () {
      li += 1;
      if (statusEl && li < lines.length) statusEl.textContent = lines[li];
    }, 380);

    window.setTimeout(function () {
      window.clearInterval(lineTimer);
      el.classList.add('is-done');
      window.setTimeout(function () {
        if (el.parentNode) el.parentNode.removeChild(el);
      }, 420);
    }, reduceMotion ? 350 : 1100);
  }

  /* ─── transición entre páginas: velo de salida/entrada + barra hairline ── */
  var veil = null;
  var progress = null;

  function ensureChrome() {
    if (veil || !document.body) return;
    veil = document.createElement('div');
    veil.className = 'page-veil';
    veil.setAttribute('aria-hidden', 'true');
    progress = document.createElement('div');
    progress.className = 'nav-progress';
    progress.setAttribute('aria-hidden', 'true');
    document.body.appendChild(veil);
    document.body.appendChild(progress);
  }

  /* enlace interno .html de la misma carpeta (sin _blank, sin hash-only) */
  function isInternalPageLink(a, ev) {
    if (ev.defaultPrevented || ev.button !== 0) return false;
    if (ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey) return false;
    if (a.target === '_blank' || a.hasAttribute('download')) return false;
    var href = a.getAttribute('href') || '';
    if (!href || href.charAt(0) === '#') return false;
    var url;
    try { url = new URL(href, window.location.href); }
    catch (e) { return false; }
    if (url.origin !== window.location.origin) return false;
    if (!/\.html?$/i.test(url.pathname)) return false;
    var dirOf = function (p) { return p.slice(0, p.lastIndexOf('/') + 1); };
    if (dirOf(url.pathname) !== dirOf(window.location.pathname)) return false;
    /* misma página con solo hash: es scroll interno, no navegación */
    if (url.pathname === window.location.pathname && url.hash && !url.search) return false;
    return true;
  }

  function exitTo(href) {
    storeSet('cp-nav', '1');
    if (veil && progress && !reduceMotion) {
      veil.classList.add('is-active');
      progress.style.opacity = '1';
      progress.style.transform = 'scaleX(0.72)';
      /* fuerza un frame antes de cubrir para que la transición se vea */
      window.requestAnimationFrame(function () {
        window.requestAnimationFrame(function () {
          veil.classList.add('is-animating', 'is-covered');
        });
      });
    } else if (veil) {
      veil.classList.add('is-active', 'is-covered');
    }
    window.setTimeout(function () {
      window.location.href = href;
    }, reduceMotion ? 90 : 300);
  }

  function initVeilEntry() {
    var cameFromNav = storeGet('cp-nav') === '1';
    storeDel('cp-nav');
    if (!cameFromNav || !veil || !progress) return;

    /* entra cubierto (sin transición) y se retira con un sweep */
    veil.classList.add('is-active', 'is-covered');
    progress.style.transition = 'none';
    progress.style.opacity = '1';
    progress.style.transform = 'scaleX(1)';
    void progress.offsetWidth;
    progress.style.transition = '';

    var uncovered = false;
    var uncover = function () {
      if (uncovered) return;
      uncovered = true;
      veil.classList.add('is-animating');
      veil.classList.remove('is-covered');
      window.setTimeout(function () { progress.style.opacity = '0'; }, 200);
      window.setTimeout(function () {
        veil.classList.remove('is-active', 'is-animating', 'is-covered');
        progress.style.transform = 'scaleX(0)';
      }, reduceMotion ? 260 : 620);
    };
    window.requestAnimationFrame(function () {
      window.requestAnimationFrame(uncover);
    });
    /* respaldo: si el navegador estrangula rAF (pestaña oculta, ahorro de
       energía, headless), el velo no se queda tapando la página */
    window.setTimeout(uncover, 160);
  }

  function initPageTransitions() {
    ensureChrome();
    if (!veil) return;
    document.addEventListener('click', function (ev) {
      var a = ev.target && ev.target.closest ? ev.target.closest('a[href]') : null;
      if (a && isInternalPageLink(a, ev)) {
        ev.preventDefault();
        exitTo(a.href);
      }
    });
    /* si el navegador restaura la página desde bfcache, el velo no se queda puesto */
    window.addEventListener('pageshow', function (ev) {
      if (ev.persisted && veil && progress) {
        veil.classList.remove('is-active', 'is-animating', 'is-covered');
        progress.style.opacity = '0';
        progress.style.transform = 'scaleX(0)';
      }
    });
    initVeilEntry();
  }

  /* ─── reveal on scroll: stagger por contenedor vía --reveal-i ──────────── */
  function initReveal() {
    var items = $all('[data-reveal]');
    if (!items.length) return;

    items.forEach(function (el) {
      if (el.style.getPropertyValue('--reveal-i')) return; /* la página manda */
      var idx = 0;
      var sib = el.previousElementSibling;
      while (sib) {
        if (sib.hasAttribute('data-reveal')) idx += 1;
        sib = sib.previousElementSibling;
      }
      el.style.setProperty('--reveal-i', String(idx));
    });

    /* se arma tras asignar índices para evitar parpadeos */
    document.documentElement.classList.add('polish-reveal-armed');

    if (!('IntersectionObserver' in window)) {
      items.forEach(function (el) { el.classList.add('is-revealed'); });
      return;
    }
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          entry.target.classList.add('is-revealed');
          io.unobserve(entry.target); /* cada elemento se revela una sola vez */
        }
      });
    }, { threshold: 0.12, rootMargin: '0px 0px -8% 0px' });
    items.forEach(function (el) { io.observe(el); });
  }

  /* ─── parallax muy sutil del video de fondo al hacer scroll ────────────── */
  function initVideoParallax() {
    if (reduceMotion) return;
    var video = $('video.space-video');
    if (!video) return;
    var ticking = false;
    function update() {
      ticking = false;
      var max = window.innerHeight * 0.06; /* coincide con la altura extra del CSS */
      var y = Math.min(window.scrollY * 0.08, max);
      video.style.transform = 'translate3d(0,' + (-y).toFixed(1) + 'px,0)';
    }
    window.addEventListener('scroll', function () {
      if (!ticking) {
        ticking = true;
        window.requestAnimationFrame(update);
      }
    }, { passive: true });
  }

  /* ─── random letter swap del título: pingpong al hover ──────────────────
     Portado a vanilla del efecto RandomLetterSwap (Originkit): cada letra
     tiene una copia secundaria bajo su casilla; al hover las primarias salen
     por arriba y las secundarias ocupan su lugar en orden ALEATORIO (los
     espacios no gastan stagger). Al salir el cursor, el camino inverso con
     orden nuevo. Se implementa con transiciones CSS + delays por letra, lo
     que reproduce el easing de marca sin WAAPI ni dependencias.          */
  function initLetterSwap() {
    if (reduceMotion) return; /* reduced-motion: título estático */
    var STAGGER_MS = 18; /* separación entre letras; la duración la pone el CSS */

    $all('[data-letter-swap]').forEach(function (el) {
      var segs = el.children.length
        ? Array.prototype.slice.call(el.children)
        : [el];
      var fullText = '';
      var letters = []; /* solo letras reales, como en la fuente */

      segs.forEach(function (seg) {
        var text = seg.textContent;
        fullText += text;
        seg.textContent = '';
        seg.setAttribute('aria-hidden', 'true');
        /* agrupa por palabras: sin esto el navegador puede cortar la línea
           ENTRE letras (cada letra es un span atómico) y parte palabras */
        text.split(/(\s+)/).forEach(function (token) {
          if (!token) return;
          if (/^\s+$/.test(token)) {
            seg.appendChild(document.createTextNode(' '));
            return;
          }
          var word = document.createElement('span');
          word.className = 'ls-word';
          token.split('').forEach(function (ch) {
            var wrap = document.createElement('span');
            wrap.className = 'ls-letter';
            var p = document.createElement('span');
            p.className = 'ls-primary';
            p.textContent = ch;
            var s = document.createElement('span');
            s.className = 'ls-secondary';
            s.textContent = ch;
            wrap.appendChild(p);
            wrap.appendChild(s);
            word.appendChild(wrap);
            letters.push({ p: p, s: s });
          });
          seg.appendChild(word);
        });
      });
      if (!letters.length) return;

      el.setAttribute('aria-label', fullText.replace(/\s+/g, ' ').trim());
      el.classList.add('ls-armed');

      /* shuffle de la fuente (sort aleatorio, no Fisher-Yates): el orden de
         los delays se reparte en cada evento de hover */
      function deal() {
        var order = letters.map(function (_, i) { return i; });
        order.sort(function () { return Math.random() - 0.5; });
        order.forEach(function (li, pos) {
          var d = (pos * STAGGER_MS) + 'ms';
          letters[li].p.style.transitionDelay = d;
          letters[li].s.style.transitionDelay = d;
        });
      }
      el.addEventListener('mouseenter', function () {
        deal();
        el.classList.add('is-swapped');
      });
      el.addEventListener('mouseleave', function () {
        deal();
        el.classList.remove('is-swapped');
      });
    });
  }

  /* ─── arranque ────────────────────────────────────────────────────────── */
  initBoot(); /* el script va con defer: el DOM ya está parseado */
  initPageTransitions();
  initReveal();
  initVideoParallax();
  initLetterSwap();
})();
