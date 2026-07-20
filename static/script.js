const form = document.querySelector("#uploadForm");
const input = document.querySelector("#resumeInput");
const dropZone = document.querySelector(".drop-zone");
const fileLabel = document.querySelector("#fileLabel");
const button = document.querySelector("#analyzeButton");
const statusBox = document.querySelector("#status");
const results = document.querySelector("#results");

const setStatus = (message, isError = false) => {
  statusBox.textContent = message;
  statusBox.classList.toggle("error", isError);
};

const renderList = (id, items = []) => {
  const target = document.querySelector(id);
  target.innerHTML = "";
  const safeItems = items.length ? items : ["No items returned. Try another PDF or use AI analysis with an API key."];
  safeItems.forEach((item) => {
    const li = document.createElement("li");
    li.textContent = item;
    target.appendChild(li);
  });
};

const renderChips = (items = []) => {
  const target = document.querySelector("#missingSkills");
  target.innerHTML = "";
  items.forEach((item) => {
    const chip = document.createElement("span");
    chip.className = "chip";
    chip.textContent = item;
    target.appendChild(chip);
  });
};

const renderResults = (data) => {
  const score = Number(data.ats_score || 0);
  const scoreRing = document.querySelector("#scoreRing");
  document.querySelector("#atsScore").textContent = score;
  document.querySelector("#analysisSource").textContent = data.source || "Analysis";
  document.querySelector("#scoreCopy").textContent =
    score >= 80
      ? "Strong ATS alignment. Small refinements can make the resume sharper."
      : score >= 60
        ? "Good foundation. Add more keywords, metrics, and role-specific evidence."
        : "Needs focused optimization before applying to competitive roles.";
  scoreRing.classList.remove("needs-work", "good", "strong");
  scoreRing.classList.add(score >= 80 ? "strong" : score >= 60 ? "good" : "needs-work");
  document.querySelector("#scoreBar").style.width = `${Math.max(0, Math.min(score, 100))}%`;

  renderList("#strengths", data.strengths);
  renderList("#weaknesses", data.weaknesses);
  renderChips(data.missing_skills);
  document.querySelector("#strengthCount").textContent = data.strengths?.length || 0;
  document.querySelector("#weaknessCount").textContent = data.weaknesses?.length || 0;
  document.querySelector("#skillCount").textContent = data.missing_skills?.length || 0;

  document.querySelector("#summary").textContent = data.improved_summary || "";
  document.querySelector("#preview").textContent = data.resume_text_preview || "";
  results.classList.remove("hidden");
};

input.addEventListener("change", () => {
  fileLabel.textContent = input.files[0]?.name || "Choose or drop a PDF resume";
});

["dragenter", "dragover"].forEach((eventName) => {
  dropZone.addEventListener(eventName, (event) => {
    event.preventDefault();
    dropZone.classList.add("dragging");
  });
});

["dragleave", "drop"].forEach((eventName) => {
  dropZone.addEventListener(eventName, (event) => {
    event.preventDefault();
    dropZone.classList.remove("dragging");
  });
});

dropZone.addEventListener("drop", (event) => {
  const [file] = event.dataTransfer.files;
  if (!file) return;
  const transfer = new DataTransfer();
  transfer.items.add(file);
  input.files = transfer.files;
  fileLabel.textContent = file.name;
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!input.files.length) {
    setStatus("Select a PDF resume before analyzing.", true);
    return;
  }

  const formData = new FormData();
  formData.append("resume", input.files[0]);

  button.disabled = true;
  setStatus("Extracting resume text and analyzing fit...");

  try {
    const response = await fetch("/api/analyze", {
      method: "POST",
      body: formData,
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Analysis failed.");
    renderResults(data);
    setStatus("Analysis complete.");
  } catch (error) {
    setStatus(error.message, true);
  } finally {
    button.disabled = false;
  }
});
