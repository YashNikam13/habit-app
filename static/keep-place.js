// Today page: ticking a task reloads the page, so remember where the user was
// and scroll back there, instead of jumping to the top.
(function () {
  const KEY = "today-scroll";
  const saved = sessionStorage.getItem(KEY);
  if (saved !== null) {
    sessionStorage.removeItem(KEY);
    window.scrollTo(0, Number(saved));
  }
  document.addEventListener("submit", (event) => {
    if (/\/done$/.test(event.target.getAttribute("action") || "")) {
      sessionStorage.setItem(KEY, String(window.scrollY));
    }
  });
})();
