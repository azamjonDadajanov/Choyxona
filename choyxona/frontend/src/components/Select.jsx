import { Children, useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import { Check, ChevronDown } from 'lucide-react';

function readOptions(children) {
  const options = [];
  Children.toArray(children).forEach((child) => {
    if (!child || !child.props) return;
    if (child.type === 'option') {
      options.push({
        value: String(child.props.value ?? ''),
        label: child.props.children,
        disabled: Boolean(child.props.disabled),
      });
    } else if (child.type === 'optgroup' || Array.isArray(child.props.children)) {
      options.push(...readOptions(child.props.children));
    }
  });
  return options;
}

/**
 * Accessible custom select. Works inside modals and iframes where native
 * dropdowns can be clipped or misplaced. Drop in place of <Select>:
 * value/onChange/children (<option> elements) follow the native API.
 */
export default function Select({
  value,
  onChange,
  children,
  className = 'input',
  id,
  disabled = false,
  'aria-label': ariaLabel,
  ...rest
}) {
  const [open, setOpen] = useState(false);
  const [activeIndex, setActiveIndex] = useState(-1);
  const [position, setPosition] = useState(null);
  const buttonRef = useRef(null);
  const listRef = useRef(null);

  const options = useMemo(() => readOptions(children), [children]);
  const currentValue = value === undefined || value === null ? '' : String(value);
  const selectedIndex = options.findIndex((option) => option.value === currentValue);
  const selected = selectedIndex >= 0 ? options[selectedIndex] : null;

  const place = useCallback(() => {
    const button = buttonRef.current;
    if (!button) return;
    const rect = button.getBoundingClientRect();
    const spaceBelow = window.innerHeight - rect.bottom - 8;
    const spaceAbove = rect.top - 8;
    const openUp = spaceBelow < 200 && spaceAbove > spaceBelow;
    setPosition({
      left: rect.left,
      width: rect.width,
      ...(openUp
        ? { bottom: window.innerHeight - rect.top + 4, maxHeight: Math.max(120, spaceAbove) }
        : { top: rect.bottom + 4, maxHeight: Math.max(120, Math.min(288, spaceBelow)) }),
    });
  }, []);

  const close = useCallback(() => {
    setOpen(false);
    setActiveIndex(-1);
  }, []);

  useEffect(() => {
    if (!open) return undefined;
    place();
    const onPointerDown = (event) => {
      const target = event.target;
      if (buttonRef.current?.contains(target) || listRef.current?.contains(target)) return;
      close();
    };
    const onScroll = (event) => {
      if (listRef.current?.contains(event.target)) return;
      place();
    };
    document.addEventListener('pointerdown', onPointerDown, true);
    window.addEventListener('scroll', onScroll, true);
    window.addEventListener('resize', close);
    return () => {
      document.removeEventListener('pointerdown', onPointerDown, true);
      window.removeEventListener('scroll', onScroll, true);
      window.removeEventListener('resize', close);
    };
  }, [open, place, close]);

  useEffect(() => {
    if (!open || activeIndex < 0) return;
    const node = listRef.current?.querySelectorAll('[role="option"]')[activeIndex];
    node?.scrollIntoView({ block: 'nearest' });
  }, [open, activeIndex]);

  const selectOption = (option) => {
    if (!option || option.disabled) return;
    if (option.value !== currentValue) onChange?.({ target: { value: option.value } });
    close();
    buttonRef.current?.focus();
  };

  const openList = () => {
    if (disabled) return;
    setActiveIndex(selectedIndex >= 0 ? selectedIndex : options.findIndex((option) => !option.disabled));
    setOpen(true);
  };

  const onKeyDown = (event) => {
    if (disabled) return;
    if (!open) {
      if (['Enter', ' ', 'ArrowDown', 'ArrowUp'].includes(event.key)) {
        event.preventDefault();
        openList();
      }
      return;
    }
    if (event.key === 'Escape') {
      event.preventDefault();
      event.stopPropagation();
      close();
      buttonRef.current?.focus();
    } else if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
      event.preventDefault();
      const step = event.key === 'ArrowDown' ? 1 : -1;
      let next = activeIndex;
      for (let i = 0; i < options.length; i += 1) {
        next = (next + step + options.length) % options.length;
        if (!options[next].disabled) break;
      }
      setActiveIndex(next);
    } else if (event.key === 'Home') {
      event.preventDefault();
      setActiveIndex(options.findIndex((option) => !option.disabled));
    } else if (event.key === 'End') {
      event.preventDefault();
      const reversed = [...options].reverse();
      const found = reversed.find((option) => !option.disabled);
      setActiveIndex(found ? options.indexOf(found) : -1);
    } else if (event.key === 'Enter' || event.key === ' ') {
      event.preventDefault();
      selectOption(options[activeIndex]);
    } else if (event.key === 'Tab') {
      close();
    }
  };

  return (
    <>
      <button
        type="button"
        ref={buttonRef}
        id={id}
        disabled={disabled}
        aria-label={ariaLabel}
        aria-haspopup="listbox"
        aria-expanded={open}
        onClick={() => (open ? close() : openList())}
        onKeyDown={onKeyDown}
        className={`${className} flex cursor-pointer items-center justify-between gap-2 text-left disabled:cursor-not-allowed`}
        {...rest}
      >
        <span className={`min-w-0 flex-1 truncate ${selected ? '' : 'text-stone-400 dark:text-stone-500'}`}>
          {selected ? selected.label : ' '}
        </span>
        <ChevronDown
          className={`h-4 w-4 shrink-0 text-stone-400 transition-transform ${open ? 'rotate-180' : ''}`}
          aria-hidden="true"
        />
      </button>
      {open &&
        position &&
        createPortal(
          <ul
            ref={listRef}
            role="listbox"
            aria-labelledby={id}
            style={{ position: 'fixed', zIndex: 100, maxHeight: position.maxHeight, ...position }}
            className="overflow-y-auto rounded-xl border border-stone-200 bg-white p-1.5 text-sm text-stone-900 shadow-soft dark:border-white/10 dark:bg-stone-900 dark:text-stone-100"
          >
            {options.map((option, index) => {
              const isSelected = option.value === currentValue;
              const isActive = index === activeIndex;
              return (
                <li
                  key={`${option.value}-${index}`}
                  role="option"
                  aria-selected={isSelected}
                  aria-disabled={option.disabled || undefined}
                  onMouseDown={(event) => {
                    event.preventDefault();
                    selectOption(option);
                  }}
                  onMouseEnter={() => !option.disabled && setActiveIndex(index)}
                  className={`flex cursor-pointer items-center justify-between gap-2 rounded-lg px-3 py-2 ${
                    option.disabled ? 'cursor-not-allowed opacity-40' : ''
                  } ${isActive ? 'bg-accent-50 dark:bg-white/10' : ''} ${
                    isSelected ? 'font-semibold text-accent-800 dark:text-accent-300' : ''
                  }`}
                >
                  <span className="min-w-0 truncate">{option.label}</span>
                  {isSelected && <Check className="h-4 w-4 shrink-0" aria-hidden="true" />}
                </li>
              );
            })}
          </ul>,
          document.body,
        )}
    </>
  );
}
