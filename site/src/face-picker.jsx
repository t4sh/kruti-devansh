import { Combobox as ComboboxPrimitive } from "@base-ui/react/combobox";
import { ArrowDown01Icon } from "@hugeicons/core-free-icons";
import { HugeiconsIcon } from "@hugeicons/react";
import { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";

// The shadcn Base UI Combobox composition with the Aceit Warm CSS tokens.
function FacePicker({ select }) {
  const label = select.labels[0].textContent;
  const [items] = useState(() => [...select.options].map((option) => ({
    id: option.value,
    label: option.label,
  })));
  const [value, setValue] = useState(() => items.find((item) => item.id === select.value));

  useEffect(() => {
    const sync = () => setValue(items.find((item) => item.id === select.value));
    select.addEventListener("change", sync);
    select.hidden = true;
    return () => {
      select.removeEventListener("change", sync);
      select.hidden = false;
    };
  }, [items, select]);

  function choose(item) {
    if (item && item.id !== select.value) {
      select.value = item.id;
      select.dispatchEvent(new Event("change"));
    }
  }

  return (
    <ComboboxPrimitive.Root items={items} value={value} onValueChange={choose}
      itemToStringLabel={(item) => item.label} itemToStringValue={(item) => item.id}>
      <ComboboxPrimitive.Label className="sr-only">{label}</ComboboxPrimitive.Label>
      <ComboboxPrimitive.Trigger className="face-trigger" data-slot="combobox-trigger">
        <ComboboxPrimitive.Value />
        <HugeiconsIcon icon={ArrowDown01Icon} size={20} strokeWidth={1.75}
          className="face-chevron" aria-hidden="true" focusable="false" />
      </ComboboxPrimitive.Trigger>
      <ComboboxPrimitive.Portal>
        <ComboboxPrimitive.Positioner className="face-positioner" align="start" sideOffset={6}>
          <ComboboxPrimitive.Popup className="face-popup" data-slot="combobox-content" aria-label={label}>
            <ComboboxPrimitive.Input className="face-search" placeholder="Search faces…" aria-label={`Search ${label.toLowerCase()}s`} />
            <ComboboxPrimitive.Empty className="face-empty">No matching faces.</ComboboxPrimitive.Empty>
            <ComboboxPrimitive.List className="face-options" data-slot="combobox-list">
              {(item) => (
                <ComboboxPrimitive.Item key={item.id} value={item} className="face-option" data-slot="combobox-item">
                  {item.label}
                  <ComboboxPrimitive.ItemIndicator className="face-check" aria-hidden="true">✓</ComboboxPrimitive.ItemIndicator>
                </ComboboxPrimitive.Item>
              )}
            </ComboboxPrimitive.List>
          </ComboboxPrimitive.Popup>
        </ComboboxPrimitive.Positioner>
      </ComboboxPrimitive.Portal>
    </ComboboxPrimitive.Root>
  );
}

for (const mount of document.querySelectorAll("[data-face-picker]")) {
  createRoot(mount).render(<FacePicker select={document.getElementById(mount.dataset.facePicker)} />);
}
