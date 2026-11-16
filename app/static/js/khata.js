/* ==========================================================================
   Khata Desk — interaction layer
   GSAP (motion) + Lenis (smooth scroll) + vanilla ports of React Bits
   components: SplitText, CountUp, SpotlightCard, Magnet, ShinyText,
   Aurora (2D), ClickSpark.
   Everything degrades to a static page when animations are switched off in
   Settings or the OS asks for reduced motion.
   ========================================================================== */
(function () {
    'use strict';

    var body = document.body;
    var root = document.documentElement;
    var animOn = body.getAttribute('data-animations') !== 'off' &&
        !window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    var hasGsap = typeof window.gsap !== 'undefined';
    if (hasGsap && window.ScrollTrigger) gsap.registerPlugin(ScrollTrigger);
    var motion = animOn && hasGsap;

    function $(s, c) { return (c || document).querySelector(s); }
    function $$(s, c) { return Array.prototype.slice.call((c || document).querySelectorAll(s)); }
    function store(k, v) {
        try { if (v === undefined) return localStorage.getItem(k); localStorage.setItem(k, v); } catch (e) { return null; }
    }

    /* ---------- Theme (light / dark) -------------------------------- */
    function applyMode(mode) {
        root.setAttribute('data-bs-theme', mode);
        body.setAttribute('data-mode', mode);
        var ico = $('#kd-mode-ico');
        if (ico) ico.className = mode === 'dark' ? 'fa-solid fa-sun' : 'fa-solid fa-moon';
        if (window.KD && KD.aurora) KD.aurora.recolor();
    }
    function toggleMode() {
        var next = root.getAttribute('data-bs-theme') === 'dark' ? 'light' : 'dark';
        store('kd-mode', next);
        applyMode(next);
    }
    if (!body.classList.contains('kd-auth')) applyMode(root.getAttribute('data-bs-theme') || 'light');

    /* ---------- Sidebar ---------------------------------------------- */
    function setCollapsed(c) { body.classList.toggle('kd-collapsed', c); store('kd-collapsed', c ? '1' : '0'); }
    if (store('kd-collapsed') === '1' && window.innerWidth >= 992) body.classList.add('kd-collapsed');
    var collapseBtn = $('#kd-collapse');
    if (collapseBtn) collapseBtn.addEventListener('click', function () { setCollapsed(!body.classList.contains('kd-collapsed')); });
    var menuBtn = $('#kd-menu');
    if (menuBtn) menuBtn.addEventListener('click', function () { body.classList.add('kd-open'); });
    document.addEventListener('click', function (e) {
        if (body.classList.contains('kd-open') && !e.target.closest('.kd-sidebar') && !e.target.closest('#kd-menu')) body.classList.remove('kd-open');
    });

    /* ---------- Lenis smooth scroll ---------------------------------- */
    var lenis = null;
    if (motion && typeof window.Lenis !== 'undefined') {
        lenis = new Lenis({ duration: 1.15, easing: function (t) { return Math.min(1, 1.001 - Math.pow(2, -10 * t)); }, smoothWheel: true });
        if (window.ScrollTrigger) lenis.on('scroll', ScrollTrigger.update);
        gsap.ticker.add(function (time) { lenis.raf(time * 1000); });
        gsap.ticker.lagSmoothing(0);
        // let nested scrollers and modals use native scrolling
        $$('.kd-cmdk-list, .table-responsive, .kd-chart-cols, .kd-nav').forEach(function (el) { el.setAttribute('data-lenis-prevent', ''); });
        document.addEventListener('show.bs.modal', function () { lenis.stop(); });
        document.addEventListener('hidden.bs.modal', function () { lenis.start(); });
        document.addEventListener('shown.bs.modal', function (e) { e.target.setAttribute('data-lenis-prevent', ''); });
    }

    /* ---------- React Bits port: SplitText --------------------------- */
    function splitText(el) {
        var text = el.textContent.replace(/\s+/g, ' ').trim();
        el.setAttribute('aria-label', text);
        el.textContent = '';
        var chars = [];
        text.split(' ').forEach(function (word, i, arr) {
            var w = document.createElement('span');
            w.className = 'kd-word'; w.setAttribute('aria-hidden', 'true');
            word.split('').forEach(function (ch) {
                var c = document.createElement('span');
                c.className = 'kd-char'; c.textContent = ch; w.appendChild(c); chars.push(c);
            });
            el.appendChild(w);
            if (i < arr.length - 1) el.appendChild(document.createTextNode(' '));
        });
        return chars;
    }

    /* ---------- React Bits port: CountUp ----------------------------- */
    function countUp(el, delay) {
        var target = parseFloat(el.getAttribute('data-countup'));
        if (isNaN(target)) return;
        var finalText = el.textContent;
        var decimals = (finalText.split('.')[1] || '').replace(/\D.*$/, '').length;
        var prefix = (finalText.match(/^[^\d-]*/) || [''])[0];
        var suffixMatch = finalText.match(/[\d.,]+(.*)$/);
        var suffix = suffixMatch ? suffixMatch[1] : '';
        var obj = { v: 0 };
        var fmt = new Intl.NumberFormat('en-IN', { minimumFractionDigits: decimals, maximumFractionDigits: decimals });
        gsap.to(obj, {
            v: target, duration: 1.6, delay: delay || 0, ease: 'power3.out',
            onUpdate: function () { el.textContent = prefix + fmt.format(obj.v) + suffix; },
            onComplete: function () { el.textContent = finalText; }   // always land on the server-rendered value
        });
        el.textContent = prefix + fmt.format(0) + suffix;
    }

    /* ---------- React Bits port: SpotlightCard ----------------------- */
    document.addEventListener('pointermove', function (e) {
        var card = e.target.closest && e.target.closest('.card-custom');
        if (!card) return;
        var r = card.getBoundingClientRect();
        card.style.setProperty('--mx', (e.clientX - r.left) + 'px');
        card.style.setProperty('--my', (e.clientY - r.top) + 'px');
    }, { passive: true });

    /* ---------- React Bits port: Magnet ------------------------------ */
    if (motion && window.matchMedia('(pointer: fine)').matches) {
        $$('.btn-tally, [data-magnet]').forEach(function (el) {
            var xTo = gsap.quickTo(el, 'x', { duration: .5, ease: 'power3.out' });
            var yTo = gsap.quickTo(el, 'y', { duration: .5, ease: 'power3.out' });
            el.addEventListener('pointermove', function (e) {
                var r = el.getBoundingClientRect();
                xTo((e.clientX - (r.left + r.width / 2)) * .22);
                yTo((e.clientY - (r.top + r.height / 2)) * .3);
            });
            el.addEventListener('pointerleave', function () { xTo(0); yTo(0); });
        });
    }

    /* ---------- Aurora background (2D canvas take on React Bits Aurora) */
    var aurora = (function () {
        var cv = $('#kd-aurora');
        if (!cv || !motion) { if (cv) cv.style.display = 'none'; return null; }
        var ctx = cv.getContext('2d');
        var w, h, dpr = Math.min(window.devicePixelRatio || 1, 1.5), blobs = [], colors = [];
        function recolor() {
            var cs = getComputedStyle(body);
            var a = cs.getPropertyValue('--kd-accent').trim() || '#0284c7';
            var b = cs.getPropertyValue('--kd-accent-soft').trim() || '#38bdf8';
            var dark = root.getAttribute('data-bs-theme') === 'dark';
            colors = dark ? [a, b, '#7c3aed'] : [b, a, '#a78bfa'];
            blobs.forEach(function (bl, i) { bl.c = colors[i % colors.length]; });
        }
        function resize() {
            w = cv.width = Math.floor(window.innerWidth * dpr);
            h = cv.height = Math.floor(window.innerHeight * dpr);
        }
        function init() {
            resize(); recolor();
            for (var i = 0; i < 3; i++) blobs.push({ x: Math.random(), y: Math.random() * .6, r: .35 + Math.random() * .2, s: .00006 + Math.random() * .00006, p: Math.random() * 6.28, c: colors[i] });
        }
        var last = 0;
        function draw(t) {
            if (document.hidden) { requestAnimationFrame(draw); return; }
            if (t - last < 33) { requestAnimationFrame(draw); return; }   // ~30fps is plenty for a backdrop
            last = t;
            ctx.clearRect(0, 0, w, h);
            var dark = root.getAttribute('data-bs-theme') === 'dark';
            blobs.forEach(function (b) {
                var x = (b.x + Math.sin(t * b.s + b.p) * .25) * w;
                var y = (b.y + Math.cos(t * b.s * 1.3 + b.p) * .18) * h;
                var rad = b.r * Math.max(w, h);
                var g = ctx.createRadialGradient(x, y, 0, x, y, rad);
                g.addColorStop(0, hexA(b.c, dark ? .16 : .13));
                g.addColorStop(1, hexA(b.c, 0));
                ctx.fillStyle = g; ctx.fillRect(0, 0, w, h);
            });
            requestAnimationFrame(draw);
        }
        function hexA(hex, a) {
            hex = hex.replace('#', '');
            if (hex.length === 3) hex = hex.split('').map(function (c) { return c + c; }).join('');
            var n = parseInt(hex, 16);
            return 'rgba(' + (n >> 16 & 255) + ',' + (n >> 8 & 255) + ',' + (n & 255) + ',' + a + ')';
        }
        window.addEventListener('resize', resize);
        init(); requestAnimationFrame(draw);
        return { recolor: recolor };
    })();

    /* ---------- React Bits port: ClickSpark -------------------------- */
    (function () {
        var cv = $('#kd-spark');
        if (!cv || !motion) return;
        var ctx = cv.getContext('2d'), sparks = [], running = false;
        function size() { cv.width = window.innerWidth; cv.height = window.innerHeight; }
        size(); window.addEventListener('resize', size);
        document.addEventListener('pointerdown', function (e) {
            if (!e.target.closest('.btn, .kd-action, .kd-link, .kd-icon-btn')) return;
            var col = getComputedStyle(body).getPropertyValue('--kd-accent-soft').trim() || '#38bdf8';
            for (var i = 0; i < 8; i++) sparks.push({ x: e.clientX, y: e.clientY, a: (Math.PI * 2 * i) / 8, t: performance.now(), col: col });
            if (!running) { running = true; requestAnimationFrame(loop); }
        });
        function loop(now) {
            ctx.clearRect(0, 0, cv.width, cv.height);
            sparks = sparks.filter(function (s) { return now - s.t < 450; });
            sparks.forEach(function (s) {
                var p = (now - s.t) / 450, e = 1 - Math.pow(1 - p, 3);
                var d1 = e * 24, d2 = d1 + (1 - p) * 9;
                ctx.strokeStyle = s.col; ctx.lineWidth = 2; ctx.lineCap = 'round'; ctx.globalAlpha = 1 - p;
                ctx.beginPath();
                ctx.moveTo(s.x + Math.cos(s.a) * d1, s.y + Math.sin(s.a) * d1);
                ctx.lineTo(s.x + Math.cos(s.a) * d2, s.y + Math.sin(s.a) * d2);
                ctx.stroke();
            });
            if (sparks.length) requestAnimationFrame(loop); else { running = false; ctx.clearRect(0, 0, cv.width, cv.height); }
        }
    })();

    /* ---------- Command palette -------------------------------------- */
    (function () {
        var box = $('#kd-cmdk');
        if (!box) return;
        var input = $('input', box), list = $('.kd-cmdk-list', box);
        var items = [], sel = 0, open = false;
        function collect() {
            var out = [];
            $$('[data-cmd-group]').forEach(function (a) {
                out.push({ group: a.getAttribute('data-cmd-group'), label: a.getAttribute('data-cmd-label'), icon: a.getAttribute('data-cmd-icon'), href: a.getAttribute('href'), hint: a.getAttribute('data-cmd-hint') || '' });
            });
            out.push({ group: 'Appearance', label: 'Toggle light / dark mode', icon: 'fa-solid fa-circle-half-stroke', run: toggleMode, hint: 'Theme' });
            out.push({ group: 'Appearance', label: 'Collapse or expand sidebar', icon: 'fa-solid fa-table-columns', run: function () { setCollapsed(!body.classList.contains('kd-collapsed')); }, hint: 'Layout' });
            return out;
        }
        function render() {
            var q = input.value.trim().toLowerCase();
            var shown = items.filter(function (it) { return !q || (it.label + ' ' + it.group + ' ' + it.hint).toLowerCase().indexOf(q) > -1; });
            sel = Math.min(sel, Math.max(shown.length - 1, 0));
            list.innerHTML = '';
            if (!shown.length) { list.innerHTML = '<div class="kd-cmdk-empty">Nothing matches “' + q.replace(/[<>&]/g, '') + '”</div>'; return; }
            var lastGroup = '';
            shown.forEach(function (it, i) {
                if (it.group !== lastGroup) { var g = document.createElement('div'); g.className = 'kd-cmdk-group'; g.textContent = it.group; list.appendChild(g); lastGroup = it.group; }
                var a = document.createElement('a');
                a.className = 'kd-cmdk-item' + (i === sel ? ' sel' : '');
                a.href = it.href || '#';
                a.innerHTML = '<i class="' + (it.icon || 'fa-solid fa-arrow-right') + '"></i><span></span><span class="hint"></span>';
                a.children[1].textContent = it.label; a.children[2].textContent = it.hint;
                a.addEventListener('mousemove', function () { sel = i; mark(); });
                a.addEventListener('click', function (e) { if (it.run) { e.preventDefault(); close(); it.run(); } });
                list.appendChild(a); it._el = a;
            });
            list._shown = shown;
        }
        function mark() { (list._shown || []).forEach(function (it, i) { it._el.classList.toggle('sel', i === sel); }); var s = $('.sel', list); if (s) s.scrollIntoView({ block: 'nearest' }); }
        function openIt() {
            items = collect(); open = true; box.classList.add('open'); input.value = ''; sel = 0; render(); input.focus();
            if (lenis) lenis.stop();
            if (motion) gsap.fromTo($('.kd-cmdk-box', box), { y: -14, scale: .97, opacity: 0 }, { y: 0, scale: 1, opacity: 1, duration: .35, ease: 'power3.out' });
        }
        function close() { open = false; box.classList.remove('open'); if (lenis) lenis.start(); }
        $$('[data-open-cmdk]').forEach(function (b) { b.addEventListener('click', openIt); });
        $('.kd-cmdk-bg', box).addEventListener('click', close);
        input.addEventListener('input', function () { sel = 0; render(); });
        document.addEventListener('keydown', function (e) {
            var typing = /^(INPUT|TEXTAREA|SELECT)$/.test((e.target.tagName || '')) || e.target.isContentEditable;
            if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); open ? close() : openIt(); return; }
            if (e.key === '/' && !typing && !open) { e.preventDefault(); openIt(); return; }
            if (!open) return;
            var n = (list._shown || []).length;
            if (e.key === 'Escape') close();
            else if (e.key === 'ArrowDown') { e.preventDefault(); sel = (sel + 1) % Math.max(n, 1); mark(); }
            else if (e.key === 'ArrowUp') { e.preventDefault(); sel = (sel - 1 + n) % Math.max(n, 1); mark(); }
            else if (e.key === 'Enter') { e.preventDefault(); var it = (list._shown || [])[sel]; if (it) { if (it.run) { close(); it.run(); } else { close(); window.location.href = it.href; } } }
        });
    })();
    /* ---------- Density (personal, remembered) ----------------------- */
    (function () {
        var btn = $('#kd-density'), label = $('#kd-density-state');
        function set(on) { body.classList.toggle('kd-compact', on); if (label) label.textContent = on ? 'On' : 'Off'; store('kd-compact', on ? '1' : '0'); }
        set(store('kd-compact') === '1');
        if (btn) btn.addEventListener('click', function (e) { e.stopPropagation(); set(!body.classList.contains('kd-compact')); });
    })();
    var modeBtn = $('#kd-mode');
    if (modeBtn) modeBtn.addEventListener('click', toggleMode);

    /* ---------- Page transitions ------------------------------------- */
    var veil = $('.kd-veil');
    if (motion && veil) {
        document.addEventListener('click', function (e) {
            var a = e.target.closest('a[href]');
            if (!a || e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
            var href = a.getAttribute('href');
            if (!href || href.charAt(0) === '#' || a.target === '_blank' || a.hasAttribute('download') || a.hasAttribute('data-bs-toggle') || a.hasAttribute('data-no-transition')) return;
            if (a.origin !== location.origin || /pdf|download|export|logo|\.(png|jpg|svg|xlsx|csv)/i.test(a.pathname)) return;
            if (a.pathname === location.pathname && a.search === location.search) return;
            e.preventDefault();
            gsap.to(veil, { opacity: 1, duration: .22, ease: 'power2.in', onComplete: function () { location.href = a.href; } });
            setTimeout(function () { gsap.set(veil, { opacity: 0 }); }, 4000);
        });
        window.addEventListener('pageshow', function () { gsap.set(veil, { opacity: 0 }); });
    }

    /* ---------- Entrance choreography -------------------------------- */
    function enter() {
        var title = $('.kd-title');
        if (!motion) return;

        var tl = gsap.timeline({ defaults: { ease: 'power3.out' } });
        if ($('.kd-sidebar')) {
            tl.from('.kd-sidebar', { opacity: 0, duration: .7 }, 0)
              .from('.kd-link', { x: -14, opacity: 0, duration: .5, stagger: .035 }, .15)
              .from('.kd-topbar > *', { y: -14, opacity: 0, duration: .55, stagger: .06 }, .1);
        }
        if (title) {
            var chars = splitText(title);
            tl.from(chars, { yPercent: 115, rotate: 4, duration: .9, stagger: .018, ease: 'expo.out' }, .2);
        }
        var sub = $('.kd-page-head p, .kd-page-head .text-muted');
        if (sub) tl.from(sub, { y: 12, opacity: 0, duration: .6 }, .55);

        $$('[data-countup]').forEach(function (el, i) { countUp(el, .45 + i * .08); });

        // cards, alerts, forms reveal on scroll
        if (window.ScrollTrigger) {
            var cards = $$('.card-custom, .alert, .kd-auth-card').filter(function (c) { return !c.closest('.modal'); });
            gsap.set(cards, { opacity: 0, y: 26 });
            ScrollTrigger.batch(cards, {
                start: 'top 94%', once: true,
                onEnter: function (batch) { gsap.to(batch, { opacity: 1, y: 0, duration: .8, stagger: .08, ease: 'power3.out', overwrite: true, clearProps: 'transform' }); }
            });
            // table rows cascade as the table scrolls in
            $$('.tally-table tbody, table.table tbody').forEach(function (tb) {
                var rows = $$('tr', tb).slice(0, 40);
                if (!rows.length) return;
                gsap.set(rows, { opacity: 0, y: 10 });
                ScrollTrigger.create({
                    trigger: tb, start: 'top 92%', once: true,
                    onEnter: function () { gsap.to(rows, { opacity: 1, y: 0, duration: .5, stagger: .03, ease: 'power2.out', delay: .12, clearProps: 'transform,opacity' }); }
                });
            });
            // chart bars grow from the baseline
            var bars = $$('.kd-col-bar');
            if (bars.length) {
                gsap.set(bars, { scaleY: 0 });
                ScrollTrigger.create({
                    trigger: bars[0].closest('.kd-chart'), start: 'top 85%', once: true,
                    onEnter: function () { gsap.to(bars, { scaleY: 1, duration: 1.1, stagger: .06, ease: 'expo.out' }); }
                });
            }
            // KPI tiles: counters start when visible (handled above for above-the-fold)
        }
        // safety net: if anything is still hidden a few seconds in (hidden tab panes, odd layouts), show it
        setTimeout(function () {
            $$('.card-custom, .alert').forEach(function (el) {
                if (parseFloat(getComputedStyle(el).opacity) < 0.05 && el.offsetParent !== null && el.getBoundingClientRect().top < window.innerHeight * 1.5) {
                    gsap.to(el, { opacity: 1, y: 0, duration: .4, clearProps: 'transform' });
                }
            });
        }, 3500);
        // refresh after fonts load so trigger positions are right
        if (document.fonts && document.fonts.ready) document.fonts.ready.then(function () { if (window.ScrollTrigger) ScrollTrigger.refresh(); });
    }

    // The ".kd-title" is the first heading in the page content.
    (function tagTitle() {
        var main = $('.kd-content');
        if (!main || $('.kd-title', main)) return;
        var h = $('h1, h2, h3, h4', main);
        if (h && !h.closest('.card-custom, .modal, form')) {
            h.classList.add('kd-title');
            if (h.parentElement) h.parentElement.classList.add('kd-page-head');
        }
    })();

    window.KD = { lenis: lenis, aurora: aurora, toggleMode: toggleMode, splitText: splitText, countUp: countUp };
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', enter); else enter();
})();
