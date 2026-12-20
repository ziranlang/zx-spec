// Preview images are rasterized from the very PDFs linked for print and download.
const dialog = document.querySelector<HTMLDialogElement>("#zx-print-dialog")!;
const editions = dialog.querySelector<HTMLSelectElement>("#zx-edition")!;
const preview = dialog.querySelector("img")!;
const link = dialog.querySelector<HTMLAnchorElement>(".zx-controls a")!;
const parts = dialog.querySelector<HTMLElement>("#zx-booklet-parts")!;
const [previous, following] =
  dialog.querySelectorAll<HTMLButtonElement>(".zx-preview button");
let index = 1;

function updatePreview() {
  const choice = dialog.querySelector<HTMLInputElement>("input:checked")!;
  const booklet = choice.value === "booklet";
  const edition = JSON.parse(editions.selectedOptions[0].dataset.edition!);
  const count = edition.pages[choice.value];
  parts.hidden = !booklet || edition.map.sheets === 1;
  link.href = `${edition.path}zx01-${choice.value}.pdf`;
  const files = ["cover", "fronts", "backs"];
  parts.querySelectorAll<HTMLAnchorElement>("a").forEach((item, i) => {
    if (parts.hidden) {
      item.removeAttribute("href");
    } else {
      item.href = `${edition.path}zx01-booklet-${files[i]}.pdf`;
    }
  });
  link.textContent = booklet ? "Save full PDF" : "Save PDF";
  preview.src = `${edition.previews}${choice.value}-${index}.jpg`;
  preview.alt = booklet ? `Printed side ${index}` : `Page ${index}`;
  dialog.querySelector("output")!.textContent = `${preview.alt} of ${count}`;
  dialog.querySelector("#zx-hint")!.textContent = booklet
    ? "Print at actual size on both sides. Flip on the short edge, stack the sheets and fold down the middle."
    : "One page per side. Choose " +
      (choice.value === "a5" ? "A5" : "A4") +
      " paper and portrait orientation.";
  if (booklet) {
    const map = edition.map;
    const inside = map.sheets - 1;
    for (const caption of parts.querySelectorAll("a:not(:first-child) small")) {
      caption.textContent = `${inside} inside ${inside === 1 ? "sheet" : "sheets"}`;
    }
    const side = index % 2 ? "Front" : "Back";
    const pages = map.sides[index - 1].map((page: number | null) => page ?? "blank");
    preview.alt = `${side} · Left ${pages[0]}, right ${pages[1]}`;
    dialog.querySelector("output")!.textContent =
      `Sheet ${Math.ceil(index / 2)} of ${map.sheets} · ${side}`;
    if (map.blanks) {
      dialog.querySelector("#zx-hint")!.textContent +=
        ` Keep ${map.blanks} blank ${map.blanks === 1 ? "page" : "pages"} for folding.`;
    }
  }
  previous.disabled = index === 1;
  following.disabled = index === count;
}

document.querySelector<HTMLButtonElement>("#zx-print")!.onclick = () => {
  const active = document.querySelector<HTMLElement>(
    '.zx-route [aria-selected="true"]'
  )!;
  const hash = location.hash.slice(1);
  const target = document.getElementById(hash);
  const section = target?.closest<HTMLElement>("[data-edition-key]");
  editions.value = section?.dataset.editionKey ?? active.id.slice(4);
  index = 1;
  updatePreview();
  dialog.showModal();
  dialog.querySelector<HTMLInputElement>("input:checked")!.focus();
};
dialog.onchange = () => {
  index = 1;
  updatePreview();
};
previous.onclick = () => {
  index--;
  updatePreview();
};
following.onclick = () => {
  index++;
  updatePreview();
};
dialog.querySelector<HTMLButtonElement>(".zx-controls button")!.onclick = () => {
  const frame = document.createElement("iframe");
  frame.title = "Print PDF";
  frame.className = "zx-print-frame";
  frame.onload = () => frame.contentWindow!.print();
  frame.src = link.href;
  document.querySelector(".zx-print-frame")?.remove();
  document.body.append(frame);
};
