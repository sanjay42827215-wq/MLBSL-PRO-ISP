/* Theme toggle + date display mode (BS / AD / both). Persisted in localStorage. */
(function () {
  var ROOT = document.documentElement;

  function current() {
    return ROOT.getAttribute('data-theme') === 'dark' ? 'dark' : 'light';
  }
  function apply(theme) {
    ROOT.setAttribute('data-theme', theme);
    try { localStorage.setItem('mlbsl-theme', theme); } catch (e) {}
    var icon = document.querySelector('#themeToggle .theme-icon');
    if (icon) icon.textContent = theme === 'dark' ? '☀' : '☾';
  }

  apply(current());

  document.addEventListener('DOMContentLoaded', function () {
    apply(current());

    var btn = document.getElementById('themeToggle');
    if (btn) btn.addEventListener('click', function () {
      apply(current() === 'dark' ? 'light' : 'dark');
    });

    /* ---- date display mode: both -> BS only -> AD only ---- */
    var modes = ['both', 'bs', 'ad'];
    var labels = { both: 'BS + AD', bs: 'BS only', ad: 'AD only' };
    var mode = 'both';
    try { mode = localStorage.getItem('mlbsl-datemode') || 'both'; } catch (e) {}

    function applyMode(m) {
      document.body.setAttribute('data-datemode', m);
      var b = document.getElementById('dateModeBtn');
      if (b) b.innerHTML = 'Date: <b>' + labels[m] + '</b>';
      try { localStorage.setItem('mlbsl-datemode', m); } catch (e) {}
    }
    applyMode(mode);

    var modeBtn = document.getElementById('dateModeBtn');
    if (modeBtn) modeBtn.addEventListener('click', function () {
      mode = modes[(modes.indexOf(mode) + 1) % modes.length];
      applyMode(mode);
    });
  });
})();
