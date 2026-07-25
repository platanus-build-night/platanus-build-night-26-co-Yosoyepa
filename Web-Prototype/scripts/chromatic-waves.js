/* ==========================================================================
   CloudPath — capa ambiental "Chromatic Waves" (se carga DESPUÉS de polish.js,
   con defer). Port a WebGL2 crudo del efecto DottedBg2 (Originkit): ruido
   simplex cuya luminosidad se samplea en una retícula de puntos coloreados
   con la paleta de marca (cyan #22D3EE ↔ violeta #8B5CF6), en dos pasadas.
   Atmósfera, no estado: alphas muy bajos, movimiento lento, blend screen.
   Sin dependencias; cualquier fallo retira el canvas y sigue en silencio.
   ========================================================================== */
(function () {
  'use strict';

  /* ─── configuración (ajustable vía dataset en <body>) ──────────────────── */
  var ds = (document.body && document.body.dataset) || {};
  function num(attr, fallback) {
    var v = parseFloat(ds[attr]);
    return isFinite(v) ? v : fallback;
  }
  var CFG = {
    freq: 1.7,                    // frecuencia baja: masas grandes y suaves
    speed: num('cwSpeed', 0.045), // velocidad MUY lenta (unidades shader)
    cell: num('cwCell', 24),      // tamaño de celda en px CSS
    gamma: 2.4,                   // gamma alto: puntos solo donde el ruido brilla
    bias: -0.28,                  // bias negativo: retícula escasa
    dotAlpha: 0.18,               // alpha máximo de un punto (0.10–0.22)
    maxRadius: 0.42,              // fracción de la celda (nunca solapa vecinos)
    fps: 30,                      // cap de frames como el original
    maxDpr: 1.5
  };
  /* Paleta de marca, sin arcoíris: cyan y violeta únicamente. */
  var COL_CYAN = [0x22 / 255, 0xD3 / 255, 0xEE / 255];
  var COL_VIOLET = [0x8B / 255, 0x5C / 255, 0xF6 / 255];

  var reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* ─── shaders ──────────────────────────────────────────────────────────── */
  var VERT = '#version 300 es\n' +
    'layout(location=0) in vec2 aPos;' +
    'void main(){ gl_Position = vec4(aPos, 0.0, 1.0); }';

  /* Pasada 1: luminosidad del ruido simplex → textura (canal R).
     snoise 3D: implementación clásica de Ashima Arts / Ian McEwan (MIT). */
  var NOISE_FRAG = '#version 300 es\n' +
    'precision highp float;' +
    'uniform vec2 uRes;' +
    'uniform float uTime;' +
    'uniform float uFreq;' +
    'uniform float uSpeed;' +
    'uniform float uBias;' +
    'uniform float uGamma;' +
    'out vec4 frag;' +
    'vec4 permute(vec4 x){ return mod(((x*34.0)+1.0)*x, 289.0); }' +
    'vec4 taylorInvSqrt(vec4 r){ return 1.79284291400159 - 0.85373472095314 * r; }' +
    'float snoise(vec3 v){' +
    '  const vec2 C = vec2(1.0/6.0, 1.0/3.0);' +
    '  const vec4 D = vec4(0.0, 0.5, 1.0, 2.0);' +
    '  vec3 i = floor(v + dot(v, C.yyy));' +
    '  vec3 x0 = v - i + dot(i, C.xxx);' +
    '  vec3 g = step(x0.yzx, x0.xyz);' +
    '  vec3 l = 1.0 - g;' +
    '  vec3 i1 = min(g.xyz, l.zxy);' +
    '  vec3 i2 = max(g.xyz, l.zxy);' +
    '  vec3 x1 = x0 - i1 + 1.0 * C.xxx;' +
    '  vec3 x2 = x0 - i2 + 2.0 * C.xxx;' +
    '  vec3 x3 = x0 - 1.0 + 3.0 * C.xxx;' +
    '  i = mod(i, 289.0);' +
    '  vec4 p = permute(permute(permute(i.z + vec4(0.0, i1.z, i2.z, 1.0))' +
    '         + i.y + vec4(0.0, i1.y, i2.y, 1.0))' +
    '         + i.x + vec4(0.0, i1.x, i2.x, 1.0));' +
    '  float n_ = 1.0/7.0;' +
    '  vec3 ns = n_ * D.wyz - D.xzx;' +
    '  vec4 j = p - 49.0 * floor(p * ns.z * ns.z);' +
    '  vec4 x_ = floor(j * ns.z);' +
    '  vec4 y_ = floor(j - 7.0 * x_);' +
    '  vec4 x = x_ * ns.x + ns.yyyy;' +
    '  vec4 y = y_ * ns.x + ns.yyyy;' +
    '  vec4 h = 1.0 - abs(x) - abs(y);' +
    '  vec4 b0 = vec4(x.xy, y.xy);' +
    '  vec4 b1 = vec4(x.zw, y.zw);' +
    '  vec4 s0 = floor(b0) * 2.0 + 1.0;' +
    '  vec4 s1 = floor(b1) * 2.0 + 1.0;' +
    '  vec4 sh = -step(h, vec4(0.0));' +
    '  vec4 a0 = b0.xzyw + s0.xzyw * sh.xxyy;' +
    '  vec4 a1 = b1.xzyw + s1.xzyw * sh.zzww;' +
    '  vec3 p0 = vec3(a0.xy, h.x);' +
    '  vec3 p1 = vec3(a0.zw, h.y);' +
    '  vec3 p2 = vec3(a1.xy, h.z);' +
    '  vec3 p3 = vec3(a1.zw, h.w);' +
    '  vec4 norm = taylorInvSqrt(vec4(dot(p0,p0), dot(p1,p1), dot(p2,p2), dot(p3,p3)));' +
    '  p0 *= norm.x; p1 *= norm.y; p2 *= norm.z; p3 *= norm.w;' +
    '  vec4 m = max(0.6 - vec4(dot(x0,x0), dot(x1,x1), dot(x2,x2), dot(x3,x3)), 0.0);' +
    '  m = m * m;' +
    '  return 42.0 * dot(m*m, vec4(dot(p0,x0), dot(p1,x1), dot(p2,x2), dot(p3,x3)));' +
    '}' +
    'void main(){' +
    '  vec2 uv = gl_FragCoord.xy / uRes;' +
    '  uv.x *= uRes.x / uRes.y;' +
    '  float n = abs(snoise(vec3(uv * uFreq, uTime * uSpeed)));' +
    '  float lum = clamp(n + uBias, 0.0, 1.0);' +
    '  lum = pow(lum, uGamma);' +
    '  frag = vec4(vec3(lum), 1.0);' +
    '}';

  /* Pasada 2: samplea la textura por celdas y dibuja un punto por celda;
     radio y color salen de la luminosidad (brillante→cyan, tenue→violeta). */
  var DOTS_FRAG = '#version 300 es\n' +
    'precision highp float;' +
    'uniform sampler2D uNoise;' +
    'uniform vec2 uRes;' +
    'uniform float uCell;' +
    'uniform float uMaxRadius;' +
    'uniform vec3 uColA;' +
    'uniform vec3 uColB;' +
    'uniform float uDotAlpha;' +
    'out vec4 frag;' +
    'void main(){' +
    '  vec2 cellId = floor(gl_FragCoord.xy / uCell);' +
    '  vec2 center = (cellId + 0.5) * uCell;' +
    '  float lum = texture(uNoise, center / uRes).r;' +
    '  if (lum <= 0.002) { frag = vec4(0.0); return; }' +
    '  float radius = lum * uCell * uMaxRadius;' +
    '  float d = length(gl_FragCoord.xy - center);' +
    '  float aa = max(1.0, uCell * 0.06);' +
    '  float m = 1.0 - smoothstep(radius - aa, radius + aa, d);' +
    '  if (m <= 0.0) { frag = vec4(0.0); return; }' +
    '  vec3 col = mix(uColB, uColA, lum);' +
    '  frag = vec4(col, m * lum * uDotAlpha);' +
    '}';

  /* ─── bootstrap: todo lo WebGL vive tras un try/catch que degrada en silencio */
  var canvas = null;
  var rafId = 0;
  var onVisibility = null;
  var onResize = null;

  function fail() {
    if (rafId) { cancelAnimationFrame(rafId); rafId = 0; }
    if (onVisibility) { document.removeEventListener('visibilitychange', onVisibility); }
    if (onResize) { window.removeEventListener('resize', onResize); }
    if (canvas && canvas.parentNode) { canvas.parentNode.removeChild(canvas); }
    canvas = null;
  }

  try {
    if (!document.body) { return; }

    canvas = document.createElement('canvas');
    canvas.className = 'chromatic-waves';
    canvas.setAttribute('aria-hidden', 'true');
    document.body.insertBefore(canvas, document.body.firstChild);

    var gl = canvas.getContext('webgl2', {
      alpha: true,
      antialias: false,
      depth: false,
      stencil: false,
      premultipliedAlpha: false,
      preserveDrawingBuffer: false
    });
    if (!gl) { throw new Error('webgl2 unavailable'); }

    function compile(type, src) {
      var sh = gl.createShader(type);
      gl.shaderSource(sh, src);
      gl.compileShader(sh);
      if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) {
        var log = gl.getShaderInfoLog(sh);
        gl.deleteShader(sh);
        throw new Error('shader: ' + log);
      }
      return sh;
    }
    function program(fragSrc) {
      var p = gl.createProgram();
      gl.attachShader(p, compile(gl.VERTEX_SHADER, VERT));
      gl.attachShader(p, compile(gl.FRAGMENT_SHADER, fragSrc));
      gl.linkProgram(p);
      if (!gl.getProgramParameter(p, gl.LINK_STATUS)) {
        throw new Error('link: ' + gl.getProgramInfoLog(p));
      }
      return p;
    }

    var progNoise = program(NOISE_FRAG);
    var progDots = program(DOTS_FRAG);

    /* Triángulo a pantalla completa, compartido por ambas pasadas. */
    var vao = gl.createVertexArray();
    gl.bindVertexArray(vao);
    var vbo = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, vbo);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0);
    gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);

    /* Render target de la pasada 1 (luminosidad, RGBA8 basta). */
    var noiseTex = gl.createTexture();
    var noiseFbo = gl.createFramebuffer();

    function uniforms(p, names) {
      var out = {};
      for (var i = 0; i < names.length; i++) { out[names[i]] = gl.getUniformLocation(p, names[i]); }
      return out;
    }
    var uNoise = uniforms(progNoise, ['uRes', 'uTime', 'uFreq', 'uSpeed', 'uBias', 'uGamma']);
    var uDots = uniforms(progDots, ['uNoise', 'uRes', 'uCell', 'uMaxRadius', 'uColA', 'uColB', 'uDotAlpha']);

    var dpr = 1;
    var W = 0;
    var H = 0;

    function resize() {
      dpr = Math.min(window.devicePixelRatio || 1, CFG.maxDpr);
      W = Math.max(1, Math.round(window.innerWidth * dpr));
      H = Math.max(1, Math.round(window.innerHeight * dpr));
      canvas.width = W;
      canvas.height = H;
      gl.bindTexture(gl.TEXTURE_2D, noiseTex);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, W, H, 0, gl.RGBA, gl.UNSIGNED_BYTE, null);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      gl.bindFramebuffer(gl.FRAMEBUFFER, noiseFbo);
      gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, noiseTex, 0);
      gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    }

    function render(timeSec) {
      /* Pasada 1 → textura de luminosidad */
      gl.bindFramebuffer(gl.FRAMEBUFFER, noiseFbo);
      gl.viewport(0, 0, W, H);
      gl.useProgram(progNoise);
      gl.uniform2f(uNoise.uRes, W, H);
      gl.uniform1f(uNoise.uTime, timeSec);
      gl.uniform1f(uNoise.uFreq, CFG.freq);
      gl.uniform1f(uNoise.uSpeed, CFG.speed);
      gl.uniform1f(uNoise.uBias, CFG.bias);
      gl.uniform1f(uNoise.uGamma, CFG.gamma);
      gl.drawArrays(gl.TRIANGLES, 0, 3);

      /* Pasada 2 → canvas transparente (clear 0,0,0,0: el fondo actual sigue viéndose) */
      gl.bindFramebuffer(gl.FRAMEBUFFER, null);
      gl.viewport(0, 0, W, H);
      gl.clearColor(0, 0, 0, 0);
      gl.clear(gl.COLOR_BUFFER_BIT);
      gl.useProgram(progDots);
      gl.activeTexture(gl.TEXTURE0);
      gl.bindTexture(gl.TEXTURE_2D, noiseTex);
      gl.uniform1i(uDots.uNoise, 0);
      gl.uniform2f(uDots.uRes, W, H);
      gl.uniform1f(uDots.uCell, CFG.cell * dpr);
      gl.uniform1f(uDots.uMaxRadius, CFG.maxRadius);
      gl.uniform3fv(uDots.uColA, COL_CYAN);
      gl.uniform3fv(uDots.uColB, COL_VIOLET);
      gl.uniform1f(uDots.uDotAlpha, CFG.dotAlpha);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
    }

    resize();

    if (reduceMotion) {
      /* Movimiento reducido: un solo frame estático, sin animación. */
      render(0);
      onResize = function () { resize(); render(0); };
      window.addEventListener('resize', onResize);
      return;
    }

    var t0 = performance.now();
    var lastFrame = 0;
    var frameMs = 1000 / CFG.fps;

    function tick(now) {
      rafId = requestAnimationFrame(tick);
      if (now - lastFrame < frameMs - 1) { return; }
      lastFrame = now;
      render((now - t0) / 1000);
    }

    onVisibility = function () {
      if (document.hidden) {
        if (rafId) { cancelAnimationFrame(rafId); rafId = 0; }
      } else if (!rafId) {
        lastFrame = 0;
        rafId = requestAnimationFrame(tick);
      }
    };
    document.addEventListener('visibilitychange', onVisibility);

    onResize = function () { resize(); };
    window.addEventListener('resize', onResize);

    rafId = requestAnimationFrame(tick);
  } catch (e) {
    fail();
  }
})();
