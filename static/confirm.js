// Shows the app's own "Are you sure?" dialog before submitting any form
// that has a data-confirm-title attribute (log out and the delete buttons).
const dialog = document.querySelector(".confirm-dialog");

document.addEventListener("submit", (event) => {
  const form = event.target;
  if (!dialog || !form.dataset.confirmTitle) return;
  event.preventDefault();

  dialog.querySelector(".confirm-icon").textContent = form.dataset.confirmIcon || "";
  dialog.querySelector("#confirm-title").textContent = form.dataset.confirmTitle;
  dialog.querySelector(".confirm-message").textContent = form.dataset.confirmMessage || "";
  const ok = dialog.querySelector(".confirm-ok");
  ok.textContent = form.dataset.confirmOk || "OK";
  ok.classList.toggle("danger", "confirmDanger" in form.dataset);
  dialog.querySelector(".confirm-cancel").textContent = form.dataset.confirmCancel || "Cancel";

  dialog.returnValue = "";
  dialog.showModal();
  dialog.addEventListener("close", () => {
    if (dialog.returnValue === "ok") form.submit();
  }, { once: true });
});

// Clicking the dark area around the dialog cancels it.
dialog?.addEventListener("click", (event) => {
  if (event.target === dialog) dialog.close("cancel");
});
