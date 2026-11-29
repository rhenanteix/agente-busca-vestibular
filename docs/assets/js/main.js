(() => {
  "use strict";

  const root = document.documentElement;
  const body = document.body;
  const header = document.querySelector(".site-header");
  const navToggle = document.querySelector(".nav-toggle");
  const nav = document.querySelector("#nav-principal");
  const themeButtons = document.querySelectorAll(".theme-toggle");

  const safeStorage = {
    get(key) {
      try { return window.localStorage.getItem(key); } catch (_) { return null; }
    },
    set(key, value) {
      try { window.localStorage.setItem(key, value); } catch (_) { /* noop */ }
    }
  };

  const preferredTheme = safeStorage.get("rota-theme");
  if (preferredTheme === "light" || preferredTheme === "dark") {
    root.dataset.theme = preferredTheme;
  }

  const syncThemeLabel = () => {
    const isLight = root.dataset.theme === "light";
    themeButtons.forEach((button) => {
      button.setAttribute("aria-label", isLight ? "Ativar tema escuro" : "Ativar tema claro");
    });
  };

  themeButtons.forEach((button) => {
    button.addEventListener("click", () => {
      const next = root.dataset.theme === "light" ? "dark" : "light";
      root.dataset.theme = next;
      safeStorage.set("rota-theme", next);
      syncThemeLabel();
    });
  });
  syncThemeLabel();

  const closeNav = () => {
    if (!nav || !navToggle) return;
    nav.classList.remove("open");
    navToggle.setAttribute("aria-expanded", "false");
    navToggle.setAttribute("aria-label", "Abrir menu");
  };

  if (navToggle && nav) {
    navToggle.addEventListener("click", () => {
      const open = nav.classList.toggle("open");
      navToggle.setAttribute("aria-expanded", String(open));
      navToggle.setAttribute("aria-label", open ? "Fechar menu" : "Abrir menu");
    });
    nav.querySelectorAll("a").forEach((link) => link.addEventListener("click", closeNav));
    document.addEventListener("click", (event) => {
      if (!nav.classList.contains("open")) return;
      if (nav.contains(event.target) || navToggle.contains(event.target)) return;
      closeNav();
    });
    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape") closeNav();
    });
  }

  const updateHeader = () => {
    if (!header) return;
    header.classList.toggle("scrolled", window.scrollY > 8);
  };
  updateHeader();
  window.addEventListener("scroll", updateHeader, { passive: true });

  const tabLists = document.querySelectorAll("[data-tabs]");
  tabLists.forEach((rootTabs) => {
    const tabs = Array.from(rootTabs.querySelectorAll('[role="tab"]'));
    const panels = Array.from(rootTabs.querySelectorAll('[role="tabpanel"]'));

    const activate = (tab) => {
      tabs.forEach((item) => {
        const selected = item === tab;
        item.classList.toggle("active", selected);
        item.setAttribute("aria-selected", String(selected));
        item.tabIndex = selected ? 0 : -1;
      });
      panels.forEach((panel) => {
        const selected = panel.id === tab.getAttribute("aria-controls");
        panel.classList.toggle("active", selected);
        panel.hidden = !selected;
      });
    };

    tabs.forEach((tab, index) => {
      tab.addEventListener("click", () => activate(tab));
      tab.addEventListener("keydown", (event) => {
        if (!["ArrowLeft", "ArrowRight", "Home", "End"].includes(event.key)) return;
        event.preventDefault();
        let nextIndex = index;
        if (event.key === "ArrowRight") nextIndex = (index + 1) % tabs.length;
        if (event.key === "ArrowLeft") nextIndex = (index - 1 + tabs.length) % tabs.length;
        if (event.key === "Home") nextIndex = 0;
        if (event.key === "End") nextIndex = tabs.length - 1;
        activate(tabs[nextIndex]);
        tabs[nextIndex].focus();
      });
    });
  });

  const copyText = async (text) => {
    if (navigator.clipboard && window.isSecureContext) {
      await navigator.clipboard.writeText(text);
      return;
    }
    const area = document.createElement("textarea");
    area.value = text;
    area.setAttribute("readonly", "");
    area.style.position = "fixed";
    area.style.opacity = "0";
    body.appendChild(area);
    area.select();
    document.execCommand("copy");
    area.remove();
  };

  document.querySelectorAll("[data-copy-target]").forEach((button) => {
    button.addEventListener("click", async () => {
      const target = document.getElementById(button.dataset.copyTarget);
      if (!target) return;
      const original = button.innerHTML;
      try {
        await copyText(target.textContent || "");
        button.textContent = "Copiado";
        window.setTimeout(() => { button.innerHTML = original; }, 1600);
      } catch (_) {
        button.textContent = "Falhou";
        window.setTimeout(() => { button.innerHTML = original; }, 1600);
      }
    });
  });

  const numberFormat = new Intl.NumberFormat("pt-BR");
  const metricNodes = document.querySelectorAll("[data-metric]");
  const snapshotNodes = document.querySelectorAll("[data-snapshot]");
  const statusNode = document.getElementById("snapshot-status");

  const formatValue = (value) => {
    if (value === null || value === undefined || value === "") return "Não disponível";
    if (typeof value === "number") return numberFormat.format(value);
    return String(value);
  };

  const formatDate = (value) => {
    if (!value) return "Não disponível";
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return String(value);
    return new Intl.DateTimeFormat("pt-BR", {
      day: "2-digit", month: "2-digit", year: "numeric",
      hour: "2-digit", minute: "2-digit"
    }).format(date);
  };

  const setStatus = (message, isError = false) => {
    if (!statusNode) return;
    statusNode.textContent = message;
    statusNode.classList.toggle("error", isError);
  };

  const applyQuality = (quality) => {
    const metrics = quality.metrics || {};
    const verification = quality.verification || {};
    metricNodes.forEach((node) => {
      const key = node.dataset.metric;
      const value = key === "human_verified" ? verification.human_verified : metrics[key];
      node.textContent = formatValue(value);
    });
    snapshotNodes.forEach((node) => {
      const key = node.dataset.snapshot;
      const value = key === "ultima_coleta_bem_sucedida"
        ? (quality.freshness && quality.freshness.last_collection) || metrics[key]
        : metrics[key];
      node.textContent = key === "generated_at" ? formatDate(quality.generated_at) : formatDate(value);
    });
    const source = quality.source || "snapshot público";
    const generated = quality.generated_at ? formatDate(quality.generated_at) : "data não informada";
    setStatus(`Fonte: ${source} · gerado em ${generated}`);
  };

  const loadQuality = async () => {
    const candidates = ["data/quality.json", "../docs/data/quality.json", "docs/data/quality.json"];
    for (const path of candidates) {
      try {
        const response = await fetch(path, { cache: "no-store" });
        if (!response.ok) continue;
        const quality = await response.json();
        if (!quality || !quality.metrics) continue;
        applyQuality(quality);
        return;
      } catch (_) {
        // try next candidate
      }
    }
    metricNodes.forEach((node) => { node.textContent = "Não disponível"; });
    snapshotNodes.forEach((node) => { node.textContent = "Não disponível"; });
    setStatus("Indicadores indisponíveis. O snapshot público não pôde ser carregado.", true);
  };
  loadQuality();

  const yearNode = document.getElementById("ano");
  if (yearNode) yearNode.textContent = String(new Date().getFullYear());

  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (!reduceMotion && "IntersectionObserver" in window) {
    const revealTargets = document.querySelectorAll(".section-head, .module, .coverage-card, .metric, .doc-card, .timeline li, .community-inner");
    revealTargets.forEach((element) => element.classList.add("reveal"));
    const observer = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;
        entry.target.classList.add("visible");
        observer.unobserve(entry.target);
      });
    }, { rootMargin: "0px 0px -8% 0px", threshold: 0.08 });
    revealTargets.forEach((element) => observer.observe(element));
  }
})();