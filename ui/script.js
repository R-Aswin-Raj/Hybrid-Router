/* ═══════════════════════════════════════════════════
   HYBRID LLM ROUTER — Landing Page Scripts
   Typing demo · Scroll reveals · Stat counters
   ═══════════════════════════════════════════════════ */

document.addEventListener('DOMContentLoaded', () => {
  initNavScroll();
  initTypingDemo();
  initScrollReveal();
  initStatCounters();
  initCopyButtons();
  initHeroCanvas();
  initPlayground();
});

/* ── Interactive playground: ask a real question; auto-route or force a backend ── */
function initPlayground() {
  const form = document.getElementById('pg-form');
  if (!form) return;

  const input = document.getElementById('pg-input');
  const submit = document.getElementById('pg-submit');
  const autoToggle = document.getElementById('auto-toggle');
  const autoState = document.getElementById('auto-state');
  const picker = document.getElementById('manual-picker');
  const picks = picker.querySelectorAll('.pg-pick');

  const result = document.getElementById('pg-result');
  const providerEl = document.getElementById('pg-provider');
  const reasonEl = document.getElementById('pg-reason');
  const modelEl = document.getElementById('pg-model');
  const answerEl = document.getElementById('pg-answer');

  let manualProvider = 'local';

  // Auto routing on/off -> show or hide the manual backend picker.
  function syncAuto() {
    const auto = autoToggle.checked;
    autoState.textContent = auto ? 'ON · router decides' : 'OFF · you choose';
    picker.classList.toggle('hidden', auto);
  }
  autoToggle.addEventListener('change', syncAuto);
  syncAuto();

  // Manual backend selection.
  picks.forEach((btn) => {
    btn.addEventListener('click', () => {
      picks.forEach((b) => b.classList.remove('is-active'));
      btn.classList.add('is-active');
      manualProvider = btn.dataset.provider;
    });
  });

  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    const prompt = input.value.trim();
    if (!prompt) { input.focus(); return; }

    const body = { prompt };
    if (!autoToggle.checked) body.provider = manualProvider; // force local/cloud

    submit.disabled = true;
    result.classList.remove('hidden');
    providerEl.className = 't-provider t-loading t-pulse';
    providerEl.textContent = autoToggle.checked ? 'routing & generating…' : 'generating…';
    reasonEl.textContent = '';
    modelEl.textContent = '';
    answerEl.textContent = '';

    try {
      const res = await fetch('/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
      });
      if (!res.ok) throw new Error('HTTP ' + res.status);
      const data = await res.json();
      const decision = data.decision || {};
      const pick = decision.provider || data.provider || '?';

      providerEl.className =
        't-provider ' + (pick === 'local' ? 't-provider--local' : 't-provider--cloud');
      providerEl.textContent = pick;
      reasonEl.textContent = decision.reason
        ? '— ' + decision.reason
        : (decision.via ? '— via ' + decision.via : '');

      modelEl.textContent = `${data.provider ?? '—'} · ${data.model ?? '—'}`;
      answerEl.textContent = (data.answer || '').trim() || '(no answer returned)';
    } catch (err) {
      providerEl.className = 't-provider t-error';
      providerEl.textContent = 'request failed';
      reasonEl.textContent = '— is the API running?  start it with “python app.py”';
      modelEl.textContent = '';
      answerEl.textContent = '';
    } finally {
      submit.disabled = false;
    }
  });

  // Ctrl / ⌘ + Enter to submit.
  input.addEventListener('keydown', (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') form.requestSubmit();
  });
}

/* ── Navbar scroll effect ── */
function initNavScroll() {
  const nav = document.getElementById('main-nav');
  const observer = new IntersectionObserver(
    ([entry]) => {
      nav.classList.toggle('scrolled', !entry.isIntersecting);
    },
    { threshold: 0.85 }
  );
  observer.observe(document.getElementById('hero'));
}

