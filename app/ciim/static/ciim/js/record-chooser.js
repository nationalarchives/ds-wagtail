const DEBOUNCE_MS = 300;
const MIN_TERM_LENGTH = 2;

const createElement = (tag, className) => {
  const element = document.createElement(tag);
  element.className = className;
  return element;
};

let instanceCount = 0;

const describe = (record) => `${record.reference_number} – ${record.title}`;

class RecordChooser {
  constructor(input) {
    this.input = input;
    this.url = input.dataset.searchUrl;
    this.timer = null;
    this.items = [];
    this.activeIndex = -1;
    instanceCount += 1;
    this.buildElements(`record-chooser-${instanceCount}`);

    this.bindEvents();
    this.showSelected();
  }

  bindEvents() {
    const { input } = this;
    input.addEventListener("input", () => this.onInput());
    input.addEventListener("keydown", (event) => this.onKeydown(event));
    input.addEventListener("blur", () => {
      this.close();
      this.showSelected();
    });
  }

  buildElements(id) {
    this.selected = createElement("p", "record-chooser__selected");
    this.status = createElement("p", "record-chooser__status");
    this.status.setAttribute("role", "status");
    this.list = createElement("ul", "record-chooser__results");
    this.list.setAttribute("role", "listbox");
    this.list.id = `${id}-list`;
    this.list.hidden = true;
    this.setComboboxAttributes();
    this.input.after(this.selected, this.status, this.list);
  }

  setComboboxAttributes() {
    this.input.setAttribute("role", "combobox");
    this.input.setAttribute("aria-autocomplete", "list");
    this.input.setAttribute("aria-expanded", "false");
    this.input.setAttribute("aria-controls", this.list.id);
  }

  async search(term) {
    const response = await fetch(`${this.url}?q=${encodeURIComponent(term)}`, {
      credentials: "same-origin",
    });
    if (!response.ok) {
      throw new Error("Search failed");
    }
    const data = await response.json();
    return data.results;
  }

  async showSelected() {
    const value = this.input.value.trim();
    this.selected.textContent = "";
    if (!value) {
      return;
    }
    try {
      const results = await this.search(value);
      const match = results.find(
        (record) => record.iaid.toUpperCase() === value.toUpperCase(),
      );
      this.selected.textContent = match
        ? `Selected: ${describe(match)}`
        : "This value is not a known record. Search and select a record.";
    } catch {
      this.selected.textContent = "";
    }
  }

  choose(record) {
    this.input.value = record.iaid;
    this.input.dispatchEvent(new Event("change", { bubbles: true }));
    this.close();
    this.status.textContent = "";
    this.selected.textContent = `Selected: ${describe(record)}`;
  }

  close() {
    this.list.hidden = true;
    this.input.setAttribute("aria-expanded", "false");
    this.input.removeAttribute("aria-activedescendant");
    this.activeIndex = -1;
  }

  render(results) {
    this.list.textContent = "";
    this.close();
    this.items = results.map((record, index) =>
      this.buildItem(record, `${this.list.id}-option-${index}`),
    );
    this.list.append(...this.items);
    if (!results.length) {
      this.status.textContent = "No records found.";
      return;
    }
    this.list.hidden = false;
    this.input.setAttribute("aria-expanded", "true");
    this.status.textContent = `${results.length} records found. Use the up and down arrow keys to review and Enter to select.`;
  }

  setActive(index) {
    const count = this.items.length;
    this.activeIndex = (index + count) % count;
    this.items.forEach((item, position) => {
      item.setAttribute("aria-selected", String(position === this.activeIndex));
    });
    const active = this.items[this.activeIndex];
    this.input.setAttribute("aria-activedescendant", active.id);
    active.scrollIntoView({ block: "nearest" });
  }

  onKeydown(event) {
    const open = !this.list.hidden && this.items.length > 0;
    if (event.key === "Escape" && open) {
      event.preventDefault();
      this.close();
    } else if (event.key === "ArrowDown" && open) {
      event.preventDefault();
      this.setActive(this.activeIndex + 1);
    } else if (event.key === "ArrowUp" && open) {
      event.preventDefault();
      this.setActive(this.activeIndex < 0 ? -1 : this.activeIndex - 1);
    } else if (event.key === "Enter" && open && this.activeIndex >= 0) {
      event.preventDefault();
      this.items[this.activeIndex].click();
    }
  }

  buildItem(record, id) {
    const item = document.createElement("li");
    item.id = id;
    item.setAttribute("role", "option");
    item.setAttribute("aria-selected", "false");
    const reference = createElement("span", "record-chooser__ref");
    reference.textContent = record.reference_number;
    item.append(reference, ` – ${record.title} (${record.iaid})`);
    item.addEventListener("mousedown", (event) => event.preventDefault());
    item.addEventListener("click", () => this.choose(record));
    return item;
  }

  onInput() {
    clearTimeout(this.timer);
    this.timer = setTimeout(() => this.runSearch(), DEBOUNCE_MS);
  }

  async runSearch() {
    const term = this.input.value.trim();
    if (term.length < MIN_TERM_LENGTH) {
      this.render([]);
      this.status.textContent = "";
      return;
    }
    this.status.textContent = "Searching…";
    try {
      this.render(await this.search(term));
    } catch {
      this.render([]);
      this.status.textContent = "Record search is currently unavailable.";
    }
  }
}

const initAll = () => {
  for (const input of document.querySelectorAll(
    "input[data-record-chooser]:not([data-record-chooser-ready])",
  )) {
    input.dataset.recordChooserReady = "true";
    new RecordChooser(input);
  }
};

document.addEventListener("DOMContentLoaded", () => {
  initAll();
  new MutationObserver(initAll).observe(document.body, {
    childList: true,
    subtree: true,
  });
});
