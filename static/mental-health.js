(() => {
  const directory = document.querySelector('#mh-directory');
  const budget = document.querySelector('#mh-cost');
  if (!directory || !budget) return;
  const cards = [...directory.querySelectorAll('[data-topic]')];
  const filter = document.createElement('div');
  filter.id = 'mh-filter';
  filter.innerHTML = '<label>What do you need?<select></select></label><output aria-live="polite"></output>';
  const select = filter.querySelector('select');
  const topics = {all:'All services', medical:'Medical care', therapy:'Assessment or therapy',
    language:'Migration and language', student:'Student support', young:'Young people',
    specialist:'Specialist counselling', family:'Help for someone else', insurance:'No insurance'};
  for (const [key,label] of Object.entries(topics)) select.add(new Option(label,key));
  function update() {
    for (const card of cards) card.hidden = select.value !== 'all' && card.dataset.topic !== select.value;
    filter.querySelector('output').textContent = 'Showing ' + cards.filter(c => !c.hidden).length + ' of ' + cards.length;
  }
  directory.prepend(filter);
  select.addEventListener('change', update);
  update();

  budget.innerHTML = '<strong>Estimate your costs</strong><small>Use the contribution confirmed by your insurer. Leave it at zero if unsure. Figures stay in this browser tab.</small>' +
    '<label>Fee per visit (€)<input type="number" min="0" step="0.01" value="100" required></label>' +
    '<label>Contribution per visit (€)<input type="number" min="0" step="0.01" value="0" required></label>' +
    '<label>Number of visits<input type="number" min="1" step="1" value="4" required></label>' +
    '<output aria-live="polite"></output>';
  const inputs = [...budget.querySelectorAll('input')];
  const money = new Intl.NumberFormat('en-IE',{style:'currency',currency:'EUR'});
  function calculate() {
    const [fee,refund,count] = inputs.map(el => el.valueAsNumber);
    const total = Math.round(fee*100)*count;
    const back = Math.round(refund*100)*count;
    const valid = inputs.every(el=>el.validity.valid) && Number.isSafeInteger(total) && refund <= fee;
    budget.querySelector('output').textContent = valid ?
      'Upfront ' + money.format(total/100) + ' · Back ' + money.format(back/100) + ' · You pay ' + money.format((total-back)/100) :
      'Use non-negative amounts, a contribution no higher than the fee and a whole number of visits above zero.';
  }
  budget.addEventListener('input',calculate);
  calculate();
})();
