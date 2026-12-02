// Goodbye page: show a different quote each time "Another quote" is pressed.
(function () {
  const card = document.getElementById("quote-card");
  if (!card) return;
  const quotes = JSON.parse(card.dataset.quotes);
  let index = Number(card.dataset.index);
  const text = document.getElementById("quote-text");
  const author = document.getElementById("quote-author");

  document.getElementById("quote-next").addEventListener("click", () => {
    index = (index + 1 + Math.floor(Math.random() * (quotes.length - 1))) % quotes.length;
    card.classList.remove("swap");
    void card.offsetWidth; // restart the fade animation
    card.classList.add("swap");
    text.textContent = quotes[index][0];
    author.textContent = quotes[index][1];
  });
})();
