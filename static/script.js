// Small client-side enhancement: dismiss status messages after a short delay.
document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll(".flash").forEach((message) => {
    window.setTimeout(() => {
      message.style.opacity = "0";
      message.style.transition = "opacity 0.4s ease";
      window.setTimeout(() => message.remove(), 450);
    }, 3500);
  });
});