/* ── Live routing terminal ──
   Types a prompt, POSTs it to the /chat API, then shows the real router
   decision (provider + reason), which backend answered, and the answer.
   Auto-cycles through the prompts; degrades gracefully if the API is down. */
function initTypingDemo() {
  const prompts = [
    'What is the capital of France?',
    'What are the latest AI model releases this week?',
    'Compare RAG vs fine-tuning step by step and recommend one.',
    'Hello! How are you today?',
  ];

  const target = document.getElementById('typing-target');
  const line2 = document.getElementById('demo-line-2');
  const line3 = document.getElementById('demo-line-3');
  const line4 = document.getElementById('demo-line-4');
  const providerEl = document.getElementById('demo-provider');
  const reasonEl = document.getElementById('demo-reason');
  const modelEl = document.getElementById('demo-model');
  const answerEl = document.getElementById('demo-answer');

  let promptIdx = 0;

  const hide = (el) => { el.classList.remove('visible'); el.classList.add('hidden'); };
  const show = (el) => {
    el.classList.remove('hidden');
    requestAnimationFrame(() => el.classList.add('visible'));
  };

  function truncate(text, max) {
    const clean = text.replace(/\s+/g, ' ').trim();
    return clean.length > max ? clean.slice(0, max).trimEnd() + ' …' : clean;
  }

  async function typePrompt(text) {
    target.textContent = '';
    for (let i = 0; i < text.length; i++) {
      target.textContent += text[i];
      await sleep(22 + Math.random() * 22);
    }
  }

  async function runOnce() {
    // Don't fire real LLM calls while the tab is in the background.
    if (document.hidden) { setTimeout(runOnce, 2000); return; }

    const prompt = prompts[promptIdx % prompts.length];
    promptIdx++;

    [line2, line3, line4].forEach(hide);
    await typePrompt(prompt);
    await sleep(250);

    // Loading state while the router model + answering backend work.
    providerEl.className = 't-provider t-loading t-pulse';
    providerEl.textContent = 'routing & generating…';
    reasonEl.textContent = '';
    show(line2);

    let delay = 5000;
    try {
      const res = await fetch('/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ prompt }),
      });
      if (!res.ok) throw new Error('HTTP ' + res.status);
      const data = await res.json();
      const decision = data.decision || {};
      const pick = decision.provider || data.provider || '?';

      // Line 2 — the router's decision + why.
      providerEl.className =
        't-provider ' + (pick === 'local' ? 't-provider--local' : 't-provider--cloud');
      providerEl.textContent = pick;
      reasonEl.textContent = decision.reason
        ? '— ' + decision.reason
        : (decision.via ? '— via ' + decision.via : '');

      // Line 3 — which backend actually answered.
      modelEl.textContent = `${data.provider ?? '—'} · ${data.model ?? '—'}`;
      show(line3);

      // Line 4 — the answer itself.
      await sleep(150);
      const answer = (data.answer || '').trim();
      answerEl.textContent = answer ? truncate(answer, 280) : '(no answer returned)';
      show(line4);
    } catch (err) {
      providerEl.className = 't-provider t-error';
      providerEl.textContent = 'backend offline';
      reasonEl.textContent = '— start the API with “python app.py”, then refresh';
      delay = 9000;
    }

    await sleep(delay);
    runOnce();
  }

  runOnce();
}

function sleep(ms) {
  return new Promise((r) => setTimeout(r, ms));
}

/* ── Scroll reveal ── */
function initScrollReveal() {
  const elements = document.querySelectorAll(
    '.feature-card, .flow-step, .stack-card, .roadmap-card, .setup-step, .stat'
  );

  const observer = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add('revealed');
          observer.unobserve(entry.target);
        }
      });
    },
    { threshold: 0.15, rootMargin: '0px 0px -40px 0px' }
  );

  elements.forEach((el) => observer.observe(el));
}

/* ── Stat counter animation ── */
function initStatCounters() {
  const stats = document.querySelectorAll('.stat-value[data-target]');

  const observer = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          animateCounter(entry.target);
          observer.unobserve(entry.target);
        }
      });
    },
    { threshold: 0.5 }
  );

  stats.forEach((el) => observer.observe(el));
}

