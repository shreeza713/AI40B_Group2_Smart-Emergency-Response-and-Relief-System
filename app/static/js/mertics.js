const form = document.querySelector("#filters");
const average = document.querySelector("#average");
const buttons = document.querySelectorAll("[data-format]");
const query = () => new URLSearchParams(new FormData(form)).toString();
let chart;

async function load() {
  buttons.forEach(b => (b.disabled = true));
  const res = await fetch(`/metrics/data?${query()}`);
  chart?.destroy();
  if (!res.ok) {
    average.textContent = "Could not load. Check the dates.";
    return;
  }
  const data = await res.json();
  const s = data.average_seconds;
  average.textContent = data.count
    ? `Average: ${Math.floor(s / 60)}m ${s % 60}s (${data.count} incidents)`
    : "No data for this selection";
  buttons.forEach(b => (b.disabled = !data.count));
  chart = new Chart(document.querySelector("#trend"), {
    type: "line",
    data: {
      labels: data.trend.map(p => p.period),
      datasets: [{ label: "Average minutes",
                   data: data.trend.map(p => +(p.seconds / 60).toFixed(2)) }]
    },
    options: { maintainAspectRatio: false }
  });
}

form.addEventListener("change", load);
buttons.forEach(b => b.addEventListener("click", () => {
  location.href = `/metrics/export/${b.dataset.format}?${query()}`;
}));
load();