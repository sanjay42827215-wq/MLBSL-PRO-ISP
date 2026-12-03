/* App behaviour: sidebar, auto-dismiss alerts, confirm dialogs,
   vendor-type dependent selects, auto-submit filters. */
(function () {
  'use strict';

  function $all(sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); }

  document.addEventListener('DOMContentLoaded', function () {
    $all('.my-text').forEach(function (el) {
      el.style.color = 'green';
    });

    /* ---------------- sidebar ---------------- */
    var sidebar = document.getElementById('sidebar');
    var toggle = document.getElementById('sidebarToggle');
    if (sidebar && toggle) {
      if (localStorage.getItem('mlbsl-sidebar') === 'hidden') sidebar.classList.add('hidden');
      toggle.addEventListener('click', function () {
        sidebar.classList.toggle('hidden');
        localStorage.setItem('mlbsl-sidebar', sidebar.classList.contains('hidden') ? 'hidden' : 'shown');
      });
    }

    /* ---------------- auto-dismiss alerts ---------------- */
    $all('.alert-success, .alert-info').forEach(function (el) {
      setTimeout(function () {
        el.style.transition = 'opacity .4s';
        el.style.opacity = '0';
        setTimeout(function () { el.remove(); }, 400);
      }, 4500);
    });

    /* ---------------- delete confirmations ---------------- */
    $all('[data-confirm]').forEach(function (el) {
      el.addEventListener('submit', function (e) {
        if (!confirm(el.getAttribute('data-confirm'))) e.preventDefault();
      });
    });
    $all('a[data-confirm]').forEach(function (el) {
      el.addEventListener('click', function (e) {
        if (!confirm(el.getAttribute('data-confirm'))) e.preventDefault();
      });
    });

    /* ---------------- filters: apply on change + reset page ---------------- */
    $all('form.filters select, form.filters input[type="date"], form.filters input[type="text"]')
      .forEach(function (el) {
        if (el.tagName === 'INPUT' && el.type === 'text') {
          el.addEventListener('keydown', function (e) {
            if (e.key === 'Enter') el.form && el.form.submit();
          });
          return;
        }
        el.addEventListener('change', function () {
          var form = el.form;
          if (!form) return;
          var page = form.querySelector('input[name="page"]');
          if (page) page.value = '1';
          form.submit();
        });
      });

    /* ---------------- invoice form: vendor type -> vendor filter ---------- */
    var typeSel = document.getElementById('id_vendor_type_filter');
    var vendorSel = document.getElementById('id_vendor');
    if (typeSel && vendorSel) {
      var options = Array.prototype.slice.call(vendorSel.options).map(function (o) {
        return { value: o.value, text: o.text, type: o.getAttribute('data-type') || '' };
      });
      function applyFilter() {
        var want = typeSel.value;
        var current = vendorSel.value;
        vendorSel.innerHTML = '';
        options.forEach(function (o) {
          if (want && o.type !== want) return;
          var opt = new Option(o.text, o.value);
          if (o.type) opt.setAttribute('data-type', o.type);
          vendorSel.appendChild(opt);
        });
        if (current && Array.prototype.some.call(vendorSel.options, function (o) { return o.value === current; })) {
          vendorSel.value = current;
        }
      }
      typeSel.addEventListener('change', applyFilter);
      applyFilter();
    }

    /* ---------------- invoice form: amount / paid quick summary ---------- */
    var amount = document.getElementById('id_amount');
    var paid = document.getElementById('id_pay_amount');
    var summary = document.getElementById('paySummary');
    function updateSummary() {
      if (!summary) return;
      var a = parseFloat(amount && amount.value) || 0;
      var p = parseFloat(paid && paid.value) || 0;
      var bal = a - p;
      var st = p <= 0 ? 'Unpaid' : (p >= a ? 'Paid in full' : 'Partially paid');
      summary.innerHTML = 'Balance: <b>' + bal.toFixed(2) + '</b> · <span class="badge ' +
        (p <= 0 ? 'badge-red' : (p >= a ? 'badge-green' : 'badge-amber')) + '">' + st + '</span>';
    }
    if (amount) amount.addEventListener('input', updateSummary);
    if (paid) paid.addEventListener('input', updateSummary);
    updateSummary();

    /* ---------------- print / export helpers ---------------- */
    $all('[data-print]').forEach(function (el) {
      el.addEventListener('click', function (e) { e.preventDefault(); window.print(); });
    });
  });
})();
