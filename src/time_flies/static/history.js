// Show the day under the pointer: a vertical line on the chart and its values above it.
for (const svg of document.querySelectorAll("svg.history")) {
  const card = svg.closest("section");
  const days = JSON.parse(card.querySelector("script").textContent);
  const cursor = svg.querySelector(".cursor");
  const readout = card.querySelector(".readout");

  svg.addEventListener("pointermove", (event) => {
    // from screen pixels to SVG units (the plot runs from x=60 to x=1000)
    const x = new DOMPoint(event.clientX, event.clientY).matrixTransform(svg.getScreenCTM().inverse()).x;
    const i = Math.floor(((x - 60) / 940) * days.length);
    if (i < 0 || i >= days.length) return;
    const [date, mean, low, high, flagged] = days[i];
    cursor.setAttribute("x1", x);
    cursor.setAttribute("x2", x);
    cursor.setAttribute("visibility", "visible");
    const values = mean === null ? "no readings" : `average ${mean}, range ${low} to ${high}`;
    readout.textContent = `${date}: ${values}, ${Math.round(flagged * 100)}% of hours flagged`;
  });
}
