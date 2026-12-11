// Hover: a vertical line and that day's values. Click or pick a date: load that day's hours.
for (const svg of document.querySelectorAll("svg.history")) {
  const card = svg.closest("section");
  const days = JSON.parse(card.querySelector("script").textContent);
  const cursor = svg.querySelector(".cursor");
  const readout = card.querySelector(".readout");

  const detail = card.querySelector(".day-detail");
  const pick = card.querySelector(".pick");

  // from screen pixels to SVG units (the plot runs from x=60 to x=1000) to a day number
  function position(event) {
    const x = new DOMPoint(event.clientX, event.clientY).matrixTransform(svg.getScreenCTM().inverse()).x;
    const i = Math.floor(((x - 60) / 940) * days.length);
    return { x, i: i >= 0 && i < days.length ? i : null };
  }

  async function show(date) {
    // a static host serves the page with a trailing slash, Flask without
    const page = location.pathname.replace(/\/$/, "");
    const response = await fetch(`${page}/${svg.dataset.meter}/${date}`);
    if (!response.ok) {
      detail.textContent = detail.dataset.missing;
      return;
    }
    detail.innerHTML = await response.text();
    pick.value = date;
  }

  svg.addEventListener("click", (event) => {
    const { i } = position(event);
    // plain date arithmetic in UTC, so no daylight-saving surprises
    if (i !== null) show(new Date(Date.parse(svg.dataset.start) + i * 864e5).toISOString().slice(0, 10));
  });
  pick.addEventListener("change", () => pick.value && show(pick.value));
  detail.addEventListener("click", (event) => {
    if (event.target.dataset.day) show(event.target.dataset.day);
  });

  svg.addEventListener("pointermove", (event) => {
    const { x, i } = position(event);
    if (i === null) return;
    const [date, mean, low, high, flagged] = days[i];
    cursor.setAttribute("x1", x);
    cursor.setAttribute("x2", x);
    cursor.setAttribute("visibility", "visible");
    const values = mean === null ? "no readings" : `average ${mean}, range ${low} to ${high}`;
    readout.textContent = `${date}: ${values}, ${Math.round(flagged * 100)}% of hours flagged`;
  });
}
