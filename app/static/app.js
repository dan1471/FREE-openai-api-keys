const form = document.querySelector("#chat-form");
const textarea = document.querySelector("#message");
const messagesNode = document.querySelector("#messages");
const welcome = document.querySelector("#welcome");
const gradeSelect = document.querySelector("#grade");
const languageSelect = document.querySelector("#language");
const modeSelect = document.querySelector("#teaching-mode");
const fileInput = document.querySelector("#files");
const fileRow = document.querySelector("#file-row");
const fileList = document.querySelector("#file-list");
const sendButton = document.querySelector("#send");
const clearFilesButton = document.querySelector("#clear-files");
const resourceForm = document.querySelector("#resource-form");
const resourceTopic = document.querySelector("#resource-topic");
const resourceSubmit = document.querySelector("#resource-submit");
const resourceStatus = document.querySelector("#resource-status");
const resourceResults = document.querySelector("#resource-results");
const saveProgressToggle = document.querySelector("#save-progress");
const progressStatus = document.querySelector("#progress-status");

const allowedExtensions = new Set(["txt", "md", "py", "json", "csv", "html", "css", "js"]);
const maxFileBytes = 100_000;
const maxTotalBytes = 300_000;
const maxFiles = 5;
const progressKey = "jarvis.learning.progress.v1";
const history = [];
let selectedFiles = [];
let progress = { topicsExplored: 0, quizAnswersCorrect: 0 };

function resizeTextarea() {
  textarea.style.height = "auto";
  textarea.style.height = `${Math.min(textarea.scrollHeight, 180)}px`;
}

function addMessage(role, text, isError = false) {
  const row = document.createElement("div");
  row.className = `message ${role}${isError ? " error" : ""}`;
  if (role === "assistant") {
    const badge = document.createElement("span");
    badge.className = "message-badge";
    badge.textContent = "J";
    badge.setAttribute("aria-hidden", "true");
    row.append(badge);
  }
  const content = document.createElement("div");
  content.className = "message-content";
  content.textContent = text;
  row.append(content);
  messagesNode.append(row);
  row.scrollIntoView({ behavior: "smooth", block: "nearest" });
  return row;
}

function renderFiles() {
  fileList.replaceChildren();
  for (const file of selectedFiles) {
    const item = document.createElement("li");
    item.className = "file-chip";
    item.textContent = file.name;
    item.title = file.name;
    fileList.append(item);
  }
  fileRow.hidden = selectedFiles.length === 0;
}

function clearFiles() {
  selectedFiles = [];
  fileInput.value = "";
  renderFiles();
}

function updateProgressDisplay() {
  document.querySelector("#questions-count").textContent = String(progress.topicsExplored);
  document.querySelector("#quiz-count").textContent = String(progress.quizAnswersCorrect);
}

function validCount(value) {
  return Number.isSafeInteger(value) && value >= 0;
}

function loadProgress() {
  try {
    const stored = localStorage.getItem(progressKey);
    if (stored) {
      const saved = JSON.parse(stored);
      if (saved && validCount(saved.topicsExplored) && validCount(saved.quizAnswersCorrect)) {
        progress = {
          topicsExplored: saved.topicsExplored,
          quizAnswersCorrect: saved.quizAnswersCorrect,
        };
      }
    }
  } catch {
    saveProgressToggle.checked = false;
    progressStatus.textContent = "Local storage is unavailable in this browser; progress will not be saved.";
  }
  updateProgressDisplay();
}

function saveProgress() {
  if (!saveProgressToggle.checked) return;
  try {
    localStorage.setItem(progressKey, JSON.stringify(progress));
    progressStatus.textContent = "Only totals are saved in this browser; no names, questions, files, or grades are stored.";
  } catch {
    progressStatus.textContent = "Could not save local progress in this browser. Your learning chat still works.";
  }
}

function renderQuiz(quiz, container) {
  const card = document.createElement("section");
  card.className = "quiz-card";
  const heading = document.createElement("h3");
  heading.textContent = quiz.title || "Quick quiz";
  card.append(heading);

  quiz.questions.forEach((question, questionIndex) => {
    const fieldset = document.createElement("fieldset");
    fieldset.className = "quiz-question";
    const legend = document.createElement("legend");
    legend.textContent = `${questionIndex + 1}. ${question.question}`;
    fieldset.append(legend);
    const feedback = document.createElement("p");
    feedback.className = "quiz-feedback";
    feedback.setAttribute("aria-live", "polite");

    question.choices.forEach((choice, choiceIndex) => {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "quiz-choice";
      button.textContent = choice;
      button.setAttribute("aria-pressed", "false");
      button.addEventListener("click", () => {
        fieldset.querySelectorAll(".quiz-choice").forEach((item, index) => {
          item.disabled = true;
          item.setAttribute("aria-pressed", String(index === choiceIndex));
        });
        const correct = choiceIndex === question.answer_index;
        button.classList.add(correct ? "correct" : "incorrect");
        if (!correct) fieldset.querySelectorAll(".quiz-choice")[question.answer_index].classList.add("correct");
        feedback.textContent = `${correct ? "That’s right!" : "Not quite."} ${question.explanation}`;
        if (correct) progress.quizAnswersCorrect += 1;
        updateProgressDisplay();
        saveProgress();
      });
      fieldset.append(button);
    });
    fieldset.append(feedback);
    card.append(fieldset);
  });
  container.append(card);
}

