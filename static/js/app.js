(function () {
  var reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  var hasIO = 'IntersectionObserver' in window;

  // 1. Muncul perlahan saat di-scroll
  var rev = document.querySelectorAll('.reveal');
  if (hasIO && !reduce) {
    var io = new IntersectionObserver(function (es) {
      es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } });
    }, { threshold: .15 });
    rev.forEach(function (el) { io.observe(el); });
  } else rev.forEach(function (el) { el.classList.add('in'); });

  // 2. Angka berhitung naik
  function count(el) {
    var end = parseFloat(el.dataset.count), dec = +el.dataset.dec || 0, suf = el.dataset.suffix || '', t0 = null;
    function step(t) {
      t0 = t0 || t; var p = Math.min((t - t0) / 1200, 1);
      el.textContent = (end * p).toLocaleString('id-ID', { minimumFractionDigits: dec, maximumFractionDigits: dec }) + suf;
      if (p < 1) requestAnimationFrame(step);
    }
    requestAnimationFrame(step);
  }
  document.querySelectorAll('[data-count]').forEach(function (el) {
    if (!hasIO || reduce) { el.textContent = el.dataset.count + (el.dataset.suffix || ''); return; }
    var o = new IntersectionObserver(function (es) { if (es[0].isIntersecting) { count(el); o.disconnect(); } });
    o.observe(el);
  });

  // 3. Pilih ukuran paket, harga ikut berubah
  var plans = document.querySelectorAll('.plan'), price = document.getElementById('planPrice');
  plans.forEach(function (p) {
    p.addEventListener('click', function () {
      plans.forEach(function (x) { x.classList.remove('active'); x.setAttribute('aria-checked', 'false'); });
      p.classList.add('active'); p.setAttribute('aria-checked', 'true');
      if (price) price.textContent = 'Rp ' + (+p.dataset.price).toLocaleString('id-ID');
    });
  });

  // 4. Progres pengisian form + validasi + tombol loading
  var form = document.querySelector('.lead-form');
  if (form) {
    var bar = document.getElementById('formBar'), req = form.querySelectorAll('[required]');
    function prog() {
      var n = 0; req.forEach(function (f) { if (f.type === 'checkbox' ? f.checked : f.value.trim()) n++; });
      if (bar) bar.style.width = Math.round(n / req.length * 100) + '%';
    }
    form.addEventListener('input', prog); form.addEventListener('change', prog);
    form.addEventListener('submit', function (e) {
      if (!form.checkValidity()) { e.preventDefault(); form.classList.add('was-validated'); return; }
      var b = form.querySelector('button[type=submit]');
      setTimeout(function () { b.disabled = true; b.textContent = 'Mengirim...'; }, 0);
    });
  }

  // 5. Tombol daftar melayang (HP), hilang saat form terlihat
  var sticky = document.getElementById('stickyCta'), target = document.getElementById('daftar');
  if (sticky && target && hasIO) {
    new IntersectionObserver(function (es) { sticky.classList.toggle('off', es[0].isIntersecting); }).observe(target);
  }

  // 6. Testimoni berganti otomatis
  var qs = document.querySelectorAll('.quotes .q'), dots = document.querySelectorAll('.dots button'), cur = 0, timer;
  function show(i) {
    cur = i; qs.forEach(function (q, k) { q.classList.toggle('active', k === i); });
    dots.forEach(function (d, k) { d.classList.toggle('active', k === i); });
  }
  if (qs.length) {
    show(0);
    dots.forEach(function (d, k) { d.addEventListener('click', function () { show(k); clearInterval(timer); }); });
    if (!reduce) timer = setInterval(function () { show((cur + 1) % qs.length); }, 5000);
  }
})();
