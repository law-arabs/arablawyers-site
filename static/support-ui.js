/* نافذة دردشة خدمة العملاء: تُحمَّل عند أول فتح. الأجوبة من /data/support.json، والفهم في static/support-core.js بنموذج static/support-model.json داخل المتصفح.
   لا يُرسل ما يكتبه الزائر إلى أي خادم، إلا إن فُتح النموذج اللغوي (ai.live) ووافق الزائر. المحادثة في sessionStorage وحده. الشرح: docs/SUPPORT.md. — الطلحي للمحاماة */
(function () {
  'use strict';
  window.ALSUPPORT = function (O) {
    var C = window.ALSC, D = null, M = null, KEY = 'al_sc', log = [], mode = '', busy = false, box, list, input, form, live, last = '', tested = null;
    var calm = matchMedia('(prefers-reduced-motion: reduce)').matches, small = matchMedia('(max-width:640px)');
    var esc = function (s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); };
    var ss = { get: function (k) { try { return sessionStorage.getItem(k); } catch (e) { return null; } }, set: function (k, v) { try { sessionStorage.setItem(k, v); } catch (e) {} }, del: function (k) { try { sessionStorage.removeItem(k); } catch (e) {} } };
    var I = function (p) { return '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + p + '</svg>'; };
    var ICON = {
      fees: I('<path d="M4 7h16v10H4z"/><circle cx="12" cy="12" r="2.5"/><path d="M7 10v4M17 10v4"/>'), '@tech': I('<path d="M14.5 5.5a4 4 0 0 0-5 5L4 16l4 4 5.5-5.5a4 4 0 0 0 5-5L16 12l-4-4z"/>'),
      '@lawyer': I('<path d="M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 6a2 2 0 0 1 2-2"/>'), start: I('<circle cx="12" cy="12" r="9"/><path d="m15.5 8.5-2 5-5 2 2-5z"/>')
    };
    var TILE = { fees: ['الأسعار والاشتراك', 'بكم، ومتى، وكيف تدفع'], '@tech': ['عندي مشكلة تقنية', 'دخول أو تحميل أو نتيجة ما تطلع'], '@lawyer': ['أبغى أكلم المحامي', 'اتصال أو استشارة أو طلب'], start: ['دلّني في الموقع', 'وين ألقى اللي أحتاجه؟'] };
    var ACT = { '@lawyer': 'أبغى أكلم المحامي', '@tech': 'عندي مشكلة تقنية', '@check': 'افحص متصفحي', '@report': 'أبغى أرسل بلاغ', '@brief': 'أكتب موضوعي للمحامي' };

    // ---------- الرسم ----------
    function rich(t) { // سطور تبدأ بشرطة أو رقم تصير قائمة، و**نص** غامق
      var out = '', kind = '';
      String(t).split('\n').forEach(function (l) {
        var m = /^(-|\d+\.) (.*)$/.exec(l), k = m ? (m[1] === '-' ? 'ul' : 'ol') : '';
        if (k !== kind) { if (kind) out += '</' + kind + '>'; if (k) out += '<' + k + '>'; kind = k; }
        l = esc(m ? m[2] : l).replace(/\*\*(.+?)\*\*/g, '<b>$1</b>').replace(/(0\d{9})/g, '<bdi>$1</bdi>');
        if (m) out += '<li>' + l + '</li>'; else if (l.trim()) out += '<p>' + l + '</p>';
      });
      return out + (kind ? '</' + kind + '>' : '');
    }
    function card(k) {
      var c = D.cards[k] || [];
      if (k === 'prices') return '<div class="sc-rows">' + c.map(function (r) { return '<a href="' + esc(r[3]) + '"><span><b>' + esc(r[0]) + '</b><small>' + esc(r[2]) + '</small></span><em>' + esc(r[1]) + '</em></a>'; }).join('') + '</div>';
      if (k === 'plans') return '<div class="sc-plans">' + c.map(function (r) { return '<a href="' + esc(r[3]) + '"><b>' + esc(r[0]) + '</b><em>' + esc(r[1]) + '</em><ul>' + r[2].filter(Boolean).map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul></a>'; }).join('') + '</div>';
      if (k === 'start') return '<div class="sc-rows">' + c.map(function (r) { return '<a href="' + esc(r[2]) + '"><span><b>' + esc(r[0]) + '</b><small>' + esc(r[1]) + '</small></span></a>'; }).join('') + '</div>';
      return '';
    }
    var title = function (x) { return ACT[x] || (D.e[x] || {}).t || ''; };
    function btns(b) {
      return !b || !b.length ? '' : '<div class="sc-acts">' + b.map(function (x, i) {
        var c = i ? '' : ' class="sc-1"';
        return x[1][0] === '@' ? '<button type="button"' + c + ' data-a="' + esc(x[1]) + '" data-n="' + esc(x[0]) + '">' + esc(x[0]) + '</button>' : '<a' + c + ' href="' + esc(x[1]) + '">' + esc(x[0]).replace(/(0\d{9})/, '<bdi>$1</bdi>') + '</a>';
      }).join('') + '</div>';
    }
    function chips(s, h) { s = (s || []).filter(title); return s.length ? '<div class="sc-next">' + (h ? '<p>' + esc(h) + '</p>' : '') + s.map(function (x) { return '<button type="button" data-a="' + esc(x[0] === '@' ? x : '@e:' + x) + '">' + esc(title(x)) + '</button>'; }).join('') + '</div>' : ''; }
    function rows(r) { return '<ul class="sc-chk">' + r.map(function (x) { return '<li class="' + x[0] + '"><i aria-hidden="true">' + ({ ok: '✓', warn: '!', bad: '×' })[x[0]] + '</i><span><b>' + esc(x[1]) + '</b>' + (x[2] ? '<small>' + esc(x[2]) + '</small>' : '') + '</span></li>'; }).join('') + '</ul>'; }
    function html(m) {
      if (m.u) return '<div class="sc-m sc-u"><div class="sc-b">' + esc(m.u).replace(/\n/g, '<br>') + '</div></div>';
      var e = m.e && D.e[m.e]; if (m.e && !e) return '';
      if (e) m = { t: e.a, card: e.card, b: e.b, s: e.s, alt: m.alt, h: e.t };
      return '<div class="sc-m"><div class="sc-b">' + (m.h ? '<h3>' + esc(m.h) + '</h3>' : '') + rich(m.t || '') + (m.card ? card(m.card) : '') + (m.rows ? rows(m.rows) : '') + (m.q ? '<blockquote>' + esc(m.q).replace(/\n/g, '<br>') + '</blockquote>' : '') + (m.o ? tiles(m.o) : '') + btns(m.b) + '</div>' +
        (m.alt ? '<div class="sc-next sc-alt"><button type="button" data-a="@alt:' + esc(m.alt.join(',')) + '">مو هذا سؤالي</button></div>' : '') + chips(m.s, m.sh) + '</div>';
    }
    function tiles(o) { return '<div class="sc-ways">' + o.map(function (x) { var a = x[2][0] === '@', t = (a ? 'button type="button" data-a="' : 'a href="') + esc(x[2]) + '"'; return '<' + t + '><b>' + esc(x[0]) + '</b><small>' + esc(x[1]).replace(/(0\d{9})/, '<bdi>$1</bdi>') + '</small></' + (a ? 'button' : 'a') + '>'; }).join('') + '</div>'; }
    function home() {
      var p = (D.pages.filter(function (r) { return new RegExp(r[0]).test(location.pathname); })[0] || [0, []])[1];
      return '<div class="sc-hi"><p><b>حيّاك الله!</b> اسألني عن الأسعار والاشتراك وحسابك وأي مشكلة في الموقع، وأجاوبك على طول. وإذا تبغى المحامي أوصلك له.</p><div class="sc-tiles">' + D.topics.map(function (x) {
        return '<button type="button" data-a="' + esc(x[0] === '@' ? x : '@e:' + x) + '">' + ICON[x] + '<b>' + esc(TILE[x][0]) + '</b><small>' + esc(TILE[x][1]) + '</small></button>'; }).join('') + '</div>' + chips(p, 'عن هذه الصفحة') + '</div>';
    }
    function draw() { list.innerHTML = home() + log.map(html).join(''); if (log.length) end(); else list.scrollTop = 0; }
    function end(el) {
      // يُعرض أول الجواب لا آخره إن كان أطول من النافذة
      var y = el && el.offsetHeight > list.clientHeight - 60 ? el.offsetTop - 12 : list.scrollHeight;
      list.scrollTo({ top: y, behavior: calm || !el ? 'auto' : 'smooth' });
    }
    function push(m) {
      log.push(m); if (log.length > 60) log = log.slice(-60);
      ss.set(KEY, JSON.stringify(log)); list.insertAdjacentHTML('beforeend', html(m)); end(list.lastElementChild);
      if (!m.u) live.textContent = list.lastElementChild.querySelector('.sc-b').innerText.slice(0, 600);
    }
    /** جواب بعد مهلة قصيرة تظهر فيها الأعمدة الثلاثة. work: وعد بالجواب أو الجواب نفسه. */
    function say(work) {
      busy = true; list.insertAdjacentHTML('beforeend', '<div class="sc-m sc-typing" aria-hidden="true"><div class="sc-b">' + O.mark + '</div></div>'); end(list.lastElementChild);
      return Promise.all([work, new Promise(function (ok) { setTimeout(ok, calm ? 0 : 420); })]).then(function (r) { return r[0]; }, function () { return { t: 'ما ضبطت معي الحين. جرّب مرة ثانية، أو اتصل على ' + D.phone + '.', b: [['اتصل ' + D.phone, 'tel:' + D.tel]] }; })
        .then(function (m) { var t = list.querySelector('.sc-typing'); if (t) t.remove(); busy = false; if (m) push(m); });
    }

    // ---------- الأجوبة ----------
    var CALL = function () { return ['اتصل ' + D.phone, 'tel:' + D.tel]; };
    function lawyer() {
      return { h: 'نوصلك بالمحامي', t: 'أنا رد آلي، والمحامي ما هو معنا في الدردشة. اختر اللي يناسبك:', o: [
        ['اتصل الحين', D.phone, 'tel:' + D.tel], ['استشارة بالجوال أو الفيديو', D.call[0], '/request?s=consult-call'],
        ['رأي مكتوب', D.call[1], '/request?s=opinion'], ['اكتب موضوعك هنا', 'وأنقله لك لنموذج الطلب', '@brief']],
        s: ['deadline', 'representation', 'secrecy'], sh: 'نرد على الطلبات خلال ' + D.reply + '. وإذا عندك مهلة أو جلسة قريبة اتصل ولا تنتظر.' };
    }
    function tech() { return { h: 'مشكلة تقنية', t: 'خلني أفحص متصفحك الحين وأقول لك وش لقيت، أو اختر مشكلتك:', b: [['افحص متصفحي', '@check']], s: ['login', 'password', 'verify', 'calc-result', 'templates-word', 'form-send', 'slow'] }; }
    function legal(q) {
      return { t: 'سؤالك عن حكم نظامي أو موضوع يخصك، وما أبغى أفتيك فيه وأنا رد آلي. عندك طريقين:', o: [
        ['المساعد النظامي', 'جواب عام من نصوص الأنظمة، بحساب مجاني', '/assistant#q=' + encodeURIComponent(C.hide(q).slice(0, 1500))], ['محامي يدرس حالتك', 'أنقل سؤالك لنموذج الطلب', '@send']], s: ['consult-call', 'fees', 'deadline'] };
    }
    function brief(q, kind) { // نص ينقله الزائر إلى نموذج الطلب ويرسله هو من هناك
      var sup = kind === 'support', t = C.hide(q), one = t.replace(/\s+/g, ' ');
      ss.set('al_req', JSON.stringify({ subject: (sup ? 'بلاغ: ' : '') + (one.length > 90 ? one.slice(0, 88) + '…' : one), details: sup ? t + '\n\n— بيانات فنية —\n' + env() : t }));
      return { t: 'جهّزت لك النص، **وما انرسل للحين**. افتح النموذج وراجعه، وأرسله من هناك بعد ما تدخل بحسابك.' + (t !== q.trim() ? '\n\nوأخفيت منه اللي يبين إنه رقم أو بريد.' : ''), q: t, b: [['افتح نموذج الطلب', '/request?from=chat' + (sup ? '&s=support' : '')], CALL()] };
    }
    function env() {
      var n = navigator, r = ['الصفحة: ' + location.pathname, 'المتصفح: ' + n.userAgent.slice(0, 220), 'الشاشة: ' + innerWidth + '×' + innerHeight, 'إصدار الموقع: ' + O.v];
      if (tested) r.push('الفحص: ' + tested.map(function (x) { return x[1] + (x[0] === 'ok' ? ' (سليم)' : ' (خلل)'); }).join('، '));
      return r.join('\n');
    }
    function check() {
      var r = [], t0 = Date.now(), ua = navigator.userAgent, fix = false;
      return fetch('/data/support.json?t=' + t0, { cache: 'no-store' }).then(function (res) {
        if (!res.ok) throw 0;
        var ms = Date.now() - t0, date = Date.parse(res.headers.get('date') || '');
        r.push(ms > 2500 ? ['warn', 'الاتصال بالموقع بطيء', 'أخذ الرد ' + (ms / 1000).toFixed(1) + ' ثانية. جرّب شبكة ثانية.'] : ['ok', 'الاتصال بالموقع']);
        if (date && Math.abs(date - Date.now()) > 300000) r.push(['bad', 'ساعة جهازك مو مضبوطة', 'خلها على التوقيت التلقائي، لأن الخطأ فيها يمنع الدخول.']);
        return res.json().then(function (x) { if (x.v !== O.v) { fix = true; r.push(['bad', 'متصفحك فاتح نسخة قديمة من الصفحة', 'اضغط "تحديث ملفات الموقع" تحت.']); } else r.push(['ok', 'إصدار الصفحة']); });
      }).catch(function () { r.push(['bad', 'متصفحك ما يوصل للموقع', 'شيّك على الاتصال، أو وقّف مانع الإعلانات أو VPN.']); }).then(function () {
        try { localStorage.setItem('al_t', '1'); localStorage.removeItem('al_t'); r.push([navigator.cookieEnabled ? 'ok' : 'bad', 'الحفظ في المتصفح', navigator.cookieEnabled ? '' : 'اسمح بملفات الارتباط لهذا الموقع.']); } catch (e) { r.push(['bad', 'متصفحك يمنع الحفظ', 'اطلع من التصفح الخاص، أو اسمح بملفات الارتباط لهذا الموقع.']); }
        if (/FBAN|FBAV|Instagram|Twitter|TikTok|musical_ly|Snapchat|Telegram|Line\/|; wv\)/i.test(ua)) r.push(['bad', 'فاتح الموقع من داخل تطبيق', 'افتحه في Safari أو Chrome. متصفحات التطبيقات تمنع دخول Google والتنزيل.']);
        return window.ALCTX ? true : new Promise(function (ok) { var t = setTimeout(function () { ok(false); }, 5000); document.addEventListener('al-ready', function () { clearTimeout(t); ok(true); }, { once: true }); });
      }).then(function (ok) {
        r.push(ok ? ['ok', 'خدمة تسجيل الدخول'] : ['bad', 'خدمة تسجيل الدخول ما اشتغلت', 'وقّف مانع الإعلانات في هذي الصفحة وحدّثها.']);
        tested = r; var bad = r.filter(function (x) { return x[0] !== 'ok'; }).length;
        return { h: 'نتيجة الفحص', t: bad ? 'لقيت شي ممكن يكون هو السبب:' : 'متصفحك واتصالك سليمين، ما لقيت فيهم خلل. إذا استمرت المشكلة حدّث ملفات الموقع، أو أرسل بلاغ وأضيف لك فيه نتيجة هذا الفحص.', rows: r, b: (fix || !bad ? [['تحديث ملفات الموقع', '@fix']] : []).concat([['أرسل بلاغ', '@report']]), s: ['login', 'calc-result', 'form-send'] };
      });
    }
    function fix() { // يحذف نسخ الملفات المحفوظة وعامل الخدمة، ولا يمس الحساب ولا ما حفظه الزائر
      var c = window.caches ? caches.keys().then(function (k) { return Promise.all(k.map(function (x) { return caches.delete(x); })); }) : Promise.resolve();
      var w = navigator.serviceWorker ? navigator.serviceWorker.getRegistrations().then(function (r) { return Promise.all(r.map(function (x) { return x.unregister(); })); }) : Promise.resolve();
      Promise.all([c, w]).catch(function () {}).then(function () { location.reload(); });
    }
    function ai(q) {
      return fetch(D.ai.url + '/v1/ask', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ q: C.hide(q).slice(0, 600) }) }).then(function (r) { return r.json(); }).then(function (r) {
        if (!r.a) return Object.assign(none(), { t: r.error || none().t });
        return { t: r.a, s: r.ids, sh: 'من معلومات الموقع', b: r.lawyer ? [['كلّم المحامي', '@lawyer']] : [] };
      });
    }
    function none() { return { t: 'ما لقيت جواب لهذا في معلومات الموقع، وما أبغى أخمّن عليك. جرّب تكتبه بطريقة ثانية، أو اختر أقرب موضوع، أو كلّم المحامي.', b: [['كلّم المحامي', '@lawyer'], ['أرسل بلاغ', '@report']], s: ['fees', '@tech', 'start'] }; }
    function answer(q) {
      var r = C.understand(M, q);
      if (r.type === 'danger') return { h: 'سلامتك أولًا', t: 'إذا كنت أنت أو أحد غيرك في خطر الحين، اتصل بالطوارئ **911** وروح لمكان آمن. وبلاغات العنف الأسري على **1919**. وإذا تفكر تأذي نفسك، اتصل الحين وكلّم شخص تثق فيه، ولا تجلس لحالك.', b: [['الطوارئ 911', 'tel:911'], ['العنف الأسري 1919', 'tel:1919']], s: ['@lawyer'] };
      if (r.type === 'hello') return { t: 'هلا والله! وش أقدر أساعدك فيه؟', s: ['fees', '@tech', '@lawyer', 'start'] };
      if (r.type === 'tech') return tech();
      if (r.type === 'thanks') return { t: 'العفو، حياك في أي وقت. وإذا بغيت شي ثاني اكتبه لي هنا.' };
      if (r.type === 'lawyer') return lawyer();
      if (r.type === 'legal') return legal(q);
      if (r.type === 'answer') return { e: r.id, alt: r.ids };
      if (r.type === 'pick') return { t: r.ids.length + !!r.law > 1 ? 'أي وحدة أقرب لسؤالك؟' : 'تقصد هذا؟', s: r.ids.concat(r.law ? ['@lawyer'] : []), b: [[r.ids.length + !!r.law > 1 ? 'ولا وحدة' : 'لا', '@none']] };
      if (D.ai.live) return ss.get('al_sc_ai') ? ai(q) : { t: 'ما عندي جواب جاهز لهذا. تبغاني أسأل نموذج الذكاء الاصطناعي؟\n\nينرسل سؤالك لحاله بعد حجب الأرقام، ويتعالج خارج المملكة، وما نحفظه. فلا تكتب شي يدل على شخص.', b: [['إي، اسأله', '@ai'], ['لا، وصّلني بالمحامي', '@lawyer']] };
      return none();
    }
    function set(m) { mode = m; input.placeholder = m === 'report' ? 'اكتب وش صار، ومتى' : m === 'brief' ? 'اكتب موضوعك ووش تطلب' : 'اكتب سؤالك بكلامك'; if (m) input.focus(); }
    function ask(q) {
      q = q.trim().slice(0, 1500); if (!q || busy) return;
      push({ u: q });
      if (mode) { var k = mode; set(''); return say(brief(q, k === 'report' ? 'support' : '')); }
      last = q; return say(Promise.resolve().then(function () { return answer(q); }));
    }
    function act(a, name) {
      if (busy) return; if (mode) set('');
      if (a === '@clear') { log = []; mode = ''; last = ''; ss.del(KEY); ss.del('al_sc_ai'); set(''); draw(); return input.focus(); }
      if (a === '@fix') return fix();
      if (a === '@ai') { ss.set('al_sc_ai', '1'); return say(ai(last)); }
      if (a.indexOf('@alt:') === 0) { var l = a.slice(5).split(',').filter(Boolean); push({ u: 'مو هذا سؤالي' }); return say(l.length ? { t: 'العذر منك. يمكن تقصد وحدة من هذي:', s: l, b: [['ولا وحدة', '@none']] } : none()); }
      if (a === '@none') { push({ u: name || 'ولا وحدة' }); return say(none()); }
      if (a === '@send') { push({ u: 'أبغى محامي يدرس حالتي' }); return say(last ? brief(last) : lawyer()); }
      if (a.indexOf('@e:') === 0) { var id = a.slice(3); if (!D.e[id]) return; push({ u: name || title(id) }); return say({ e: id }); }
      push({ u: ACT[a] || name });
      if (a === '@lawyer') return say(lawyer());
      if (a === '@tech') return say(tech());
      if (a === '@check') return say(check());
      if (a === '@report') { set('report'); return say({ t: 'اكتب لي في رسالة وحدة وش صار ووش كنت تسوي. وأضيف لها رابط هذي الصفحة ونوع متصفحك، وأجهّزها عشان ترسلها أنت.\n\nلا تكتب كلمة مرور ولا رقم هوية.' }); }
      if (a === '@brief') { set('brief'); return say({ t: 'اكتب موضوعك في رسالة وحدة: وش صار، ووش تطلب، وأي موعد قريب. لا تكتب رقم هوية ولا حساب بنكي.\n\nأنقله لنموذج الطلب، وما ينرسل إلا إذا أرسلته أنت.' }); }
    }

    // ---------- النافذة ----------
    function build() {
      box = document.createElement('section'); box.className = 'sc'; box.id = 'al-sc'; box.hidden = true; box.setAttribute('role', 'dialog'); box.setAttribute('aria-label', 'دردشة ' + D.name); box.setAttribute('dir', 'rtl'); box.setAttribute('lang', 'ar');
      box.innerHTML = '<div class="sc-h">' + O.mark + '<div><b>' + esc(D.name) + '</b><small>' + esc(D.sub) + '</small></div><a class="sc-tel" href="tel:' + esc(D.tel) + '" aria-label="اتصل بالمكتب ' + esc(D.phone) + '">' + ICON['@lawyer'] + '</a><button type="button" data-a="@clear" aria-label="امسح المحادثة" title="امسح المحادثة">' + I('<path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13"/>') + '</button><button type="button" class="sc-x" aria-label="إغلاق الدردشة">' + I('<path d="m6 6 12 12M18 6 6 18"/>') + '</button></div>' +
        '<div class="sc-list" tabindex="0" role="region" aria-label="المحادثة"></div><p class="sc-live" role="status"></p>' +
        '<form><textarea rows="1" maxlength="1500" aria-label="سؤالك" placeholder="اكتب سؤالك بكلامك" enterkeyhint="send"></textarea><button aria-label="إرسال">' + I('<path d="M20 12H5M11 5l-7 7 7 7"/>') + '</button></form>' +
        '<p class="sc-foot">' + (D.ai.live ? 'رد آلي، وما هو استشارة قانونية. ' : 'رد آلي، وما هو استشارة قانونية. وسؤالك ما يطلع من متصفحك. ') + '<button type="button" data-a="@e:privacy">الخصوصية</button></p>';
      document.body.appendChild(box);
      list = box.querySelector('.sc-list'); form = box.querySelector('form'); input = box.querySelector('textarea'); live = box.querySelector('.sc-live');
      box.addEventListener('click', function (e) { var b = e.target.closest('[data-a]'); if (b) act(b.getAttribute('data-a'), b.getAttribute('data-n') || (b.closest('.sc-next') ? b.textContent : '')); });
      box.querySelector('.sc-x').onclick = close;
      form.onsubmit = function (e) { e.preventDefault(); var q = input.value; if (busy || !q.trim()) return; input.value = ''; size(); ask(q); };
      input.oninput = size;
      input.onkeydown = function (e) { if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); form.requestSubmit(); } };
      box.onkeydown = function (e) {
        if (e.key === 'Escape') return close();
        if (e.key !== 'Tab' || !small.matches) return; // على الجوال تملأ النافذة الشاشة فيبقى التنقل داخلها
        var f = box.querySelectorAll('a[href],button,textarea,[tabindex="0"]'), a = f[0], z = f[f.length - 1];
        if (e.shiftKey && document.activeElement === a) { e.preventDefault(); z.focus(); } else if (!e.shiftKey && document.activeElement === z) { e.preventDefault(); a.focus(); }
      };
      // لوحة مفاتيح الجوال: تبقى خانة الكتابة ظاهرة
      if (window.visualViewport) visualViewport.addEventListener('resize', function () { box.style.setProperty('--vh', visualViewport.height + 'px'); });
      try { log = JSON.parse(ss.get(KEY) || '[]'); if (!Array.isArray(log)) log = []; } catch (e) { log = []; }
      log.forEach(function (m) { if (m.u && !ACT[m.u]) last = m.u; });
      draw();
    }
    function size() { input.style.height = 'auto'; input.style.height = Math.min(input.scrollHeight, 120) + 'px'; }
    function close() { box.hidden = true; O.btn.setAttribute('aria-expanded', 'false'); O.btn.classList.remove('sc-on'); document.documentElement.classList.remove('sc-lock'); ss.del('al_sc_open'); O.btn.focus(); }
    function get(u) { return fetch(u + '?v=' + O.v).then(function (r) { if (!r.ok) throw 0; return r.json(); }); }
    var ready = Promise.all([get('/data/support.json'), get('/static/support-model.json')]).then(function (r) { D = r[0]; M = C.load(r[1]); build(); });
    return {
      shown: function () { return !!box && !box.hidden; }, close: close,
      open: function (id) {
        return ready.then(function () {
          box.hidden = false; O.btn.setAttribute('aria-expanded', 'true'); O.btn.setAttribute('aria-controls', 'al-sc'); O.btn.classList.add('sc-on'); document.documentElement.classList.toggle('sc-lock', small.matches); ss.set('al_sc_open', '1');
          if (log.length) end(); if (id !== null && !small.matches) input.focus(); else if (id !== null) box.querySelector('.sc-x').focus();
          if (id) act(id[0] === '@' ? id : '@e:' + id);
        });
      }
    };
  };
})();
