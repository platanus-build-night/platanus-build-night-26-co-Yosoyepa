/* ==========================================================================
   CloudPath — interacciones compartidas del prototipo
   Sin dependencias. Cada pantalla se activa por document.body.dataset.screen.
   ========================================================================== */
(function () {
  'use strict';

  var reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  function $(sel, root) { return (root || document).querySelector(sel); }
  function $all(sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); }

  /* ─── fondo ambiental: partículas violeta/cyan ────────────────────────── */
  function initAmbient() {
    var host = $('.space-particles');
    if (!host) return;
    var seeds = [
      [12, 22, 'v'], [24, 68, 'c'], [38, 14, 'c'], [47, 82, 'v'],
      [58, 34, 'v'], [66, 74, 'c'], [74, 18, 'c'], [82, 52, 'v'],
      [90, 30, 'c'], [18, 84, 'v'], [52, 58, 'c'], [30, 44, 'v']
    ];
    seeds.forEach(function (s, i) {
      var p = document.createElement('span');
      p.className = 'p ' + s[2];
      p.style.left = s[0] + '%';
      p.style.top = s[1] + '%';
      p.style.animationDelay = (i * 0.9) + 's';
      p.style.opacity = '0.5';
      host.appendChild(p);
    });
  }

  /* ─── videos generados (fondo + estados del orbe) ─────────────────────── */
  function initVideos() {
    // Con movimiento reducido los videos están ocultos por CSS; los pausamos.
    // Si un archivo no carga, el fondo/orbe CSS sigue intacto (fallback).
    $all('video.space-video, video.orb-video').forEach(function (v) {
      if (reduceMotion) { v.pause(); v.removeAttribute('autoplay'); return; }
      v.addEventListener('error', function () {
        var orb = v.closest('.orb');
        if (orb) orb.classList.add('no-video');
        v.style.display = 'none';
      }, true);
      var p = v.play();
      if (p && p.catch) p.catch(function () { /* autoplay bloqueado: queda el primer frame */ });
    });
  }

  /* ─── tabs móviles (Mentor / Mi ruta) — patrón APG con roving tabindex ── */
  function initMobileTabs() {
    var tabs = $all('[data-tab-target]');
    if (!tabs.length) return;
    var layout = $('.interview-layout');
    function select(btn, moveFocus) {
      tabs.forEach(function (b) {
        var on = b === btn;
        b.setAttribute('aria-selected', on ? 'true' : 'false');
        b.tabIndex = on ? 0 : -1;
      });
      if (layout) layout.dataset.tab = btn.dataset.tabTarget;
      if (moveFocus) btn.focus();
    }
    tabs.forEach(function (btn, i) {
      btn.addEventListener('click', function () { select(btn, false); });
      btn.addEventListener('keydown', function (ev) {
        var next = null;
        if (ev.key === 'ArrowRight' || ev.key === 'ArrowDown') next = tabs[(i + 1) % tabs.length];
        else if (ev.key === 'ArrowLeft' || ev.key === 'ArrowUp') next = tabs[(i - 1 + tabs.length) % tabs.length];
        else if (ev.key === 'Home') next = tabs[0];
        else if (ev.key === 'End') next = tabs[tabs.length - 1];
        if (next) { ev.preventDefault(); select(next, true); }
      });
    });
  }

  /* ─── ENTREVISTA ──────────────────────────────────────────────────────── */
  function initInterview() {
    var orb = $('#voice-orb');
    if (!orb) return;

    var wave = $('#orb-waveform');
    var timerEl = $('#interview-timer');
    var statusEl = $('#orb-status');
    var questionEl = $('#agent-question');
    var transcriptEl = $('#user-transcript');
    var chipsHost = $('#signal-chips');
    var mapHost = $('#interview-map');
    var micBtn = $('#mic-toggle');
    var finishBtn = $('#finish-interview');
    var textForm = $('#text-fallback-form');
    var textInput = $('#text-fallback-input');
    var errorBox = $('#voice-error');
    var stepEl = $('#question-step');
    var dots = $all('.q-dots span');
    var countEl = $('#signal-count');
    var seconds = 0, timerId = null, step = 0, busy = false, voiceDead = false, signalCount = 0;

    var script = [
      {
        question: '¿Cuándo quieres presentar el examen y cuánto tiempo puedes estudiar cada semana?',
        answer: 'Quiero presentarlo en un mes; puedo estudiar unas cinco horas por semana.',
        chips: ['4 semanas', '5 horas por semana'],
        mapAdd: [
          { domain: 'Conceptos de nube', detail: 'Lección guiada · 8 min', state: 'active', label: 'En progreso' }
        ]
      },
      {
        question: 'Cuando aprendes algo nuevo, ¿qué te ayuda más: verlo, leerlo, practicarlo o explicárselo a alguien?',
        answer: 'Me queda mucho más claro cuando lo practico con ejemplos reales.',
        chips: ['Prefiere práctica'],
        mapAdd: [
          { domain: 'Seguridad e IAM', detail: 'Práctica guiada · 12 min', state: 'unknown', label: 'Sin evaluar' },
          { domain: 'Tecnología y servicios', detail: 'Lección guiada · 10 min', state: 'unknown', label: 'Sin evaluar' }
        ]
      },
      {
        question: 'Explícame con tus palabras para qué usarías IAM.',
        answer: 'Para decidir quién puede entrar y qué puede hacer cada usuario en la cuenta.',
        chips: ['Experiencia básica', 'Refuerza con explicaciones'],
        mapAdd: [
          { domain: 'Facturación y precios', detail: 'Caso práctico · 8 min', state: 'unknown', label: 'Sin evaluar' }
        ]
      }
    ];

    function setOrb(state, label) {
      orb.dataset.state = state;
      if (statusEl) {
        statusEl.textContent = label;
        statusEl.classList.remove('status-in');
        void statusEl.offsetWidth;
        statusEl.classList.add('status-in');
      }
      if (wave) wave.dataset.live = state === 'listening' ? 'true' : 'false';
    }

    function startTimer() {
      if (timerId) return;
      timerId = window.setInterval(function () {
        seconds += 1;
        var m = String(Math.floor(seconds / 60)).padStart(2, '0');
        var s = String(seconds % 60).padStart(2, '0');
        if (timerEl) timerEl.textContent = m + ':' + s;
      }, 1000);
    }

    function addChips(list) {
      var placeholder = chipsHost.querySelector('.muted');
      if (placeholder) placeholder.remove();
      list.forEach(function (label, i) {
        window.setTimeout(function () {
          var chip = document.createElement('span');
          chip.className = 'signal-chip';
          chip.innerHTML = '<span class="dot" aria-hidden="true"></span>' + label;
          chipsHost.appendChild(chip);
          signalCount += 1;
          if (countEl) countEl.textContent = '· ' + signalCount;
        }, reduceMotion ? 0 : i * 260);
      });
    }

    function growMap(nodes) {
      var hint = $('#map-hint');
      if (hint) hint.remove();
      nodes.forEach(function (n, i) {
        window.setTimeout(function () {
          var btn = document.createElement('button');
          btn.type = 'button';
          btn.className = 'map-node node-enter';
          btn.dataset.state = n.state;
          btn.innerHTML =
            '<span class="node-status" aria-hidden="true"></span>' +
            '<span><span class="node-domain">' + n.domain + '</span>' +
            '<span class="node-detail" style="display:block">' + n.detail + '</span></span>' +
            '<span class="node-state-label">' + n.label + '</span>';
          mapHost.appendChild(btn);
        }, reduceMotion ? 0 : 350 + i * 420);
      });
    }

    function showError(kind) {
      var msg, showTextPath = true;
      if (kind === 'denied') {
        msg = 'No tenemos acceso al micrófono. Puedes continuar por texto.';
      } else if (kind === 'unavailable') {
        msg = 'La entrevista por voz no está disponible ahora. Cambiamos a texto sin perder tu progreso.';
      } else {
        msg = 'Recibimos una respuesta vacía o incompleta. Reformulamos la pregunta; puedes responder por voz o por texto.';
        showTextPath = false;
      }
      errorBox.hidden = false;
      $('#voice-error-msg').textContent = msg;
      $('#voice-error-textpath').hidden = !showTextPath;
      if (kind !== 'malformed') {
        voiceDead = true;
        setOrb('unavailable', 'Voz no disponible');
        if (micBtn) {
          micBtn.setAttribute('aria-pressed', 'false');
          micBtn.setAttribute('aria-disabled', 'true');
          micBtn.classList.add('is-off');
        }
      }
    }

    function recoverVoice() {
      voiceDead = false;
      errorBox.hidden = true;
      setOrb('idle', 'Listo para escucharte');
      if (micBtn && step < script.length) {
        micBtn.removeAttribute('aria-disabled');
        micBtn.classList.remove('is-off');
      }
    }

    function askCurrent() {
      var item = script[step];
      if (!item) return;
      setOrb('speaking', 'Tu mentor está respondiendo');
      questionEl.textContent = item.question;
      questionEl.classList.remove('q-in');
      void questionEl.offsetWidth;
      questionEl.classList.add('q-in');
      if (stepEl) stepEl.textContent = (step + 1) + ' / ' + script.length;
      dots.forEach(function (d, i) { d.classList.toggle('on', i <= step); });
      window.setTimeout(function () {
        if (!voiceDead) setOrb('idle', 'Listo para escucharte');
      }, reduceMotion ? 200 : 1400);
    }

    function resolveAnswer(answerText) {
      if (busy || step >= script.length) return;
      busy = true;
      startTimer();
      var item = script[step];
      transcriptEl.innerHTML = 'Dijiste: <strong>' + answerText + '</strong>';
      transcriptEl.classList.remove('tx-in');
      void transcriptEl.offsetWidth;
      transcriptEl.classList.add('tx-in');
      setOrb('interpreting', 'Interpretando tu respuesta');
      window.setTimeout(function () {
        addChips(item.chips);
        growMap(item.mapAdd);
        step += 1;
        busy = false;
        if (step < script.length) {
          window.setTimeout(askCurrent, reduceMotion ? 200 : 900);
        } else {
          setOrb('speaking', 'Tu mentor está respondiendo');
          questionEl.textContent = 'Ya tengo lo que necesito. Tu ruta está lista para construirse.';
          questionEl.classList.remove('q-in');
          void questionEl.offsetWidth;
          questionEl.classList.add('q-in');
          dots.forEach(function (d) { d.classList.add('on'); });
          finishBtn.removeAttribute('aria-disabled');
          finishBtn.removeAttribute('tabindex');
          finishBtn.classList.add('is-ready');
          if (micBtn) {
            micBtn.setAttribute('aria-pressed', 'false');
            micBtn.setAttribute('aria-disabled', 'true');
            micBtn.classList.add('is-off');
          }
          if (textInput) textInput.disabled = true;
          var sendBtn = $('#text-fallback-send');
          if (sendBtn) sendBtn.disabled = true;
          window.setTimeout(function () {
            if (!voiceDead) setOrb('idle', 'Entrevista completa');
          }, reduceMotion ? 200 : 1600);
        }
      }, reduceMotion ? 300 : 1500);
    }

    if (finishBtn) {
      finishBtn.addEventListener('click', function (ev) {
        if (finishBtn.getAttribute('aria-disabled') === 'true') ev.preventDefault();
      });
    }

    if (micBtn) {
      micBtn.addEventListener('click', function () {
        if (voiceDead || busy || step >= script.length || micBtn.getAttribute('aria-pressed') === 'true') return;
        startTimer();
        setOrb('listening', 'Escuchando');
        micBtn.setAttribute('aria-pressed', 'true');
        window.setTimeout(function () {
          micBtn.setAttribute('aria-pressed', 'false');
          resolveAnswer(script[step].answer);
        }, reduceMotion ? 400 : 1900);
      });
    }

    if (textForm) {
      textForm.addEventListener('submit', function (ev) {
        ev.preventDefault();
        var value = textInput.value.trim();
        if (!value) return;
        textInput.value = '';
        if (voiceDead) { voiceDead = false; errorBox.hidden = true; }
        resolveAnswer(value);
      });
    }

    $all('[data-simulate]').forEach(function (btn) {
      btn.addEventListener('click', function () { showError(btn.dataset.simulate); });
    });
    var retry = $('#voice-retry');
    if (retry) retry.addEventListener('click', recoverVoice);
    var textPath = $('#voice-error-textpath');
    if (textPath) textPath.addEventListener('click', function (ev) {
      ev.preventDefault();
      if (textInput) textInput.focus();
    });

    askCurrent();
  }

  /* ─── MAPA ────────────────────────────────────────────────────────────── */
  function initMap() {
    var explainBtn = $('#explain-route');
    var explainPanel = $('#route-explanation');
    if (explainBtn && explainPanel) {
      explainBtn.addEventListener('click', function () {
        var open = explainPanel.hidden;
        explainPanel.hidden = !open;
        explainBtn.setAttribute('aria-expanded', String(open));
      });
    }
    var planErrorBtn = $('#simulate-plan-timeout');
    var planAlert = $('#plan-timeout-alert');
    if (planErrorBtn && planAlert) {
      planErrorBtn.addEventListener('click', function () {
        planAlert.hidden = false;
        planErrorBtn.disabled = true;
      });
      var retry = $('#plan-retry');
      if (retry) retry.addEventListener('click', function () {
        planAlert.hidden = true;
        planErrorBtn.disabled = false;
      });
    }
  }

  /* ─── MICROLECCIÓN ────────────────────────────────────────────────────── */
  function initMicrolesson() {
    var toggle = $('#simulate-mcp-timeout');
    var alert = $('#mcp-timeout-alert');
    var badge = $('#source-badge-live');
    var badgeCached = $('#source-badge-cached');
    if (!toggle || !alert) return;
    toggle.addEventListener('click', function () {
      var timedOut = alert.hidden;
      alert.hidden = !timedOut;
      toggle.setAttribute('aria-pressed', String(timedOut));
      toggle.textContent = timedOut ? 'Volver a la fuente en vivo' : 'Mostrar versión guardada';
      if (badge && badgeCached) {
        badge.hidden = timedOut;
        badgeCached.hidden = !timedOut;
      }
    });
    var refresh = $('#mcp-refresh');
    if (refresh) refresh.addEventListener('click', function () {
      alert.hidden = true;
      toggle.setAttribute('aria-pressed', 'false');
      toggle.textContent = 'Mostrar versión guardada';
      if (badge && badgeCached) {
        badge.hidden = false;
        badgeCached.hidden = true;
      }
    });
  }

  /* ─── EVALUACIÓN ──────────────────────────────────────────────────────── */
  function initAssessment() {
    var form = $('#assessment-form');
    if (!form) return;

    var choices = $all('.choice', form);
    var confBtns = $all('.confidence-btn', form);
    var submit = $('#submit-assessment');
    var feedback = $('#assessment-feedback');
    var answer = null, confidence = null;
    var CORRECT = 'iam';

    function refreshSubmit() {
      var ready = answer !== null && confidence !== null;
      submit.disabled = !ready;
      submit.setAttribute('aria-disabled', String(!ready));
    }

    choices.forEach(function (btn) {
      btn.addEventListener('click', function () {
        if (!feedback.hidden) return;
        choices.forEach(function (b) { b.setAttribute('aria-pressed', 'false'); });
        btn.setAttribute('aria-pressed', 'true');
        answer = btn.dataset.answer;
        refreshSubmit();
      });
    });

    confBtns.forEach(function (btn) {
      btn.addEventListener('click', function () {
        if (!feedback.hidden) return;
        confBtns.forEach(function (b) { b.setAttribute('aria-pressed', 'false'); });
        btn.setAttribute('aria-pressed', 'true');
        confidence = btn.dataset.confidence;
        refreshSubmit();
      });
    });

    form.addEventListener('submit', function (ev) {
      ev.preventDefault();
      if (answer === null || confidence === null) return;

      var correct = answer === CORRECT;
      choices.forEach(function (b) {
        if (b.dataset.answer === CORRECT) b.dataset.verdict = 'correct';
        else if (b.dataset.answer === answer) b.dataset.verdict = 'incorrect';
      });

      var title, body, tone;
      if (correct && confidence === 'high') {
        title = 'Correcto, y lo sabías.';
        body = 'IAM administra usuarios, roles y permisos. Tu confianza coincide con tu evidencia: avanzamos al siguiente dominio.';
        tone = 'cyan';
      } else if (correct && confidence === 'low') {
        title = 'Correcto, aunque no lo tenías claro.';
        body = 'Acertaste, pero tu duda cuenta como evidencia: reforzaremos IAM con una explicación breve antes de avanzar.';
        tone = 'cyan';
      } else if (!correct && confidence === 'high') {
        title = 'Respuesta incorrecta con confianza alta.';
        body = 'Esto indica una confusión real entre control de acceso y otros servicios. Ajustamos tu ruta con una práctica guiada antes de repetir IAM.';
        tone = 'violet';
      } else {
        title = 'Respuesta incorrecta, y lo notaste.';
        body = 'Detectamos la brecha a tiempo. Añadimos un contraste visual y una práctica guiada antes de continuar.';
        tone = 'violet';
      }

      $('#feedback-title').textContent = title;
      $('#feedback-body').textContent = body;
      var next = $('#feedback-next');
      if (next) {
        if (correct) {
          next.textContent = 'Volver a mi ruta';
          next.href = 'cloudpath-map.html';
        } else {
          next.textContent = 'Ver mi ruta ajustada';
          next.href = 'cloudpath-recalibrated.html';
        }
      }
      feedback.dataset.tone = tone;
      feedback.hidden = false;
      submit.disabled = true;
      submit.setAttribute('aria-disabled', 'true');
    });
  }

  /* ─── RECALIBRACIÓN ───────────────────────────────────────────────────── */
  function initRecalibrated() {
    var stage = $('#recal-stage');
    if (!stage) return;

    var oldRoute = $('#route-before');
    var newRoute = $('#route-after');
    var replay = $('#replay-transition');
    var keepBtn = $('#keep-old-route');
    var keptBanner = $('#route-kept-banner');
    var whyBtn = $('#why-changed');
    var whyPanel = $('#why-panel');

    if (whyBtn && whyPanel) {
      whyBtn.addEventListener('click', function () {
        var open = whyPanel.hidden;
        whyPanel.hidden = !open;
        whyBtn.setAttribute('aria-expanded', String(open));
      });
    }

    function playTransition() {
      newRoute.hidden = true;
      oldRoute.classList.remove('route-old');
      window.setTimeout(function () {
        oldRoute.classList.add('route-old');
        newRoute.hidden = false;
        $all('.map-node', newRoute).forEach(function (n, i) {
          n.classList.remove('node-enter');
          void n.offsetWidth;
          n.style.animationDelay = (reduceMotion ? 0 : i * 160) + 'ms';
          n.classList.add('node-enter');
        });
      }, reduceMotion ? 200 : 700);
    }

    if (replay) replay.addEventListener('click', function () {
      keptBanner.hidden = true;
      playTransition();
    });

    if (keepBtn) keepBtn.addEventListener('click', function () {
      keptBanner.hidden = false;
      keepBtn.setAttribute('aria-pressed', 'true');
    });

    playTransition();
  }

  /* ─── arranque ────────────────────────────────────────────────────────── */
  document.addEventListener('DOMContentLoaded', function () {
    initAmbient();
    initVideos();
    initMobileTabs();
    var screen = document.body.dataset.screen || '';
    if (screen === 'interview') initInterview();
    if (screen === 'map') initMap();
    if (screen === 'microlesson') initMicrolesson();
    if (screen === 'assessment') initAssessment();
    if (screen === 'recalibrated') initRecalibrated();
    var year = $('#year');
    if (year) year.textContent = String(new Date().getFullYear());
  });
})();
