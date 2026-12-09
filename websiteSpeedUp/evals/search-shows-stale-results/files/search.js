// Docs search. The API returns [{ title, url, excerpt }] for a query.
const input = document.getElementById('search');
const results = document.getElementById('results');

input.addEventListener('keyup', async function () {
  const query = input.value;

  if (query.length === 0) {
    results.innerHTML = '';
    return;
  }

  results.innerHTML = '<div class="spinner"></div>';

  try {
    const response = await fetch('/api/search?q=' + query);
    const data = await response.json();
    renderResults(data);
  } catch (e) {
    results.innerHTML = '<p class="error">Something went wrong</p>';
  }
});

function renderResults(items) {
  if (items.length === 0) {
    results.innerHTML = '<p class="empty">No results</p>';
    return;
  }
  results.innerHTML = items
    .map(
      (item) =>
        '<a class="result" href="' + item.url + '">' +
        '<strong>' + item.title + '</strong>' +
        '<span>' + item.excerpt + '</span>' +
        '</a>'
    )
    .join('');
}
