// Banner persetujuan cookie. Pilihan disimpan di cookie "consent" (1 tahun)
// dan dikirim ke backend (POST /api/consent) agar tercatat di tabel consents.
(function () {
  var banner = document.getElementById('cookie-banner');
  if (!banner) return;

  function getCookie(name) {
    var m = document.cookie.match(new RegExp('(?:^|; )' + name + '=([^;]*)'));
    return m ? decodeURIComponent(m[1]) : null;
  }

  if (!getCookie('consent')) banner.hidden = false;

  banner.addEventListener('click', function (e) {
    var btn = e.target.closest('[data-consent]');
    if (!btn) return;
    var choice = btn.dataset.consent;
    document.cookie = 'consent=' + choice + '; max-age=31536000; path=/; SameSite=Lax';
    banner.hidden = true;
    fetch('/api/consent', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ choice: choice })
    }).catch(function () { /* backend belum siap: abaikan */ });
  });
})();
