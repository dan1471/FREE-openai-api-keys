const form = document.querySelector("#chat-form");
const textarea = document.querySelector("#message");
const messagesNode = document.querySelector("#messages");
const welcome = document.querySelector("#welcome");
const fileInput = document.querySelector("#files");
const fileRow = document.querySelector("#file-row");
const fileList = document.querySelector("#file-list");
const sendButton = document.querySelector("#send");
const clearFilesButton = document.querySelector("#clear-files");

const allowedExtensions = new Set(["txt", "md", "py", "json", "csv", "html", "css", "js"]);
const maxFileBytes = 100_000;
const maxTotalBytes = 300_000;
const maxFiles = 5;
const history = [];
let selectedFiles = [];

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
    resizeTextarea();
  });
});

form.addEventListener("submit", async event => {
  event.preventDefault();
  const message = textarea.value.trim();
  if (!message || sendButton.disabled) return;

  welcome.hidden = true;
  addMessage("user", message);
  const pending = addMessage("assistant", "Thinking…");
  const filesToSend = selectedFiles;
  sendButton.disabled = true;
  textarea.disabled = true;

  try {
    const files = await Promise.all(filesToSend.map(async file => ({
      name: file.name,
      content: await file.text(),
    })));
    const response = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message, history: history.slice(-12), files }),
    });
    const payload = await response.json();
    if (!response.ok) throw new Error(payload.error || "Jarvis couldn't answer that. Please try again.");
    pending.querySelector(".message-content").textContent = payload.reply;
    history.push({ role: "user", content: message });
    history.push({ role: "assistant", content: payload.reply });
    clearFiles();
  } catch (error) {
    pending.classList.add("error");
    pending.querySelector(".message-content").textContent = error.message || "Something went wrong. Please try again.";
  } finally {
    textarea.value = "";
    textarea.disabled = false;
    sendButton.disabled = false;
    resizeTextarea();
    textarea.focus();
  }
});
