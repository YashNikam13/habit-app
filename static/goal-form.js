// Goal form: live preview, example ideas and quick target dates.
(function () {
  const form = document.getElementById("goal-form");
  if (!form) return;

  const title = document.getElementById("goal-title");
  const why = document.getElementById("goal-why");
  const date = document.getElementById("goal-date");
  const previewTitle = document.getElementById("preview-title");
  const previewWhy = document.getElementById("preview-why");
  const previewDate = document.getElementById("preview-date");
  const today = new Date(previewDate.dataset.today + "T00:00:00");

  function isoDate(d) {
    const pad = (n) => String(n).padStart(2, "0");
    return d.getFullYear() + "-" + pad(d.getMonth() + 1) + "-" + pad(d.getDate());
  }

  function showDate() {
    previewDate.className = "pill";
    if (!date.value) {
      previewDate.textContent = "No target date";
      return;
    }
    const target = new Date(date.value + "T00:00:00");
    const days = Math.round((target - today) / 86400000);
    const nice = target.toLocaleDateString("en-GB", { day: "2-digit", month: "short", year: "numeric" });
    if (days < 0) {
      previewDate.textContent = nice + " · in the past";
      previewDate.classList.add("pill-late");
    } else if (days === 0) {
      previewDate.textContent = nice + " · today";
      previewDate.classList.add("pill-soon");
    } else {
      previewDate.textContent = nice + " · " + days + " day" + (days === 1 ? "" : "s") + " left";
      if (days <= 7) previewDate.classList.add("pill-soon");
    }
  }

  function update() {
    // textContent, never innerHTML, so typed text can't inject markup.
    previewTitle.textContent = title.value.trim() || previewTitle.dataset.empty;
    previewWhy.textContent = why.value.trim();
    showDate();
  }

  form.querySelectorAll(".idea-chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      title.value = chip.dataset.title;
      if (!why.value.trim()) why.value = chip.dataset.why;
      form.querySelectorAll(".idea-chip").forEach((c) => c.classList.toggle("on", c === chip));
      update();
      title.focus();
    });
  });

  form.querySelectorAll(".date-chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      const months = Number(chip.dataset.months);
      if (months === 0) {
        date.value = "";
      } else {
        const d = new Date(today);
        d.setMonth(d.getMonth() + months);
        date.value = isoDate(d);
      }
      form.querySelectorAll(".date-chip").forEach((c) => c.classList.toggle("on", c === chip));
      update();
    });
  });

  [title, why, date].forEach((field) => field.addEventListener("input", update));
  date.addEventListener("change", update);
  update();
})();
