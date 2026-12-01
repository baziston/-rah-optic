/* ============================================================
   Rah Optic — تعامل‌های لایه سه‌بعدی
   پیشرفت اسکرول، هدر شیشه‌ای، ورود نرم بخش‌ها، تیلت کارت‌ها.
   ============================================================ */
(function () {
  'use strict';

  var reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var isTouch = window.matchMedia('(hover: none)').matches;

  /* ---------- نوار پیشرفت اسکرول ---------- */
  var bar = document.createElement('div');
  bar.className = 'scroll-progress';
  bar.setAttribute('aria-hidden', 'true');
  document.body.appendChild(bar);

  /* ---------- وضعیت هدر ---------- */
  var header = document.querySelector('.site-header');

  var ticking = false;
  function onScroll() {
    if (ticking) return;
    ticking = true;
    requestAnimationFrame(function () {
      var top = window.scrollY || document.documentElement.scrollTop;
      var height = document.documentElement.scrollHeight - window.innerHeight;
      var pct = height > 0 ? (top / height) * 100 : 0;
      bar.style.width = pct.toFixed(2) + '%';
      if (header) header.classList.toggle('is-scrolled', top > 12);
      ticking = false;
    });
  }
  window.addEventListener('scroll', onScroll, { passive: true });
  onScroll();

  /* ---------- ورود نرم بخش‌ها ---------- */
  if (!reduceMotion && 'IntersectionObserver' in window) {
    var revealSelector = [
      '.section-head',
      '.category-card',
      '.benefits > div',
      '.home-story',
      '.contact-section',
      '.lens-copy',
      '.lens-visual',
      '.advisor-heading',
      '.about-copy',
      '.packaging-card',
      '.site-footer .footer-grid > div'
    ].join(',');

    var targets = document.querySelectorAll(revealSelector);
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) return;
        var el = entry.target;
        var siblings = el.parentElement ? Array.prototype.indexOf.call(el.parentElement.children, el) : 0;
        el.style.transitionDelay = Math.min(siblings, 5) * 55 + 'ms';
        el.classList.add('is-in');
        io.unobserve(el);
      });
    }, { threshold: 0.12, rootMargin: '0px 0px -6% 0px' });

    targets.forEach(function (el) {
      el.classList.add('reveal');
      io.observe(el);
    });
  }

  /* ---------- تیلت کارت محصول (رویداد واگذارشده) ---------- */
  if (!reduceMotion && !isTouch) {
    var activeTilt = null;

    document.addEventListener('pointermove', function (e) {
      var card = e.target.closest ? e.target.closest('.product-card') : null;

      if (activeTilt && activeTilt !== card) {
        activeTilt.style.setProperty('--rx', '0deg');
        activeTilt.style.setProperty('--ry', '0deg');
        activeTilt.style.setProperty('--mx', '50%');
        activeTilt.style.setProperty('--my', '0%');
        activeTilt = null;
      }
      if (!card) return;

      var rect = card.getBoundingClientRect();
      if (!rect.width || !rect.height) return;

      var px = (e.clientX - rect.left) / rect.width;
      var py = (e.clientY - rect.top) / rect.height;

      card.style.setProperty('--ry', ((px - 0.5) * 9).toFixed(2) + 'deg');
      card.style.setProperty('--rx', ((0.5 - py) * 7).toFixed(2) + 'deg');
      card.style.setProperty('--mx', (px * 100).toFixed(1) + '%');
      card.style.setProperty('--my', (py * 100).toFixed(1) + '%');
      activeTilt = card;
    }, { passive: true });

    document.addEventListener('pointerleave', function () {
      if (!activeTilt) return;
      activeTilt.style.setProperty('--rx', '0deg');
      activeTilt.style.setProperty('--ry', '0deg');
      activeTilt = null;
    }, { passive: true });
  }

  /* ---------- نرم‌سازی لینک‌های لنگری داخل همان صفحه ---------- */
  document.addEventListener('click', function (e) {
    var link = e.target.closest ? e.target.closest('a[href^="#"]') : null;
    if (!link) return;
    if (link.hasAttribute('data-page')) return; // مسیریابی صفحات داخلی
    var id = link.getAttribute('href').slice(1);
    if (!id) return;
    var target = document.getElementById(id);
    if (!target) return;
    e.preventDefault();
    target.scrollIntoView({ behavior: reduceMotion ? 'auto' : 'smooth', block: 'start' });
  });
})();
