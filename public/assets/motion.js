/* ==========================================================
   Motion: smooth scroll (Lenis), scroll reveals, hero drift.
   Everything is skipped for visitors who ask for reduced motion.
   ========================================================== */
(function () {
  'use strict';

  if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;

  /* 1. Smooth scroll: wheel input glides and settles instead of stepping. */
  var lenis = null;
  if (window.Lenis) {
    lenis = new window.Lenis({ lerp: 0.1, smoothWheel: true, anchors: true });
    (function raf(t) { lenis.raf(t); requestAnimationFrame(raf); })(performance.now());
    window.ceymerLenis = lenis;
  }

  /* 2. Reveals: blocks below the fold start low and transparent, then
        rise into place once they are well inside the screen. Groups of
        cards cascade with a short stagger. */
  var groups = [
    '.d-head', '.d-svc-item', '.d-card', '.d-why > *', '.d-about-logo',
    '.d-about-copy > *', '.d-team-card', '.d-ask', '.d-release',
    '.d-contact-box', '.d-player-load',
    /* full-width pages such as /local */
    '.sec-head', '.group-title', '.card', '.step', '.feat-card',
    '.honest .wrap > *', '.about .wrap > *', '.faq details', '.contact .wrap > *'
  ];
  var targets = [];
  var vh = window.innerHeight;
  groups.forEach(function (sel) {
    var seen = new Map();
    document.querySelectorAll(sel).forEach(function (el) {
      if (el.closest('.d-hero, [data-stack] > .hero') || el.classList.contains('reveal')) return;
      if (el.getBoundingClientRect().top < vh * 0.9) return; /* already on screen: leave it */
      var parent = el.parentElement;
      var i = seen.get(parent) || 0;
      seen.set(parent, i + 1);
      el.style.setProperty('--rd', Math.min(i, 5) * 0.08 + 's');
      el.classList.add('reveal');
      targets.push(el);
    });
  });
  if ('IntersectionObserver' in window && targets.length) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (!e.isIntersecting) return;
        e.target.classList.add('in');
        io.unobserve(e.target);
      });
    }, { rootMargin: '0px 0px -12% 0px' });
    targets.forEach(function (el) { io.observe(el); });
    /* A jump (anchor link, Home/End key) can skip right past a block, so
       anything already above the screen is shown too. */
    var sweep = function () {
      targets = targets.filter(function (el) {
        if (el.classList.contains('in')) return false;
        if (el.getBoundingClientRect().top < 0) { el.classList.add('in'); io.unobserve(el); return false; }
        return true;
      });
    };
    var sweepTick = false;
    var onSweep = function () { if (targets.length && !sweepTick) { sweepTick = true; requestAnimationFrame(function () { sweepTick = false; sweep(); }); } };
    if (lenis) lenis.on('scroll', onSweep); else window.addEventListener('scroll', onSweep, { passive: true });
    window.addEventListener('load', sweep);
  } else {
    targets.forEach(function (el) { el.classList.add('in'); });
  }

  /* 3. Stacked sections: each section is a card that sticks in place
        while the next one slides up over it; the covered card eases back
        and darkens a little. A section taller than the screen sticks only
        once its bottom edge is in view, so none of it gets hidden. */
  var stack = document.querySelector('.stack, [data-stack]');
  var cards = stack ? Array.prototype.slice.call(stack.querySelectorAll(':scope > .d-hero, :scope > .d-section, :scope > header.hero, :scope > section')) : [];
  var tops = [];
  var head = document.querySelector('.site-head, body > .nav');
  function measure() {
    var headH = head ? head.offsetHeight : 0;
    var vh2 = window.innerHeight;
    tops = cards.map(function (el) {
      var t = Math.min(headH, vh2 - el.offsetHeight);
      el.style.setProperty('--st', t + 'px');
      return t;
    });
  }
  function stackPaint() {
    var vh2 = window.innerHeight;
    for (var i = 1; i < cards.length - 0; i++) {
      var next = cards[i + 1];
      if (!next) continue;
      var nt = tops[i + 1];
      var r = next.getBoundingClientRect().top;
      var p = 1 - (r - nt) / Math.max(vh2 - nt, 1);
      p = Math.min(Math.max(p, 0), 1);
      cards[i].style.setProperty('--sc', (1 - p * 0.04).toFixed(4));
      cards[i].style.setProperty('--dim', (p * 0.45).toFixed(3));
    }
  }
  if (cards.length > 1) {
    stack.classList.add('stack-on');
    measure();
    window.addEventListener('resize', function () { measure(); stackPaint(); });
    window.addEventListener('load', function () { measure(); stackPaint(); });
    var stackTick = false;
    var onStack = function () { if (!stackTick) { stackTick = true; requestAnimationFrame(function () { stackTick = false; stackPaint(); }); } };
    if (lenis) lenis.on('scroll', onStack); else window.addEventListener('scroll', onStack, { passive: true });
    stackPaint();
  }

  /* 4. Hero drift: as you scroll past the hero it eases back, softens
        and fades, so the next section feels like it rises over it. */
  var hero = document.querySelector('.d-hero, [data-stack] > .hero');
  if (hero) {
    var ticking = false;
    var paint = function () {
      ticking = false;
      var h = hero.offsetHeight || 1;
      var p = Math.min(Math.max(window.scrollY / h, 0), 1);
      hero.style.opacity = String(1 - p * 0.85);
      hero.style.translate = '0 ' + (p * h * 0.25).toFixed(1) + 'px';
      hero.style.filter = p > 0.01 ? 'blur(' + (p * 6).toFixed(2) + 'px)' : '';
    };
    var onScroll = function () { if (!ticking) { ticking = true; requestAnimationFrame(paint); } };
    if (lenis) lenis.on('scroll', onScroll); else window.addEventListener('scroll', onScroll, { passive: true });
    paint();
  }
})();
