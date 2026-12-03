/* ============================================================
   Rah Optic — مدیریت کاربران در پنل
   کاربران ثبت‌نام‌شده در نمونه فروشگاه (کلید rahUsers در localStorage)
   را می‌خواند و در یک نمای مستقل در پنل نمایش می‌دهد.
   این پنل نمایشی است و هیچ درخواستی به سرور ارسال نمی‌کند.
   ============================================================ */
(function () {
  'use strict';

  var USERS_KEY = 'rahUsers';
  var SESSION_KEY = 'rahSession';

  var nav = document.querySelector('.nav');
  var main = document.querySelector('main.main') || document.querySelector('.main');
  if (!nav || !main) return;

  var style = document.createElement('style');
  style.textContent =
    '#customers{display:none}#customers.active{display:block}' +
    '.user-empty{padding:22px;text-align:center;color:#77838b;font-size:13px;border:1px dashed #dfe3e5;border-radius:12px}' +
    '.user-name{display:flex;align-items:center;gap:9px}' +
    '.user-badge{display:grid;place-items:center;width:30px;height:30px;border-radius:50%;background:linear-gradient(145deg,#1b2e3b,#0e1b24);color:#e9d7ad;font-size:11px;font-weight:700;flex:0 0 auto}' +
    '.user-meta{color:#77838b;font-size:11px}';
  document.head.appendChild(style);

  /* ---------- دکمه راهیابی در منوی کنار ---------- */
  var navButton = document.createElement('button');
  navButton.type = 'button';
  navButton.dataset.view = 'customers';
  navButton.innerHTML = '<span>◎</span> کاربران';
  navButton.addEventListener('click', function () {
    if (typeof window.show === 'function') window.show('customers');
  });
  nav.appendChild(navButton);

  /* ---------- نمای کاربران ---------- */
  var section = document.createElement('section');
  section.className = 'view';
  section.id = 'customers';
  section.innerHTML =
    '<div class="panel">' +
      '<div class="panel-head"><h2>کاربران ثبت‌نام‌شده</h2><span class="muted" id="userSummary"></span></div>' +
      '<p class="muted">این فهرست از حساب‌های نمونه‌ای خوانده می‌شود که در بخش «حساب کاربری» سایت ساخته شده‌اند. برای فروشگاه واقعی، کاربران باید در پایگاه داده و با احراز هویت امن نگهداری شوند.</p>' +
      '<div class="table-wrap" style="margin-top:14px">' +
        '<table>' +
          '<thead><tr><th>کاربر</th><th>موبایل</th><th>ایمیل</th><th>تاریخ عضویت</th><th>عملیات</th></tr></thead>' +
          '<tbody id="userRows"></tbody>' +
        '</table>' +
      '</div>' +
    '</div>';
  main.appendChild(section);

  var rows = section.querySelector('#userRows');
  var summary = section.querySelector('#userSummary');

  function readUsers() {
    try {
      var list = JSON.parse(localStorage.getItem(USERS_KEY) || '[]');
      return Array.isArray(list) ? list : [];
    } catch (err) {
      return [];
    }
  }

  function escapeHtml(value) {
    return String(value == null ? '' : value).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }

  function initials(name) {
    return String(name || '').trim().split(/\s+/).slice(0, 2).map(function (part) {
      return part.charAt(0);
    }).join('') || '؟';
  }

  function formatDate(iso) {
    try {
      return new Intl.DateTimeFormat('fa-IR', { dateStyle: 'medium' }).format(new Date(iso));
    } catch (err) {
      return String(iso || '').slice(0, 10);
    }
  }

  function render() {
    var users = readUsers();
    if (summary) {
      summary.textContent = users.length
        ? 'مجموع ' + users.length.toLocaleString('fa-IR') + ' کاربر'
        : 'هنوز کاربری ثبت‌نام نکرده است';
    }

    if (!users.length) {
      rows.innerHTML = '<tr><td colspan="5"><div class="user-empty">هنوز حسابی در بخش «حساب کاربری» سایت ساخته نشده است. پس از ثبت‌نام، کاربران اینجا نمایش داده می‌شوند.</div></td></tr>';
      return;
    }

    rows.innerHTML = users.map(function (user, index) {
      return '<tr>' +
        '<td><div class="user-name"><span class="user-badge">' + escapeHtml(initials(user.name)) + '</span><div>' +
          '<b>' + escapeHtml(user.name) + '</b><div class="user-meta">' + escapeHtml(user.createdAt ? formatDate(user.createdAt) : '') + '</div>' +
        '</div></div></td>' +
        '<td>' + escapeHtml(user.phone) + '</td>' +
        '<td>' + (user.email ? escapeHtml(user.email) : '<span class="muted">—</span>') + '</td>' +
        '<td>' + escapeHtml(formatDate(user.createdAt)) + '</td>' +
        '<td><button class="smallbtn" type="button" data-remove="' + index + '">حذف</button></td>' +
      '</tr>';
    }).join('');
  }

  rows.addEventListener('click', function (event) {
    var button = event.target.closest ? event.target.closest('[data-remove]') : null;
    if (!button) return;
    if (!confirm('این کاربر از فهرست نمونه حذف شود؟')) return;

    var users = readUsers();
    var removed = users.splice(Number(button.dataset.remove), 1)[0];

    try {
      localStorage.setItem(USERS_KEY, JSON.stringify(users));
      if (removed) {
        var session = null;
        try { session = JSON.parse(localStorage.getItem(SESSION_KEY) || 'null'); } catch (err) {}
        if (session && session.phone === removed.phone) localStorage.removeItem(SESSION_KEY);
      }
    } catch (err) {
      alert('حافظه مرورگر پر شده است؛ حذف انجام نشد.');
      return;
    }
    render();
  });

  window.addEventListener('storage', function (event) {
    if (event.key === USERS_KEY) render();
  });

  render();
})();
