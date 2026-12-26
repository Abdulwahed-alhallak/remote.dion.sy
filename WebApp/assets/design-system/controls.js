// Optional progressive controls. Native dialogs handle Escape, form dismissal and focus return.
(() => {
  function closePopovers(except, restore = true) {
    for (const popover of document.querySelectorAll(".dion-col-popover:not([hidden])")) {
      if (popover === except) continue;
      popover.hidden = true;
      const owner = document.querySelector(`[data-dion-columns][aria-controls="${popover.id}"]`);
      if (owner) {
        owner.setAttribute("aria-expanded", "false");
        if (restore) owner.focus();
      }
    }
  }

  document.addEventListener("click", (event) => {
    if (event.defaultPrevented || !(event.target instanceof Element)) return;
    const scope = event.target.closest("[data-dion]");

    const trigger = event.target.closest("button[data-dion-open]:enabled");
    if (trigger && scope) {
      const dialog = document.getElementById(trigger.dataset.dionOpen);
      if (dialog instanceof HTMLDialogElement && !dialog.open && dialog.closest("[data-dion]") === scope) {
        dialog.showModal();
      }
      return;
    }

    const colTrigger = event.target.closest("button[data-dion-columns]:enabled");
    if (colTrigger && scope) {
      const popover = document.getElementById(colTrigger.getAttribute("aria-controls") ?? "");
      if (popover instanceof HTMLElement && popover.closest("[data-dion]") === scope) {
        const opening = popover.hidden;
        closePopovers(opening ? popover : null, false);
        popover.hidden = !opening;
        colTrigger.setAttribute("aria-expanded", String(opening));
      }
      return;
    }

    const tab = event.target.closest('[data-dion-tabs] [role="tab"]');
    if (tab && scope) {
      const bar = tab.closest("[data-dion-tabs]");
      if (bar) {
        for (const item of bar.querySelectorAll('[role="tab"]')) {
          const active = item === tab;
          item.setAttribute("aria-selected", String(active));
          if (item instanceof HTMLElement) item.tabIndex = active ? 0 : -1;
        }
      }
      return;
    }

    if (!event.target.closest(".dion-col-popover")) closePopovers(null, false);
  });

  document.addEventListener("change", (event) => {
    if (!(event.target instanceof HTMLInputElement)) return;
    const box = event.target;
    const tableId = box.dataset.dionColumnTable;
    const index = Number(box.dataset.dionColumn);
    if (!tableId || !Number.isInteger(index)) return;
    const scope = box.closest("[data-dion]") ?? document;
    const group = [...scope.querySelectorAll(`input[data-dion-column-table="${tableId}"]`)].filter(
      (item) => item instanceof HTMLInputElement,
    );
    const checked = group.filter((item) => item.checked);
    if (!checked.length) {
      box.checked = true;
      return;
    }
    const lockLast = checked.length === 1;
    for (const item of group) item.disabled = lockLast && item.checked;
    const table = document.getElementById(tableId);
    if (!table) return;
    for (const row of table.rows) {
      const cell = row.cells[index];
      if (cell) cell.classList.toggle("dion-col-hidden", !box.checked);
    }
  });

  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") closePopovers(null, true);
    if (!(event.target instanceof Element)) return;
    const tab = event.target.closest('[data-dion-tabs] [role="tab"]');
    if (!tab || !["ArrowLeft", "ArrowRight", "Home", "End"].includes(event.key)) return;
    const bar = tab.closest("[data-dion-tabs]");
    if (!bar) return;
    const items = [...bar.querySelectorAll('[role="tab"]')];
    const rtl = getComputedStyle(bar).direction === "rtl";
    const step = event.key === "ArrowRight" ? (rtl ? -1 : 1) : event.key === "ArrowLeft" ? (rtl ? 1 : -1) : 0;
    const nextIndex =
      event.key === "Home" ? 0 : event.key === "End" ? items.length - 1 : (items.indexOf(tab) + step + items.length) % items.length;
    event.preventDefault();
    items[nextIndex].focus();
    items[nextIndex].click();
  });
})();
