/* ============================================================
   Rah Optic — حساب کاربری نمایشی
   ثبت‌نام، ورود و خروج فقط روی همین مرورگر (localStorage) انجام می‌شود.
   این پیاده‌سازی جایگزین احراز هویت واقعی فروشگاه نیست: رمز در مرورگر
   با یک تابع ساده ذخیره می‌شود و هیچ درخواستی به سرور ارسال نمی‌گردد.
   ============================================================ */
(function () {
  'use strict';

  var USERS_KEY = 'rahUsers';
  var SESSION_KEY = 'rahSession';

  var card = document.getElementById('accountCard');
  var label = document.getElementById('accountBtnLabel');
  var headerButton = document.getElementById('accountBtn');

  /* ---------------- ذخیره‌سازی ---------------- */
  function readUsers() {
    try {
      var list = JSON.parse(localStorage.getItem(USERS_KEY) || '[]');
      return Array.isArray(list) ? list : [];
    } catch (err) {
      return [];
    }
  }

  function writeUsers(list) {
    try {
      localStorage.setItem(USERS_KEY, JSON.stringify(list));
      return true;
    } catch (err) {
      return false;
    }
  }

  function readSession() {
    try {
      return JSON.parse(localStorage.getItem(SESSION_KEY) || 'null');
    } catch (err) {
      return null;
    }
  }

  function writeSession(session) {
    try { localStorage.setItem(SESSION_KEY, JSON.stringify(session)); } catch (err) {}
  }

  function clearSession() {
    try { localStorage.removeItem(SESSION_KEY); } catch (err) {}
  }

  /* ---------------- کمکی‌ها ---------------- */
  var PERSIAN = '۰۱۲۳۴۵۶۷۸۹';
  var ARABIC = '٠١٢٣٤٥٦٧٨٩';

  function normalizePhone(value) {
    return String(value || '')
      .replace(/[۰-۹]/g, function (d) { return String(PERSIAN.indexOf(d)); })
      .replace(/[٠-٩]/g, function (d) { return String(ARABIC.indexOf(d)); })
      .replace(/[^\d]/g, '');
  }

  function demoHash(text) {
    var hash = 5381;
    var source = String(text || '');
    for (var i = 0; i < source.length; i++) {
      hash = ((hash << 5) + hash + source.charCodeAt(i)) | 0;
    }
    return 'd' + (hash >>> 0).toString(36) + '.' + source.length.toString(36);
  }

  function escapeHtml(value) {
    return String(value == null ? '' : value).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }

  function formatDate(iso) {
    try {
      return new Intl.DateTimeFormat('fa-IR', { dateStyle: 'medium' }).format(new Date(iso));
    } catch (err) {
      return String(iso || '').slice(0, 10);
    }
  }

  function initials(name) {
    var parts = String(name || '').trim().split(/\s+/).slice(0, 2);
    return parts.map(function (part) { return part.charAt(0); }).join('') || '؟';
  }

  function currentUser() {
    var session = readSession();
    if (!session || !session.phone) return null;
    var found = readUsers().filter(function (user) { return user.phone === session.phone; })[0];
    return found || null;
  }

  function notify(form, message, state) {
    var el = form ? form.querySelector('.account-status') : null;
    if (!el) return;
    el.textContent = message || '';
    el.dataset.state = state || '';
  }

  function toast(message) {
    if (typeof window.toast === 'function') window.toast(message);
  }

  /* ---------------- نمایش ---------------- */
  function renderHeader() {
    var user = currentUser();
    if (label) label.textContent = user ? String(user.name || 'حساب من').split(' ')[0] : 'ورود / ثبت‌نام';
    if (headerButton) headerButton.classList.toggle('is-user', !!user);
  }

  function authMarkup() {
    return '' +
      '<div class="account-tabs" role="tablist">' +
        '<button type="button" class="account-tab is-active" data-tab="login" role="tab" aria-selected="true">ورود</button>' +
        '<button type="button" class="account-tab" data-tab="register" role="tab" aria-selected="false">ثبت‌نام</button>' +
      '</div>' +
      '<form class="account-form" id="loginForm" novalidate>' +
        '<label>شماره موبایل<input id="loginPhone" type="tel" inputmode="tel" autocomplete="username" required placeholder="۰۹۱۲۱۲۳۴۵۶۷"></label>' +
        '<label>رمز عبور<input id="loginPass" type="password" autocomplete="current-password" required placeholder="رمز عبور"></label>' +
        '<button class="btn btn-gold full" type="submit">ورود به حساب</button>' +
        '<p class="account-status" role="status" aria-live="polite"></p>' +
      '</form>' +
      '<form class="account-form" id="registerForm" novalidate hidden>' +
        '<div class="account-grid">' +
          '<label>نام و نام خانوادگی<input id="regName" autocomplete="name" required placeholder="نام کامل"></label>' +
          '<label>شماره موبایل<input id="regPhone" type="tel" inputmode="tel" autocomplete="tel" required placeholder="۰۹۱۲۱۲۳۴۵۶۷"></label>' +
        '</div>' +
        '<label>ایمیل (اختیاری)<input id="regEmail" type="email" autocomplete="email" placeholder="name@example.com"></label>' +
        '<div class="account-grid">' +
          '<label>رمز عبور<input id="regPass" type="password" autocomplete="new-password" required placeholder="حداقل ۶ نویسه"></label>' +
          '<label>تکرار رمز عبور<input id="regPass2" type="password" autocomplete="new-password" required placeholder="تکرار رمز"></label>' +
        '</div>' +
        '<label class="account-consent"><input id="regTerms" type="checkbox" required> قوانین فروشگاه و شرایط استفاده را می‌پذیرم.</label>' +
        '<button class="btn btn-gold full" type="submit">ساخت حساب کاربری</button>' +
        '<p class="account-status" role="status" aria-live="polite"></p>' +
      '</form>';
  }

  function profileMarkup(user) {
    return '' +
      '<div class="account-profile">' +
        '<div class="account-avatar" aria-hidden="true">' + escapeHtml(initials(user.name)) + '</div>' +
        '<div class="account-profile__meta">' +
          '<strong>' + escapeHtml(user.name) + '</strong>' +
          '<span>' + escapeHtml(user.phone) + '</span>' +
          (user.email ? '<span>' + escapeHtml(user.email) + '</span>' : '') +
          '<small>عضویت از ' + escapeHtml(formatDate(user.createdAt)) + '</small>' +
        '</div>' +
      '</div>' +
      '<div class="account-summary">' +
        '<div><small>سفارش‌ها</small><strong>۰</strong></div>' +
        '<div><small>درخواست تعمیر</small><strong>۰</strong></div>' +
        '<div><small>علاقه‌مندی‌ها</small><strong>۰</strong></div>' +
      '</div>' +
      '<div class="account-actions">' +
        '<a class="btn btn-dark" href="#products-page" data-page="products-page">ادامه خرید</a>' +
        '<button class="btn btn-outline-dark" type="button" id="accountLogout">خروج از حساب</button>' +
      '</div>' +
      '<p class="account-note">این حساب نمایشی است و اطلاعات آن فقط در حافظه همین مرورگر ذخیره می‌شود. برای فروشگاه واقعی، ثبت‌نام و ورود باید روی سرور و با احراز هویت امن انجام شود.</p>';
  }

  function bind() {
    if (!card) return;

    var tabs = card.querySelectorAll('.account-tab');
    tabs.forEach(function (tab) {
      tab.addEventListener('click', function () {
        tabs.forEach(function (item) {
          var on = item === tab;
          item.classList.toggle('is-active', on);
          item.setAttribute('aria-selected', on ? 'true' : 'false');
        });
        var login = card.querySelector('#loginForm');
        var register = card.querySelector('#registerForm');
        if (login) login.hidden = tab.dataset.tab !== 'login';
        if (register) register.hidden = tab.dataset.tab !== 'register';
      });
    });

    var loginForm = card.querySelector('#loginForm');
    if (loginForm) {
      loginForm.addEventListener('submit', function (event) {
        event.preventDefault();
        var phone = normalizePhone(card.querySelector('#loginPhone').value);
        var password = card.querySelector('#loginPass').value;
        if (!/^09\d{9}$/.test(phone)) {
          notify(loginForm, 'شماره موبایل معتبر نیست؛ نمونه درست: ۰۹۱۲۱۲۳۴۵۶۷.', 'error');
          return;
        }
        if (password.length < 6) {
          notify(loginForm, 'رمز عبور باید حداقل ۶ نویسه باشد.', 'error');
          return;
        }
        var user = readUsers().filter(function (item) { return item.phone === phone; })[0];
        if (!user || user.password !== demoHash(password)) {
          notify(loginForm, 'شماره موبایل یا رمز عبور درست نیست.', 'error');
          return;
        }
        writeSession({ phone: phone, at: new Date().toISOString() });
        render();
        toast('به راه اپتیک خوش آمدید.');
      });
    }

    var registerForm = card.querySelector('#registerForm');
    if (registerForm) {
      registerForm.addEventListener('submit', function (event) {
        event.preventDefault();
        var name = card.querySelector('#regName').value.trim();
        var phone = normalizePhone(card.querySelector('#regPhone').value);
        var email = card.querySelector('#regEmail').value.trim();
        var password = card.querySelector('#regPass').value;
        var repeat = card.querySelector('#regPass2').value;
        var terms = card.querySelector('#regTerms').checked;

        if (name.length < 3) {
          notify(registerForm, 'نام و نام خانوادگی را کامل وارد کنید.', 'error');
          return;
        }
        if (!/^09\d{9}$/.test(phone)) {
          notify(registerForm, 'شماره موبایل باید با ۰۹ شروع شود و ۱۱ رقم باشد.', 'error');
          return;
        }
        if (email && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
          notify(registerForm, 'ایمیل وارد‌شده معتبر نیست.', 'error');
          return;
        }
        if (password.length < 6) {
          notify(registerForm, 'رمز عبور باید حداقل ۶ نویسه باشد.', 'error');
          return;
        }
        if (password !== repeat) {
          notify(registerForm, 'رمز عبور و تکرار آن یکسان نیست.', 'error');
          return;
        }
        if (!terms) {
          notify(registerForm, 'پذیرش قوانین فروشگاه برای ثبت‌نام لازم است.', 'error');
          return;
        }

        var users = readUsers();
        if (users.some(function (item) { return item.phone === phone; })) {
          notify(registerForm, 'این شماره موبایل قبلاً ثبت‌نام کرده است؛ از تب ورود استفاده کنید.', 'error');
          return;
        }

        users.push({
          name: name,
          phone: phone,
          email: email,
          password: demoHash(password),
          createdAt: new Date().toISOString()
        });

        if (!writeUsers(users)) {
          notify(registerForm, 'حافظه مرورگر پر شده است؛ ثبت‌نام انجام نشد.', 'error');
          return;
        }

        writeSession({ phone: phone, at: new Date().toISOString() });
        render();
        toast('حساب کاربری ساخته شد؛ خوش آمدید.');
      });
    }

    var logout = card.querySelector('#accountLogout');
    if (logout) {
      logout.addEventListener('click', function () {
        clearSession();
        render();
        toast('از حساب کاربری خارج شدید.');
      });
    }
  }

  function render() {
    renderHeader();
    if (!card) return;
    var user = currentUser();
    card.innerHTML = user ? profileMarkup(user) : authMarkup();
    bind();
  }

  render();

  /* اگر مرورگر در تب دیگری تغییر کرد، وضعیت هدر به‌روز شود */
  window.addEventListener('storage', function (event) {
    if (event.key === USERS_KEY || event.key === SESSION_KEY) render();
  });

  window.rahAuth = { users: readUsers, current: currentUser, key: USERS_KEY };
})();
