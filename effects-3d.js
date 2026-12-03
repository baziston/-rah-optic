/* ============================================================
   Rah Optic — تعامل‌های لایه سه‌بعدی
   پیشرفت اسکرول، هدر شیشه‌ای، ریل بخش‌ها، ورود نرم بخش‌ها، تیلت کارت‌ها.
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
      updateRail();
      ticking = false;
    });
  }

  /* ---------- ریل بخش‌های صفحه ---------- */
  var rail = null;
  var railItems = [];

  function toFa(value) {
    return String(value).replace(/\d/g, function (d) { return '۰۱۲۳۴۵۶۷۸۹'.charAt(Number(d)); });
  }

  function buildRail() {
    if (rail) { rail.remove(); rail = null; }
    railItems = [];

    var page = document.querySelector('.site-page.active');
    if (!page) return;

    var sections = Array.prototype.filter.call(page.children, function (child) {
      return child.tagName === 'SECTION' && child.offsetHeight > 120;
    });
    if (sections.length < 2) return;

    rail = document.createElement('div');
    rail.className = 'section-rail';
    rail.setAttribute('role', 'navigation');
    rail.setAttribute('aria-label', 'پیمایش بخش‌های صفحه');

    sections.forEach(function (section, index) {
      var button = document.createElement('button');
      button.type = 'button';
      button.setAttribute('aria-label', 'رفتن به بخش ' + toFa(index + 1));
      button.addEventListener('click', function () {
        var top = section.getBoundingClientRect().top + window.pageYOffset - 86;
        window.scrollTo({ top: Math.max(0, top), behavior: reduceMotion ? 'auto' : 'smooth' });
      });
      rail.appendChild(button);
      railItems.push({ button: button, section: section });
    });

    document.body.appendChild(rail);
    requestAnimationFrame(function () { if (rail) rail.classList.add('is-ready'); });
    updateRail();
  }

  function updateRail() {
    if (!railItems.length) return;
    var line = window.innerHeight * 0.45;
    var activeIndex = 0;
    railItems.forEach(function (item, index) {
      if (item.section.getBoundingClientRect().top <= line) activeIndex = index;
    });
    railItems.forEach(function (item, index) {
      item.button.classList.toggle('is-active', index === activeIndex);
    });
  }

  window.addEventListener('scroll', onScroll, { passive: true });
  onScroll();
  buildRail();

  if ('MutationObserver' in window) {
    var railTimer = null;
    document.querySelectorAll('.site-page').forEach(function (page) {
      new MutationObserver(function () {
        clearTimeout(railTimer);
        railTimer = setTimeout(buildRail, 160);
      }).observe(page, { attributes: true, attributeFilter: ['class'] });
    });
  }

  window.addEventListener('resize', function () { updateRail(); });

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
      '.account-aside',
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

  /* ---------- تیلت کارت محصول و کارت‌های مزیت (رویداد واگذارشده) ---------- */
  if (!reduceMotion && !isTouch) {
    var activeTilt = null;

    function resetTilt(el) {
      if (!el) return;
      el.style.setProperty('--rx', '0deg');
      el.style.setProperty('--ry', '0deg');
      el.style.setProperty('--mx', '50%');
      el.style.setProperty('--my', '0%');
      el.style.setProperty('--benefit-rx', '0deg');
      el.style.setProperty('--benefit-ry', '0deg');
    }

    document.addEventListener('pointermove', function (e) {
      var target = e.target && e.target.closest ? e.target.closest('.product-card, .benefits > div') : null;

      if (activeTilt && activeTilt !== target) { resetTilt(activeTilt); activeTilt = null; }
      if (!target) return;

      var rect = target.getBoundingClientRect();
      if (!rect.width || !rect.height) return;

      var px = (e.clientX - rect.left) / rect.width;
      var py = (e.clientY - rect.top) / rect.height;

      if (target.classList.contains('product-card')) {
        target.style.setProperty('--ry', ((px - 0.5) * 9).toFixed(2) + 'deg');
        target.style.setProperty('--rx', ((0.5 - py) * 7).toFixed(2) + 'deg');
        target.style.setProperty('--mx', (px * 100).toFixed(1) + '%');
        target.style.setProperty('--my', (py * 100).toFixed(1) + '%');
      } else {
        target.style.setProperty('--benefit-ry', ((px - 0.5) * 6).toFixed(2) + 'deg');
        target.style.setProperty('--benefit-rx', ((0.5 - py) * 6).toFixed(2) + 'deg');
      }
      activeTilt = target;
    }, { passive: true });

    document.addEventListener('pointerleave', function () {
      if (!activeTilt) return;
      resetTilt(activeTilt);
      activeTilt = null;
    }, { passive: true });
  }

  /* ---------- نرم‌سازی لینک‌های لنگری داخل همان صفحه ---------- */
  document.addEventListener('click', function (e) {
    var link = e.target && e.target.closest ? e.target.closest('a[href^="#"]') : null;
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
