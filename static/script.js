// Mobile menu
const menuBtn = document.getElementById("menuBtn");
if (menuBtn) menuBtn.addEventListener("click", () => document.getElementById("nav").classList.toggle("open"));

// Show chosen file name
const fileInput = document.getElementById("resume");
if (fileInput) fileInput.addEventListener("change", () => {
  const n = fileInput.files.length;
  document.getElementById("fileName").textContent = n === 0 ? "Click to choose PDF resumes (you can select many)" : (n === 1 ? fileInput.files[0].name : n + " resumes selected");
});

// Loading state on submit
const form = document.getElementById("analyzeForm");
if (form) form.addEventListener("submit", () => {
  const b = document.getElementById("submitBtn");
  b.textContent = "Analyzing...";
});

// Animate score rings
document.querySelectorAll(".ring").forEach(ring => {
  const target = parseFloat(ring.dataset.score) || 0;
  let cur = 0;
  const timer = setInterval(() => {
    cur = Math.min(cur + target / 40, target);
    ring.style.setProperty("--s", cur);
    if (cur >= target) clearInterval(timer);
  }, 20);
});

// Count-up numbers
document.querySelectorAll(".count").forEach(el => {
  const to = parseInt(el.dataset.to, 10);
  let n = 0;
  const t = setInterval(() => {
    n += Math.max(1, Math.round(to / 40));
    if (n >= to) { n = to; clearInterval(t); }
    el.textContent = n;
  }, 30);
});


// Custom marking weights: live total and client-side validation
const weightInputs = ["skillWeight", "universityWeight", "experienceWeight"]
  .map(id => document.getElementById(id))
  .filter(Boolean);
if (weightInputs.length === 3) {
  const totalDisplay = document.getElementById("weightTotal");
  const errorDisplay = document.getElementById("weightError");
  const analyzeForm = document.getElementById("analyzeForm");

  const updateWeightTotal = () => {
    const values = weightInputs.map(input => input.value === "" ? NaN : Number(input.value));
    const validNumbers = values.every(value => Number.isInteger(value) && value >= 0 && value <= 100);
    const total = values.reduce((sum, value) => sum + (Number.isFinite(value) ? value : 0), 0);
    totalDisplay.textContent = `${total}%`;
    totalDisplay.style.color = validNumbers && total === 100 ? "#34d399" : "#fca5a5";
    errorDisplay.hidden = validNumbers && total === 100;
    return validNumbers && total === 100;
  };

  weightInputs.forEach(input => input.addEventListener("input", updateWeightTotal));
  if (analyzeForm) {
    analyzeForm.addEventListener("submit", event => {
      if (!updateWeightTotal()) {
        event.preventDefault();
        errorDisplay.hidden = false;
        errorDisplay.scrollIntoView({ behavior: "smooth", block: "center" });
      }
    });
  }
  updateWeightTotal();
}
