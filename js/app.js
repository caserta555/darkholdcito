(async function () {
  const sidebarEl = document.getElementById("sidebar");
  const toggleMenuBtn = document.getElementById("toggle-menu");
  const menuEl = document.getElementById("menu-guias");
  const contenidoEl = document.getElementById("contenido");
  const STORAGE_KEY = "darkholdcito_ultima_guia";

  const tooltipEl = document.createElement("div");
  tooltipEl.className = "tooltip-flotante";
  tooltipEl.setAttribute("role", "tooltip");
  document.body.appendChild(tooltipEl);

  if (toggleMenuBtn && sidebarEl) {
    toggleMenuBtn.addEventListener("click", () => {
      const abierto = sidebarEl.classList.toggle("abierto");
      toggleMenuBtn.setAttribute("aria-expanded", String(abierto));
    });
  }

  function mostrarError(mensaje) {
    contenidoEl.innerHTML = `<div class="error">${mensaje}</div>`;
  }

  function setTooltipTexto(texto) {
        const normalizado = texto.replace(/&#10;/g, "\n");
        tooltipEl.textContent = normalizado;
      }

  function posicionarTooltip(x, y) {
    const margen = 12;
    const rect = tooltipEl.getBoundingClientRect();
    let left = x - rect.width / 2;
    let top = y - rect.height - 10;

    if (left < margen) left = margen;
    if (left + rect.width > window.innerWidth - margen) {
      left = window.innerWidth - rect.width - margen;
    }
    if (top < margen) {
      top = y + 18;
    }

    tooltipEl.style.left = `${left}px`;
    tooltipEl.style.top = `${top}px`;
  }

  function inicializarTooltips(contenedor) {
    const celdas = contenedor.querySelectorAll(".matriz-anual td[data-tooltip]");

    celdas.forEach((celda) => {
      const texto = celda.dataset.tooltip;
      if (!texto) return;

      celda.addEventListener("mouseenter", (e) => {
        tooltipEl.textContent = texto;
        tooltipEl.classList.add("visible");
        posicionarTooltip(e.clientX, e.clientY);
      });

      celda.addEventListener("mousemove", (e) => {
        posicionarTooltip(e.clientX, e.clientY);
      });

      celda.addEventListener("mouseleave", () => {
        tooltipEl.classList.remove("visible");
      });

      celda.addEventListener("focus", () => {
        const rect = celda.getBoundingClientRect();
        tooltipEl.textContent = texto;
        tooltipEl.classList.add("visible");
        posicionarTooltip(rect.left + rect.width / 2, rect.top);
      });

      celda.addEventListener("blur", () => {
        tooltipEl.classList.remove("visible");
      });
    });
  }

  function inicializarSinopsis(contenedor) {
    const paneles = Array.from(contenedor.querySelectorAll(".comic-sinopsis"));
    const botonesSpoiler = Array.from(contenedor.querySelectorAll(".btn-spoiler"));
    const btnGlobal = contenedor.querySelector("#toggle-todas-sinopsis");

    function actualizarTextoGlobal() {
      if (!btnGlobal || paneles.length === 0) return;
      const todasVisibles = paneles.every((p) => !p.hidden);
      btnGlobal.dataset.estado = todasVisibles ? "abiertas" : "cerradas";
      btnGlobal.textContent = todasVisibles
        ? "Ocultar todas las sinopsis"
        : "Descubrir todas las sinopsis";
    }

    botonesSpoiler.forEach((btn) => {
      const targetId = btn.dataset.target;
      const panel = targetId ? contenedor.querySelector(`#${targetId}`) : null;
      if (!panel) return;

      btn.addEventListener("click", () => {
        const estaAbierta = !panel.hidden;
        panel.hidden = estaAbierta;
        btn.setAttribute("aria-expanded", String(!estaAbierta));
        btn.textContent = estaAbierta ? "Ver sinopsis" : "Ocultar sinopsis";
        actualizarTextoGlobal();
      });
    });

    if (btnGlobal) {
      btnGlobal.addEventListener("click", () => {
        const abrirTodas = btnGlobal.dataset.estado !== "abiertas";
        paneles.forEach((panel) => {
          panel.hidden = !abrirTodas;
        });
        botonesSpoiler.forEach((btn) => {
          btn.setAttribute("aria-expanded", String(abrirTodas));
          btn.textContent = abrirTodas ? "Ocultar sinopsis" : "Ver sinopsis";
        });
        actualizarTextoGlobal();
      });
      actualizarTextoGlobal();
    }
  }

  async function cargarGuia(guia) {
    tooltipEl.classList.remove("visible");

    document.querySelectorAll(".guia-btn").forEach((btn) => {
      const esActiva = btn.dataset.id === guia.id;
      btn.classList.toggle("activa", esActiva);
      if (esActiva) {
        const detailsPadre = btn.closest("details");
        if (detailsPadre) {
          document.querySelectorAll(".menu-seccion").forEach((d) => {
            if (d !== detailsPadre) d.open = false;
          });
          detailsPadre.open = true;
        }
      }
    });

    if (sidebarEl && toggleMenuBtn) {
      sidebarEl.classList.remove("abierto");
      toggleMenuBtn.setAttribute("aria-expanded", "false");
    }

    contenidoEl.innerHTML = `<p>Cargando <strong>${guia.titulo}</strong>...</p>`;

    try {
      const res = await fetch(guia.archivo, { cache: "no-store" });
      if (!res.ok) {
        throw new Error(`HTTP ${res.status} al leer ${guia.archivo}`);
      }
      const mdTexto = await res.text();

      if (typeof marked === "undefined") {
        mostrarError("No se ha podido cargar la librería <code>marked</code>.");
        return;
      }

      contenidoEl.innerHTML = marked.parse(mdTexto);
      inicializarSinopsis(contenidoEl);
      inicializarTooltips(contenidoEl);
      document.title = `El Darkholdcito · ${guia.titulo}`;
      localStorage.setItem(STORAGE_KEY, guia.id);
      window.scrollTo({ top: 0, behavior: "smooth" });
    } catch (err) {
      mostrarError(`Error cargando <strong>${guia.titulo}</strong>: ${err.message}`);
    }
  }

  try {
    const res = await fetch("md/guias.json", { cache: "no-store" });
    if (!res.ok) {
      throw new Error(`HTTP ${res.status} al leer md/guias.json`);
    }
    const secciones = await res.json();

    if (!Array.isArray(secciones) || secciones.length === 0) {
      menuEl.innerHTML = "<p>No hay secciones configuradas.</p>";
      return;
    }

    const todasLasGuias = [];
    menuEl.innerHTML = "";

    secciones.forEach((sec) => {
      if (!Array.isArray(sec.items) || sec.items.length === 0) return;

      const grupoEl = document.createElement("details");
      grupoEl.className = "menu-seccion";

      const summaryEl = document.createElement("summary");
      summaryEl.className = "menu-seccion-titulo";

      const labelEl = document.createElement("span");
      labelEl.className = "seccion-label";

      if (sec.icono) {
        const img = document.createElement("img");
        img.src = sec.icono;
        img.alt = "";
        img.className = "seccion-icono";
        img.onerror = () => { img.style.display = "none"; };
        labelEl.appendChild(img);
      }

      const textoEl = document.createElement("span");
      textoEl.textContent = sec.seccion || "General";
      labelEl.appendChild(textoEl);
      summaryEl.appendChild(labelEl);
      grupoEl.appendChild(summaryEl);

      summaryEl.addEventListener("click", () => {
        if (!grupoEl.open) {
          document.querySelectorAll(".menu-seccion").forEach((d) => {
            if (d !== grupoEl) d.open = false;
          });
        }
      });

      const listaBtns = document.createElement("div");
      listaBtns.className = "menu-seccion-items";

      sec.items.forEach((guia) => {
        todasLasGuias.push(guia);

        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "guia-btn";
        btn.dataset.id = guia.id;
        btn.textContent = guia.titulo;
        btn.addEventListener("click", () => cargarGuia(guia));
        listaBtns.appendChild(btn);
      });

      grupoEl.appendChild(listaBtns);
      menuEl.appendChild(grupoEl);
    });

    if (todasLasGuias.length === 0) {
      menuEl.innerHTML = "<p>No hay guías disponibles todavía.</p>";
      return;
    }

    const ultimaId = localStorage.getItem(STORAGE_KEY);
    const inicial = todasLasGuias.find((g) => g.id === ultimaId) || todasLasGuias[0];
    await cargarGuia(inicial);
  } catch (err) {
    menuEl.innerHTML = "<p>Error al cargar el menú.</p>";
    mostrarError(`No se pudo inicializar el catálogo: ${err.message}`);
  }
})();