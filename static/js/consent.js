// Banner persetujuan cookie. Pilihan disimpan di cookie "consent" (1 tahun) dan dikirim ke
// backend (POST /api/consent). Varian halaman + UTM ikut dikirim: backend baru mencatat
// pengunjung SETELAH ia menekan "Terima" (privacy by design, UU PDP).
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
    var d = banner.dataset;
    fetch('/api/consent', {
      method: 'POST',
      credentials: 'same-origin',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        choice: choice, variant: d.variant || '',
        utm_source: d.utmSource || '', utm_medium: d.utmMedium || '',
        utm_campaign: d.utmCampaign || '', utm_content: d.utmContent || ''
      })
    }).catch(function () { /* abaikan */ });
  });
})();