function animateCounter(el) {
  const target = parseInt(el.dataset.target);
  const duration = 1500;
  const start = performance.now();

  function update(now) {
    const elapsed = now - start;
    const progress = Math.min(elapsed / duration, 1);
    // Ease out cubic
    const eased = 1 - Math.pow(1 - progress, 3);
    el.textContent = Math.round(eased * target);

    if (progress < 1) {
      requestAnimationFrame(update);
    }
  }

  requestAnimationFrame(update);
}

/* ── Copy buttons ── */
function initCopyButtons() {
  document.querySelectorAll('.copy-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      const targetId = btn.dataset.copy;
      const code = document.getElementById(targetId);
      if (!code) return;

      navigator.clipboard.writeText(code.textContent.trim()).then(() => {
        btn.classList.add('copied');
        btn.innerHTML = `<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M20 6L9 17l-5-5"/></svg>`;

        setTimeout(() => {
          btn.classList.remove('copied');
          btn.innerHTML = `<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 01-2-2V4a2 2 0 012-2h9a2 2 0 012 2v1"/></svg>`;
        }, 2000);
      });
    });
  });
}

/* ── Hero canvas — subtle particle network ── */
function initHeroCanvas() {
  const canvas = document.getElementById('hero-canvas');
  if (!canvas) return;

  const ctx = canvas.getContext('2d');
  let width, height;
  let particles = [];
  let animationId;

  const PARTICLE_COUNT = 60;
  const MAX_DIST = 150;

  class Particle {
    constructor() {
      this.reset();
    }

    reset() {
      this.x = Math.random() * width;
      this.y = Math.random() * height;
      this.vx = (Math.random() - 0.5) * 0.4;
      this.vy = (Math.random() - 0.5) * 0.4;
      this.radius = Math.random() * 1.5 + 0.5;
      this.opacity = Math.random() * 0.5 + 0.2;
    }

    update() {
      this.x += this.vx;
      this.y += this.vy;

      if (this.x < 0 || this.x > width) this.vx *= -1;
      if (this.y < 0 || this.y > height) this.vy *= -1;
    }

    draw() {
      ctx.beginPath();
      ctx.arc(this.x, this.y, this.radius, 0, Math.PI * 2);
      ctx.fillStyle = `rgba(139, 92, 246, ${this.opacity})`;
      ctx.fill();
    }
  }

  function resize() {
    const rect = canvas.parentElement.getBoundingClientRect();
    width = canvas.width = rect.width;
    height = canvas.height = rect.height;
  }

  function init() {
    resize();
    particles = Array.from({ length: PARTICLE_COUNT }, () => new Particle());
  }

  function drawLines() {
    for (let i = 0; i < particles.length; i++) {
      for (let j = i + 1; j < particles.length; j++) {
        const dx = particles[i].x - particles[j].x;
        const dy = particles[i].y - particles[j].y;
        const dist = Math.sqrt(dx * dx + dy * dy);

        if (dist < MAX_DIST) {
          const opacity = (1 - dist / MAX_DIST) * 0.15;
          ctx.beginPath();
          ctx.moveTo(particles[i].x, particles[i].y);
          ctx.lineTo(particles[j].x, particles[j].y);
          ctx.strokeStyle = `rgba(99, 102, 241, ${opacity})`;
          ctx.lineWidth = 0.5;
          ctx.stroke();
        }
      }
    }
  }

  function animate() {
    ctx.clearRect(0, 0, width, height);

    particles.forEach((p) => {
      p.update();
      p.draw();
    });

    drawLines();
    animationId = requestAnimationFrame(animate);
  }

  init();
  animate();

  window.addEventListener('resize', () => {
    resize();
    particles.forEach((p) => {
      if (p.x > width) p.x = width;
      if (p.y > height) p.y = height;
    });
  });
}
