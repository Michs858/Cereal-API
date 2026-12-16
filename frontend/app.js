const grid = document.querySelector('#cereal-grid');
const searchInput = document.querySelector('#search');
const typeFilter = document.querySelector('#type-filter');
const manufacturerFilter = document.querySelector('#mfr-filter');
const sortSelect = document.querySelector('#sort');
const count = document.querySelector('#results-count');
const statusMessage = document.querySelector('#status');
const indicator = document.querySelector('#api-indicator');
const apiLabel = document.querySelector('#api-label');
const apiInput = document.querySelector('#api-url');
const apiForm = document.querySelector('#api-form');
const refreshButton = document.querySelector('#refresh');

let cereals = [];
let apiBase = localStorage.getItem('cereal-api-url') || apiInput.value;
apiInput.value = apiBase;

const manufacturers = {
  A: 'American Home Food Products', G: 'General Mills', K: 'Kellogg’s', N: 'Nabisco',
  P: 'Post', Q: 'Quaker Oats', R: 'Ralston Purina'
};

function cleanBaseUrl(value) {
  return value.trim().replace(/\/+$/, '');
}

function setConnection(connected, message) {
  indicator.classList.toggle('online', connected);
  indicator.classList.toggle('offline', !connected);
  apiLabel.textContent = message;
}

function showError(message) {
  statusMessage.textContent = message;
  statusMessage.hidden = false;
}

function hideError() {
  statusMessage.hidden = true;
  statusMessage.textContent = '';
}

function formatNumber(value, maximumFractionDigits = 1) {
  if (value === null || value === undefined) return '—';
  return new Intl.NumberFormat('da-DK', { maximumFractionDigits }).format(value);
}

function makeNutrition(value, label, suffix = '') {
  const item = document.createElement('div');
  const amount = document.createElement('strong');
  const name = document.createElement('span');
  amount.textContent = `${formatNumber(value)}${suffix}`;
  name.textContent = label;
  item.append(amount, name);
  return item;
}

function createCard(cereal) {
  const card = document.createElement('article');
  card.className = 'cereal-card';

  const imageArea = document.createElement('div');
  imageArea.className = 'card-image';
  const placeholder = document.createElement('span');
  placeholder.className = 'image-placeholder';
  placeholder.textContent = cereal.name.slice(0, 1);
  imageArea.append(placeholder);

  const image = document.createElement('img');
  image.src = `${apiBase}/cereals/${encodeURIComponent(cereal.id)}/image`;
  image.alt = cereal.name;
  image.loading = 'lazy';
  image.addEventListener('load', () => placeholder.remove(), { once: true });
  image.addEventListener('error', () => image.remove(), { once: true });
  imageArea.append(image);

  const body = document.createElement('div');
  body.className = 'card-body';
  const meta = document.createElement('div');
  meta.className = 'card-meta';
  const maker = document.createElement('span');
  maker.textContent = manufacturers[cereal.mfr] || `Producent ${cereal.mfr}`;
  const type = document.createElement('span');
  type.className = `type-tag${cereal.type === 'H' ? ' hot' : ''}`;
  type.textContent = cereal.type === 'H' ? 'Varm' : 'Kold';
  meta.append(maker, type);

  const title = document.createElement('h3');
  title.textContent = cereal.name;
  const nutrition = document.createElement('div');
  nutrition.className = 'nutrition';
  nutrition.append(
    makeNutrition(cereal.calories, 'kalorier'),
    makeNutrition(cereal.protein, 'protein', ' g'),
    makeNutrition(cereal.sugars, 'sukker', ' g')
  );
  body.append(meta, title, nutrition);

  if (cereal.rating !== null && cereal.rating !== undefined) {
    const rating = document.createElement('div');
    rating.className = 'rating';
    rating.textContent = '★';
    const ratingValue = document.createElement('span');
    ratingValue.textContent = `Bedømmelse ${formatNumber(cereal.rating, 2)}`;
    rating.append(ratingValue);
    body.append(rating);
  }
  card.append(imageArea, body);
  return card;
}

function render() {
  const query = searchInput.value.trim().toLocaleLowerCase('da');
  const selectedType = typeFilter.value;
  const selectedManufacturer = manufacturerFilter.value;
  const sorted = cereals.filter((cereal) => {
    const nameMatches = cereal.name.toLocaleLowerCase('da').includes(query);
    return nameMatches && (!selectedType || cereal.type === selectedType)
      && (!selectedManufacturer || cereal.mfr === selectedManufacturer);
  });

  if (sortSelect.value === 'calories') sorted.sort((a, b) => (b.calories ?? -1) - (a.calories ?? -1));
  else if (sortSelect.value === 'rating') sorted.sort((a, b) => (b.rating ?? -1) - (a.rating ?? -1));
  else sorted.sort((a, b) => a.name.localeCompare(b.name, 'da'));

  grid.replaceChildren(...sorted.map(createCard));
  count.textContent = `Viser ${sorted.length} af ${cereals.length} produkter`;
  if (cereals.length && sorted.length === 0) {
    showError('Ingen produkter matcher din søgning. Prøv at ændre filtrene.');
  } else {
    hideError();
  }
}

function populateManufacturers() {
  const codes = [...new Set(cereals.map((cereal) => cereal.mfr))].sort();
  manufacturerFilter.replaceChildren(new Option('Alle producenter', ''));
  for (const code of codes) {
    manufacturerFilter.add(new Option(manufacturers[code] || `Producent ${code}`, code));
  }
}

async function loadCereals() {
  hideError();
  setConnection(false, 'Forbinder til Cereal API…');
  count.textContent = 'Henter sortimentet…';
  refreshButton.disabled = true;
  apiBase = cleanBaseUrl(apiInput.value);
  try {
    const response = await fetch(`${apiBase}/cereals`);
    if (!response.ok) throw new Error(`API’et svarede med status ${response.status}.`);
    const result = await response.json();
    if (!Array.isArray(result)) throw new Error('API’et returnerede et uventet dataformat.');
    cereals = result;
    populateManufacturers();
    setConnection(true, `Forbundet · ${new URL(apiBase).host}`);
    render();
  } catch (error) {
    cereals = [];
    grid.replaceChildren();
    count.textContent = 'Sortimentet kunne ikke hentes';
    setConnection(false, 'Ingen forbindelse til Cereal API');
    showError(`${error.message} Tjek at API’et kører, og at adressen er korrekt. Lokal standardadresse: http://127.0.0.1:8000`);
  } finally {
    refreshButton.disabled = false;
  }
}

for (const control of [searchInput, typeFilter, manufacturerFilter, sortSelect]) {
  control.addEventListener('input', render);
  control.addEventListener('change', render);
}
refreshButton.addEventListener('click', loadCereals);
apiForm.addEventListener('submit', (event) => {
  event.preventDefault();
  const value = cleanBaseUrl(apiInput.value);
  try {
    const parsed = new URL(value);
    if (!['http:', 'https:'].includes(parsed.protocol)) throw new Error('Brug en HTTP- eller HTTPS-adresse.');
    apiInput.value = value;
    localStorage.setItem('cereal-api-url', value);
    loadCereals();
  } catch (error) {
    showError(error.message || 'Indtast en gyldig API-adresse.');
  }
});

loadCereals();
