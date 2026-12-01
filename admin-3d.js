/* Subtle pointer tilt for admin surfaces; disabled for touch and reduced-motion users. */
(function () {
  'use strict';
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches || !window.matchMedia('(hover: hover) and (pointer: fine)').matches) return;

  var active = null;
  function reset(card) {
    if (!card) return;
    card.style.setProperty('--admin-rx', '0deg');
    card.style.setProperty('--admin-ry', '0deg');
    card.style.setProperty('--admin-z', '0px');
  }

  document.addEventListener('pointermove', function (event) {
    var card = event.target.closest('.stat, .panel');
    if (active && active !== card) reset(active);
    active = card;
    if (!card) return;
    var rect = card.getBoundingClientRect();
    if (!rect.width || !rect.height) return;
    var px = (event.clientX - rect.left) / rect.width;
    var py = (event.clientY - rect.top) / rect.height;
    card.style.setProperty('--admin-rx', ((.5 - py) * 2.2).toFixed(2) + 'deg');
    card.style.setProperty('--admin-ry', ((px - .5) * 2.6).toFixed(2) + 'deg');
    card.style.setProperty('--admin-z', '3px');
  }, { passive: true });

  document.addEventListener('pointerleave', function () {
    reset(active);
    active = null;
  }, { passive: true });
})();
