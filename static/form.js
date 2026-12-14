// Turns the eligibility form into a 4-step wizard, hides questions that don't apply,
// and handles the document checklist entirely in the browser (files are never uploaded).
{
  const form = document.getElementById('form');
  const steps = [...form.querySelectorAll('.step')];
  const bar = document.getElementById('bar');
  const back = document.getElementById('back');
  const next = document.getElementById('next');
  const err = document.getElementById('jserr');
  let step = 0;

  const val = name => {
    const el = form.elements[name];
    if (!el) return '';
    return el instanceof RadioNodeList ? el.value : el.value;
  };
  const SHOW = {
    dis40: () => +val('disability') >= 40,
    school: () => ['c8', 'c9', 'c10'].includes(val('level')),
    senior: () => ['c11', 'c12'].includes(val('level')),
    ugpg: () => ['ug1', 'ug2', 'ug3', 'pg'].includes(val('level')),
    college: () => ['dip', 'ug1', 'ug2', 'ug3', 'pg', 'phd'].includes(val('level')),
    female: () => val('gender') === 'f',
  };
  const MARKS_LABEL = { c8: 'Class 7 marks (%)', ug1: 'Class 12 marks (%)', ug2: 'Class 12 marks (%)', ug3: 'Class 12 marks (%)' };

  function refresh() {
    for (const f of form.querySelectorAll('.f[data-show]')) {
      const key = f.dataset.show;
      const on = !key || (SHOW[key] ? SHOW[key]() : true);
      f.hidden = !on;
      // disabled inputs are not submitted, so hidden questions don't affect the result
      f.querySelectorAll('input,select').forEach(i => { i.disabled = !on; });
    }
    const ml = form.querySelector('label[for="marks"]');
    if (ml) ml.textContent = MARKS_LABEL[val('level')] || 'Marks in your last exam (%)';
  }

  function show(i) {
    step = i;
    steps.forEach((s, j) => { s.hidden = j !== i; });
    [...bar.children].forEach((b, j) => b.classList.toggle('on', j <= i));
    back.hidden = i === 0;
    next.textContent = i === steps.length - 1 ? 'See my results' : 'Next';
    err.hidden = true;
  }

  function missing() {
    const out = [];
    for (const f of steps[step].querySelectorAll('.f:not([hidden])')) {
      const input = f.querySelector('input,select');
      if (!input) continue;
      const name = input.name;
      if (name === 'marks' && val('results_pending') === 'y') continue;
      const label = (f.querySelector('label,.lb') || {}).textContent || name;
      if (val(name) === '') out.push(label.trim());
      else if (input.type === 'number') {
        const n = +val(name);
        const max = ['marks', 'class10', 'disability'].includes(name) ? 100 : Infinity;
        if (isNaN(n) || n < 0 || n > max) out.push(label.trim() + ' (check the number)');
      }
    }
    return out;
  }

  form.addEventListener('change', e => {
    const t = e.target;
    if (t.type === 'file') {
      const doc = t.closest('.doc');
      const file = t.files[0];
      if (file) {
        doc.querySelector('input[name="doc"]').checked = true;
        doc.classList.add('ok');
        const st = doc.querySelector('.st');
        st.textContent = '✓ ' + file.name + ' (' + Math.max(1, Math.round(file.size / 1024)) + ' KB)';
        t.value = '';               // drop the file so it can never be submitted
        t.closest('.up').firstChild.textContent = 'Replace';
      }
      return;
    }
    if (t.name === 'doc') t.closest('.doc').classList.toggle('ok', t.checked);
    refresh();
  });

  form.addEventListener('submit', e => {
    const m = missing();
    if (m.length) {
      e.preventDefault();
      err.textContent = 'Please answer: ' + m.join(', ');
      err.hidden = false;
      err.scrollIntoView({ block: 'center' });
      return;
    }
    if (step < steps.length - 1) {
      e.preventDefault();
      show(step + 1);
      form.scrollIntoView();
    }
  });
  back.addEventListener('click', () => show(step - 1));

  bar.hidden = false;
  refresh();
  show(0);
}
