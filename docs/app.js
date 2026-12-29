const sample = document.querySelector("#sample");
const size = document.querySelector("#size");
const invert = document.querySelector("#invert");
const hint = document.querySelector("#hint");
const message = document.querySelector("#message");
const group = document.querySelector("#group");
const groups = document.querySelector("#groups");
const options = [...groups.children];
let selected = 0;
let active = 0;
const map = document.querySelector("#map");
const instruction = hint.textContent;
const copyHint = message.textContent;
let characters = "";

function preview() {
  document.querySelector("#pixels").value = size.value + " px";
  sample.style.fontSize = size.value + "px";
  sample.style.height = "0";
  sample.style.height = sample.scrollHeight + 6 + "px";
  const missing = [...new Set(sample.value.normalize("NFC"))]
    .filter(char => char.trim() && !characters.includes(char));
  hint.textContent = characters && missing.length
    ? "Fallback characters: " + missing.join(" ")
    : instruction;
}

function reset() {
  size.value = window.matchMedia("(max-width: 760px)").matches ? 32 : 64;
  sample.value = sample.defaultValue;
  sample.classList.remove("dark");
  invert.setAttribute("aria-pressed", "false");
  preview();
}

function showGroup() {
  const filters = [
    char => char.codePointAt(0) < 128,
    char => char.codePointAt(0) >= 128 && /\p{Letter}/u.test(char),
    char => char.codePointAt(0) >= 128 && !/\p{Letter}/u.test(char),
    () => true
  ];
  const visible = [...characters].filter(filters[selected]);
  message.textContent = copyHint;
  map.replaceChildren(...visible.map(char => {
    const button = document.createElement("button");
    const code = "U+" + char.codePointAt(0).toString(16).toUpperCase().padStart(4, "0");
    button.title = code;
    button.dataset.value = char;
    button.textContent = char.trim() && char !== "\u00ad" ? char : "□";
    button.setAttribute("aria-label", "Copy " + char + " " + code);
    return button;
  }));
}

map.addEventListener("click", async event => {
  const button = event.target.closest("button");
  if (!button) return;
  try {
    await navigator.clipboard.writeText(button.dataset.value);
    message.textContent = "Copied " + button.dataset.value + " (" + button.title + ")";
  } catch {
    window.prompt("Copy this character", button.dataset.value);
  }
});

invert.addEventListener("click", () => {
  invert.setAttribute("aria-pressed", sample.classList.toggle("dark"));
});
document.querySelector("#reset").addEventListener("click", reset);
function highlight(index) {
  options[active].classList.remove("active");
  active = (index + options.length) % options.length;
  options[active].classList.add("active");
  group.setAttribute("aria-activedescendant", options[active].id);
  options[active].scrollIntoView({ block: "nearest" });
}

function openGroup() {
  const { top, bottom } = group.getBoundingClientRect();
  groups.hidden = false;
  const below = window.innerHeight - bottom;
  groups.classList.toggle("above", below < groups.offsetHeight + 16 && top > below);
  group.setAttribute("aria-expanded", "true");
  highlight(selected);
}

function closeGroup() {
  groups.hidden = true;
  group.setAttribute("aria-expanded", "false");
  group.removeAttribute("aria-activedescendant");
}

function choose(index) {
  options[selected].setAttribute("aria-selected", "false");
  selected = index;
  options[selected].setAttribute("aria-selected", "true");
  document.querySelector("#selection").textContent = options[selected].textContent;
  closeGroup();
  group.focus({ preventScroll: true });
  showGroup();
}

group.addEventListener("click", () => groups.hidden ? openGroup() : closeGroup());
group.addEventListener("keydown", event => {
  const { key } = event;
  if (key === "Tab") return closeGroup();
  if (key === "Escape") return closeGroup();
  if (event.ctrlKey || event.altKey || event.metaKey) return;
  if (key === "Enter" || key === " ") {
    event.preventDefault();
    return groups.hidden ? openGroup() : choose(active);
  }
  const moves = { ArrowDown: active + 1, ArrowUp: active - 1, Home: 0, End: options.length - 1 };
  const index = moves[key] ?? options.findIndex(option =>
    key.length === 1 && option.textContent.toLowerCase().startsWith(key.toLowerCase())
  );
  if (!(key in moves) && index < 0) return;
  event.preventDefault();
  if (groups.hidden) {
    openGroup();
    if (key.startsWith("Arrow")) return;
  }
  highlight(index);
});

options.forEach((option, index) => {
  option.addEventListener("pointerenter", () => highlight(index));
  option.addEventListener("click", () => choose(index));
});
document.addEventListener("pointerdown", event => {
  if (!event.target.closest(".picker")) closeGroup();
});

size.addEventListener("input", preview);
sample.addEventListener("input", preview);
window.addEventListener("resize", preview);
reset();
document.fonts.ready.then(preview);

fetch("characters.json")
  .then(response => response.json())
  .then(data => {
    characters = data;
    showGroup();
    preview();
  })
  .catch(() => {
    message.textContent = "The character map could not load. Please refresh the page.";
  });
