// Confirm destructive actions and validate matching password fields.
document.querySelectorAll('form[data-confirm]').forEach(form => {
  form.addEventListener('submit', event => {
    if (!window.confirm(form.dataset.confirm)) event.preventDefault();
  });
});
document.querySelectorAll('form').forEach(form => {
  const confirmation = form.querySelector('[name="confirm_password"]');
  const password = form.querySelector('[name="new_password"], [name="password"]');
  if (!confirmation || !password) return;
  const validate = () => confirmation.setCustomValidity(confirmation.value !== password.value ? 'Passwords must match.' : '');
  confirmation.addEventListener('input', validate);
  password.addEventListener('input', validate);
});
