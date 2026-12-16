/* حركة هادئة للموقع: ظهور تدريجي عند التمرير، وعدّادات، وإضاءة البطاقات، وظل الرأس — كبسولات قانونية */
(function () {
  'use strict';
  var d = document, root = d.documentElement;
  var still = false; // الحركة مطلوبة من المالك صراحة
  // ظل الرأس عند التمرير
  var top = d.querySelector('.top');
  if (top) { var sc = function () { top.classList.toggle('scrolled', scrollY > 8); }; addEventListener('scroll', sc, { passive: true }); sc(); }

  // شرائح أحدث الكبسولات: تقليب تلقائي كل 6 ثوانٍ، ويتوقف عند المرور، ويدعم السحب على الجوال
  Array.prototype.forEach.call(d.querySelectorAll('[data-sld]'), function (box) {
    var sl = box.querySelectorAll('.sl'), dots = box.querySelectorAll('.sl-dots button'), bar = box.querySelector('.sl-bar i');
    if (sl.length < 2) return;
    var i = 0, T = 6000, tm = null, hold = false;
    box.style.setProperty('--sl-d', T / 1000 + 's');
    function go(k) {
      sl[i].classList.remove('on'); if (dots[i]) dots[i].classList.remove('on');
      i = (k + sl.length) % sl.length;
      sl[i].classList.add('on'); if (dots[i]) dots[i].classList.add('on');
      box.classList.remove('run'); void box.offsetWidth; box.classList.add('run');
      plan();
    }
    function plan() { clearTimeout(tm); tm = setTimeout(function () { if (hold || d.hidden) { plan(); return; } go(i + 1); }, T); }
    box.addEventListener('mouseenter', function () { hold = true; });
    box.addEventListener('mouseleave', function () { hold = false; plan(); });
    Array.prototype.forEach.call(dots, function (b, k) { b.addEventListener('click', function (e) { e.preventDefault(); go(k); }); });
    var nx = box.querySelector('.sl-n'), pv = box.querySelector('.sl-p');
    if (nx) nx.addEventListener('click', function (e) { e.preventDefault(); go(i + 1); });
    if (pv) pv.addEventListener('click', function (e) { e.preventDefault(); go(i - 1); });
    var x0 = null;
    box.addEventListener('touchstart', function (e) { x0 = e.touches[0].clientX; }, { passive: true });
    box.addEventListener('touchend', function (e) { if (x0 === null) return; var dx = e.changedTouches[0].clientX - x0; x0 = null; if (Math.abs(dx) > 40) go(i + (dx > 0 ? 1 : -1)); });
    box.classList.add('run'); plan();
  });
  // عمود المستجدات: سرعة ثابتة مهما طال المحتوى
  Array.prototype.forEach.call(d.querySelectorAll('.nws-t'), function (t) { var h = t.scrollHeight / 2; t.style.setProperty('--nws-d', Math.max(25, h / 28) + 's'); });
  // عدّادات الأرقام
  function fmt(n) { return Math.round(n).toLocaleString('en-US'); }
  function count(el) {
    var to = +el.dataset.n; if (!to || still) { el.textContent = fmt(to || 0); return; }
    var t0 = null, dur = 1400 + Math.min(900, to / 20);
    var step = function (t) { if (!t0) t0 = t; var k = Math.min(1, (t - t0) / dur); el.textContent = fmt(to * (1 - Math.pow(1 - k, 3))); if (k < 1) requestAnimationFrame(step); };
    el.textContent = '0'; requestAnimationFrame(step);
  }
  var nums = d.querySelectorAll('[data-n]');
  // ظهور تدريجي
  var sel = 'main .sec-h,main .card,main .ctile,main .feat,main .mini,main .tool,main .band-links a,main .bk-home,main .me,main .stats li,main .law-c,main .cat-c';
  var els = Array.prototype.filter.call(d.querySelectorAll(sel), function (e) { return !e.closest('.hx'); });
  if (!('IntersectionObserver' in window) || still) { Array.prototype.forEach.call(nums, function (e) { e.textContent = fmt(+e.dataset.n || 0); }); return; }
  root.classList.add('fx');
  var io = new IntersectionObserver(function (es) {
    es.forEach(function (e) {
      if (!e.isIntersecting) return;
      var el = e.target; io.unobserve(el);
      if (el.dataset.n !== undefined && el.tagName === 'B') { count(el); return; }
      // تأخير متدرج للعناصر المتجاورة
      var sib = el.parentNode ? Array.prototype.indexOf.call(el.parentNode.children, el) : 0;
      el.style.transitionDelay = Math.min(sib, 6) * 70 + 'ms';
      el.classList.add('in');
      setTimeout(function () { el.style.transitionDelay = ''; }, 1200);
    });
  }, { rootMargin: '0px 0px -8% 0px', threshold: 0.08 });
  els.slice(0, 400).forEach(function (e) {
    var r = e.getBoundingClientRect();
    if (r.top < innerHeight * 0.92) return; // ما يظهر أول التحميل لا يُخفى
    e.classList.add('rv'); io.observe(e);
  });
  Array.prototype.forEach.call(nums, function (e) { io.observe(e); });
  // إضاءة تتبع المؤشر على البطاقات
  if (matchMedia('(hover:hover)').matches) {
    d.addEventListener('pointermove', function (ev) {
      var c = ev.target.closest && ev.target.closest('.card,.tool,.ctile,.gc,.mini,.feat'); if (!c) return;
      var r = c.getBoundingClientRect(); c.style.setProperty('--mx', (ev.clientX - r.left) + 'px'); c.style.setProperty('--my', (ev.clientY - r.top) + 'px');
    }, { passive: true });
    var show = d.querySelector('.hx-show'), hx = d.querySelector('.hx');
    if (show && hx) hx.addEventListener('pointermove', function (ev) {
      var r = hx.getBoundingClientRect(), x = (ev.clientX - r.left) / r.width - .5, y = (ev.clientY - r.top) / r.height - .5;
      show.style.transform = 'perspective(1200px) rotateY(' + (x * 5) + 'deg) rotateX(' + (-y * 4) + 'deg)';
    });
  }
})();
