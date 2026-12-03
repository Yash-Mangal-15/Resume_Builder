const form = document.getElementById("generator-form");
const generateBtn = document.getElementById("generate-btn");
const clearBtn = document.getElementById("clear-btn");
const statusBanner = document.getElementById("form-status");
const emptyState = document.getElementById("empty-state");
const resumeSection = document.getElementById("resume-section");
const coverLetterSection = document.getElementById("cover-letter-section");
const resumeOutput = document.getElementById("resume-output");
const coverLetterOutput = document.getElementById("cover-letter-output");

function setStatus(message, type) {
  if (!message) {
    statusBanner.className = "status-banner hidden";
    statusBanner.textContent = "";
    return;
  }
  statusBanner.className = `status-banner ${type}`;
  statusBanner.textContent = message;
}

function setLoading(isLoading) {
  generateBtn.disabled = isLoading;
  clearBtn.disabled = isLoading;
  generateBtn.textContent = isLoading ? "Generating..." : "Generate";
}

function updateOutputVisibility() {
  const hasResume = Boolean(resumeOutput.value.trim());
  const hasCoverLetter = Boolean(coverLetterOutput.value.trim());

  resumeSection.classList.toggle("hidden", !hasResume);
  coverLetterSection.classList.toggle("hidden", !hasCoverLetter);
  emptyState.classList.toggle("hidden", hasResume || hasCoverLetter);
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();

  const payload = {
    name: document.getElementById("name").value.trim(),
    email: document.getElementById("email").value.trim(),
    website: document.getElementById("website").value.trim(),
    phone: document.getElementById("phone").value.trim(),
    work_experience: document.getElementById("work_experience").value.trim(),
    education: document.getElementById("education").value.trim(),
    skills: document.getElementById("skills").value.trim(),
    job_description: document.getElementById("job_description").value.trim(),
    generate_resume: document.getElementById("generate_resume").checked,
    generate_cover_letter: document.getElementById("generate_cover_letter").checked,
  };

  if (
    !payload.name ||
    !payload.email ||
    !payload.work_experience ||
    !payload.education ||
    !payload.skills ||
    !payload.job_description
  ) {
    setStatus("Please fill in all required fields.", "error");
    return;
  }

  if (!payload.generate_resume && !payload.generate_cover_letter) {
    setStatus("Select at least one output: Resume or Cover Letter.", "error");
    return;
  }

  setLoading(true);
  setStatus("Generating documents with Gemini...", "loading");

  try {
    const response = await fetch("/api/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });

    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.detail || "Failed to generate documents.");
    }

    resumeOutput.value = data.resume || "";
    coverLetterOutput.value = data.cover_letter || "";
    updateOutputVisibility();
    setStatus("Documents generated successfully.", "success");
  } catch (error) {
    setStatus(error.message || "Unexpected error while generating.", "error");
  } finally {
    setLoading(false);
  }
});

clearBtn.addEventListener("click", () => {
  form.reset();
  document.getElementById("generate_resume").checked = true;
  resumeOutput.value = "";
  coverLetterOutput.value = "";
  updateOutputVisibility();
  setStatus("", "");
});

document.querySelectorAll(".copy-btn").forEach((button) => {
  button.addEventListener("click", async () => {
    const target = document.getElementById(button.dataset.target);
    if (!target || !target.value) return;

    await navigator.clipboard.writeText(target.value);
    const original = button.textContent;
    button.textContent = "Copied";
    setTimeout(() => {
      button.textContent = original;
    }, 1500);
  });
});

document.querySelectorAll(".export-btn").forEach((button) => {
  button.addEventListener("click", async () => {
    const target = document.getElementById(button.dataset.target);
    const content = target ? target.value.trim() : "";
    if (!content) return;

    const format = button.dataset.format;
    const docType = button.dataset.type;

    button.disabled = true;
    try {
      const response = await fetch(`/api/export/${format}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ content, doc_type: docType }),
      });

      if (!response.ok) {
        throw new Error("Export failed.");
      }

      const blob = await response.blob();
      const disposition = response.headers.get("Content-Disposition") || "";
      const match = disposition.match(/filename="([^"]+)"/);
      const filename = match ? match[1] : `${docType}.${format}`;

      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = filename;
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
    } catch (error) {
      setStatus(error.message || "Failed to export document.", "error");
    } finally {
      button.disabled = false;
    }
  });
});
