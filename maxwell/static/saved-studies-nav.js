// A model address in the page's own address goes to the import form.
const incoming = new URLSearchParams(location.search).get('model');
if (incoming) {
  document.querySelector('#new-problem').open = true;
  const model = document.querySelector('#vulcan-id');
  model.value = incoming;
  model.focus();
}
