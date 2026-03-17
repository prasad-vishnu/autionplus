/* Auction+ — main.js
   Client-side utilities: password toggle, flash auto-dismiss, tab buttons.
*/

// ── Password visibility toggle ────────────────────────────────────────────────
function togglePassword(inputId, btn) {
  const input = document.getElementById(inputId);
  if (!input) return;

  const isPassword = input.type === 'password';
  input.type = isPassword ? 'text' : 'password';

  // Swap between open/closed eye SVG paths
  const svg = btn.querySelector('svg');
  if (!svg) return;

  if (isPassword) {
    // Show "eye-off" icon (password visible)
    svg.innerHTML = `
      <path d="M17.94 17.94A10.07 10.07 0 0112 20c-7 0-11-8-11-8a18.45 18.45 0 015.06-5.94"/>
      <path d="M9.9 4.24A9.12 9.12 0 0112 4c7 0 11 8 11 8a18.5 18.5 0 01-2.16 3.19"/>
      <line x1="1" y1="1" x2="23" y2="23"/>`;
  } else {
    // Show "eye" icon (password hidden)
    svg.innerHTML = `
      <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/>
      <circle cx="12" cy="12" r="3"/>`;
  }
}

// ── Auto-dismiss flash messages after 5 seconds ───────────────────────────────
document.addEventListener('DOMContentLoaded', function () {
  const flashes = document.querySelectorAll('.flash');
  flashes.forEach(function (el) {
    setTimeout(function () {
      el.style.transition = 'opacity .4s, transform .4s';
      el.style.opacity = '0';
      el.style.transform = 'translateX(120%)';
      setTimeout(function () { el.remove(); }, 420);
    }, 5000);
  });

  // ── Tab button group behaviour ──────────────────────────────────────────────
  document.querySelectorAll('.widget__actions').forEach(function (group) {
    group.querySelectorAll('.tab-btn').forEach(function (btn) {
      btn.addEventListener('click', function () {
        group.querySelectorAll('.tab-btn').forEach(function (b) {
          b.classList.remove('tab-btn--active');
        });
        btn.classList.add('tab-btn--active');
      });
    });
  });

  // ── Client-side sign-up form validation ────────────────────────────────────
  const signupForm = document.querySelector('form[action*="signup"]');
  if (signupForm) {
    signupForm.addEventListener('submit', function (e) {
      const terms = signupForm.querySelector('input[name="terms"]');
      if (terms && !terms.checked) {
        e.preventDefault();
        showInlineError(terms, 'You must agree to the Terms & Conditions.');
        return;
      }

      const pw = signupForm.querySelector('input[name="password"]');
      if (pw && pw.value.length < 8) {
        e.preventDefault();
        showInlineError(pw, 'Password must be at least 8 characters.');
      }
    });
  }

  // ── Highlight active topbar link ────────────────────────────────────────────
  const currentPath = window.location.pathname;
  document.querySelectorAll('.topbar__nav-link').forEach(function (link) {
    if (link.getAttribute('href') === currentPath) {
      link.classList.add('topbar__nav-link--active');
    }
  });
});

// ── Helper: show a small inline error below an input ─────────────────────────
function showInlineError(input, message) {
  // Remove any existing error
  const existing = input.parentElement.querySelector('.input-error');
  if (existing) existing.remove();

  const err = document.createElement('p');
  err.className = 'input-error';
  err.textContent = message;
  err.style.cssText = 'color:#ef4444;font-size:.78rem;margin-top:.25rem;';
  input.parentElement.appendChild(err);
  input.focus();

  input.addEventListener('input', function () {
    err.remove();
  }, { once: true });
}