function renderResources(resources) {
  resourceResults.replaceChildren();
  if (resources.length === 0) {
    resourceStatus.textContent = "No matching videos were returned. Try a broader learning topic.";
    return;
  }
  resourceStatus.textContent = `${resources.length} video${resources.length === 1 ? "" : "s"} found. Check the title and channel before watching.`;
  for (const resource of resources) {
    let url;
    try {
      url = new URL(resource.url);
    } catch {
      continue;
    }
    if (url.protocol !== "https:" || url.hostname !== "www.youtube.com" || !url.pathname.startsWith("/watch")) {
      continue;
    }
    const item = document.createElement("li");
    item.className = "resource-item";
    const title = document.createElement("a");
    title.href = url.href;
    title.target = "_blank";
    title.rel = "noopener noreferrer";
    title.referrerPolicy = "no-referrer";
    title.textContent = resource.title;
    const attribution = document.createElement("p");
    attribution.className = "resource-attribution";
    const date = resource.published_at ? new Date(resource.published_at) : null;
    const dateLabel = date && !Number.isNaN(date.valueOf()) ? ` · ${date.toLocaleDateString()}` : "";
    attribution.textContent = `YouTube · ${resource.channel}${dateLabel}`;
    const description = document.createElement("p");
    description.className = "resource-description";
    description.textContent = resource.description;
    item.append(title, attribution, description);
    resourceResults.append(item);
  }
}

fileInput.addEventListener("change", () => {
  const candidates = Array.from(fileInput.files || []);
  const existing = new Set(selectedFiles.map(file => file.name));
  const next = [...selectedFiles];
  for (const file of candidates) {
    const extension = file.name.split(".").pop().toLowerCase();
    if (!allowedExtensions.has(extension)) {
      addMessage("assistant", `${file.name} is not a supported text or code file.`, true);
      continue;
    }
    if (file.size > maxFileBytes) {
      addMessage("assistant", `${file.name} is larger than the 100 KB file limit.`, true);
      continue;
    }
    if (existing.has(file.name)) continue;
    if (next.length >= maxFiles) {
      addMessage("assistant", `You can attach up to ${maxFiles} files at a time.`, true);
      break;
    }
    if (next.reduce((sum, item) => sum + item.size, 0) + file.size > maxTotalBytes) {
      addMessage("assistant", "Uploaded files must total 300 KB or less.", true);
      continue;
    }
    next.push(file);
    existing.add(file.name);
  }
  selectedFiles = next;
  renderFiles();
  fileInput.value = "";
});

clearFilesButton.addEventListener("click", clearFiles);
textarea.addEventListener("input", resizeTextarea);

document.querySelectorAll(".suggestion").forEach(button => {
  button.addEventListener("click", () => {
    textarea.value = button.dataset.prompt;
    textarea.focus();
    if (button.dataset.focus === "files") fileInput.click();
    resizeTextarea();
  });
});

form.addEventListener("submit", async event => {
  event.preventDefault();
  const message = textarea.value.trim();
  if (!message || sendButton.disabled) return;

  welcome.hidden = true;
  addMessage("user", message);
  const pending = addMessage("assistant", "Thinking through this with you…");
  sendButton.disabled = true;
  textarea.disabled = true;

  try {
    const files = await Promise.all(selectedFiles.map(async file => ({
      name: file.name,
      content: await file.text(),
    })));
    const response = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        message,
        history: history.slice(-12),
        files,
        grade: gradeSelect.value,
        language: languageSelect.value,
        teaching_mode: modeSelect.value,
      }),
    });
    const payload = await response.json();
    if (!response.ok) throw new Error(payload.error || "Jarvis couldn’t answer that. Please try again.");

    pending.querySelector(".message-content").textContent = "";
    if (payload.quiz) {
      renderQuiz(payload.quiz, pending);
    } else {
      pending.querySelector(".message-content").textContent = payload.reply;
      history.push({ role: "user", content: message });
      history.push({ role: "assistant", content: payload.reply });
    }
    progress.topicsExplored += 1;
    updateProgressDisplay();
    saveProgress();
    textarea.value = "";
    clearFiles();
    welcome.hidden = true;
  } catch (error) {
    pending.classList.add("error");
    pending.querySelector(".message-content").textContent = error.message || "Something went wrong. Please try again.";
  } finally {
    textarea.disabled = false;
    sendButton.disabled = false;
    resizeTextarea();
    textarea.focus();
  }
});

resourceForm.addEventListener("submit", async event => {
  event.preventDefault();
  const topic = resourceTopic.value.trim();
  if (!topic || resourceSubmit.disabled) return;
  resourceSubmit.disabled = true;
  resourceStatus.textContent = "Searching YouTube for learning videos…";
  resourceResults.replaceChildren();
  try {
    const response = await fetch("/api/resources", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        topic,
        grade: gradeSelect.value,
        language: languageSelect.value,
      }),
    });
    const payload = await response.json();
    if (!response.ok) throw new Error(payload.error || "Video search failed. Please try again.");
    renderResources(payload.resources || []);
  } catch (error) {
    resourceStatus.textContent = error.message || "Video search failed. Please try again.";
  } finally {
    resourceSubmit.disabled = false;
  }
});

saveProgressToggle.addEventListener("change", () => {
  if (saveProgressToggle.checked) {
    saveProgress();
  } else {
    try {
      localStorage.removeItem(progressKey);
      progressStatus.textContent = "Local progress is off; previously saved totals were removed.";
    } catch {
      progressStatus.textContent = "Could not remove locally saved totals in this browser.";
    }
  }
});

document.querySelector("#clear-progress").addEventListener("click", () => {
  progress = { topicsExplored: 0, quizAnswersCorrect: 0 };
  updateProgressDisplay();
  try {
    localStorage.removeItem(progressKey);
    progressStatus.textContent = "Local progress cleared.";
  } catch {
    progressStatus.textContent = "Progress reset for this page, but saved totals could not be removed.";
  }
});

loadProgress();
