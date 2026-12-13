(() => {
  'use strict';
  if (document.querySelector('[data-lil-experiments]')) return;
  const link = document.createElement('a');
  link.href = 'experiments.html';
  link.className = 'nav';
  link.dataset.lilExperiments = 'true';
  link.setAttribute('aria-label', 'Open the Experiment Center');
  const icon = document.createElement('span');
  icon.setAttribute('aria-hidden', 'true');
  icon.textContent = '↗';
  link.append(icon, document.createTextNode(' Experiment Center'));
  const nav = document.querySelector('nav[aria-label="Main navigation"]');
  if (nav) nav.append(link);
})();
