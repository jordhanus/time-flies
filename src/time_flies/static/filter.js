// Filter the table by problem type (the bars) and by text (the search box).
const rows = [...document.querySelectorAll("tbody tr")];
const bars = [...document.querySelectorAll(".bar")];
const search = document.getElementById("search");

function apply() {
  const check = bars.find((bar) => bar.getAttribute("aria-pressed") === "true")?.dataset.check;
  const query = search.value.trim().toLowerCase();
  let shown = 0;
  for (const row of rows) {
    const match =
      (!check || row.dataset.checks.split(" ").includes(check)) && row.dataset.text.includes(query);
    row.hidden = !match;
    if (match) shown += 1;
  }
  document.getElementById("shown").textContent = `${shown} buildings`;
}

for (const bar of bars) {
  bar.addEventListener("click", () => {
    const pressed = bar.getAttribute("aria-pressed") === "true";
    for (const other of bars) other.setAttribute("aria-pressed", "false");
    bar.setAttribute("aria-pressed", String(!pressed));
    apply();
  });
}
search.addEventListener("input", apply);
