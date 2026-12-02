// Habit form: only show the day picker when the habit repeats once a week.
(function () {
  const frequency = document.getElementById("habit-frequency");
  const day = document.getElementById("habit-day");
  if (!frequency || !day) return;
  frequency.addEventListener("change", () => {
    day.hidden = frequency.value !== "weekly";
  });
})();
