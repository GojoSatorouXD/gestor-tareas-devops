/* Interacciones de la interfaz web (JavaScript propio, sin librerías).
 *
 * Todo es "mejora progresiva": sin JavaScript la app sigue funcionando
 * (los formularios se envían normal y el servidor valida y responde).
 *
 *  1. Tema claro/oscuro          4. Modal de confirmación al eliminar
 *  2. Menú lateral en móvil      5. Kanban: arrastrar tarjetas entre columnas
 *  3. Toasts (mensajes flash)    6. Formulario: validación y ayudas en vivo
 *                                7. Filtros: aplicar al cambiar un selector
 */
(function () {
  "use strict";

  function $(selector, raiz) { return (raiz || document).querySelector(selector); }
  function $$(selector, raiz) { return Array.prototype.slice.call((raiz || document).querySelectorAll(selector)); }

  /* 1. Tema ---------------------------------------------------------------- */
  function temaActual() {
    var elegido = document.documentElement.getAttribute("data-tema");
    if (elegido) return elegido;
    return window.matchMedia("(prefers-color-scheme: dark)").matches ? "oscuro" : "claro";
  }
  function pintarBotonTema() {
    var boton = $("#boton-tema");
    if (!boton) return;
    var oscuro = temaActual() === "oscuro";
    boton.setAttribute("aria-pressed", String(oscuro));
    boton.setAttribute("data-tip", oscuro ? "Modo claro" : "Modo oscuro");
    boton.setAttribute("aria-label", oscuro ? "Cambiar a modo claro" : "Cambiar a modo oscuro");
    $("#icono-sol", boton).style.display = oscuro ? "" : "none";
    $("#icono-luna", boton).style.display = oscuro ? "none" : "";
  }
  var botonTema = $("#boton-tema");
  if (botonTema) {
    botonTema.addEventListener("click", function () {
      var nuevo = temaActual() === "oscuro" ? "claro" : "oscuro";
      document.documentElement.setAttribute("data-tema", nuevo);
      try { localStorage.setItem("tema", nuevo); } catch (e) { /* sin almacenamiento */ }
      pintarBotonTema();
    });
    pintarBotonTema();
  }

  /* 2. Menú lateral en pantallas pequeñas --------------------------------- */
  var lateral = $("#lateral");
  var velo = $("#velo");
  var botonMenu = $("#boton-menu");
  function menu(abrir) {
    lateral.classList.toggle("abierta", abrir);
    velo.classList.toggle("visible", abrir);
    botonMenu.setAttribute("aria-expanded", String(abrir));
  }
  if (botonMenu && lateral && velo) {
    botonMenu.addEventListener("click", function () { menu(!lateral.classList.contains("abierta")); });
    velo.addEventListener("click", function () { menu(false); });
    document.addEventListener("keydown", function (e) { if (e.key === "Escape") menu(false); });
  }

  /* 3. Toasts: se cierran solos a los pocos segundos o con la X ----------- */
  function cerrarToast(toast) {
    if (!toast || toast.classList.contains("saliendo")) return;
    toast.classList.add("saliendo");
    setTimeout(function () { toast.remove(); }, 220);
  }
  $$(".toast").forEach(function (toast, i) {
    var cerrar = $(".toast-cerrar", toast);
    if (cerrar) cerrar.addEventListener("click", function () { cerrarToast(toast); });
    // Los errores se quedan más tiempo para que alcancen a leerse.
    var espera = toast.classList.contains("toast-error") ? 8000 : 5000;
    setTimeout(function () { cerrarToast(toast); }, espera + i * 400);
  });

  /* 4. Modal de confirmación antes de eliminar ---------------------------- */
  var modal = $("#modal-eliminar");
  var formularioPendiente = null;
  if (modal && typeof modal.showModal === "function") {
    $$("form.js-eliminar").forEach(function (form) {
      form.addEventListener("submit", function (evento) {
        evento.preventDefault();
        formularioPendiente = form;
        $("#modal-titulo-tarea").textContent = form.getAttribute("data-titulo") || "esta tarea";
        modal.showModal();
        $("#modal-cancelar").focus();
      });
    });
    $("#modal-cancelar").addEventListener("click", function () { modal.close(); });
    $("#modal-confirmar").addEventListener("click", function () {
      // form.submit() envía sin disparar otra vez el evento "submit" (no reabre el modal).
      if (formularioPendiente) formularioPendiente.submit();
    });
    modal.addEventListener("close", function () { formularioPendiente = null; });
    // Clic fuera del cuadro (en el fondo oscuro) = cancelar.
    modal.addEventListener("click", function (e) { if (e.target === modal) modal.close(); });
  }

  /* 5. Kanban: arrastrar una tarjeta a otra columna cambia su estado ------- */
  var arrastrada = null;
  $$(".tarjeta-kanban[draggable]").forEach(function (tarjeta) {
    tarjeta.addEventListener("dragstart", function (e) {
      arrastrada = tarjeta;
      tarjeta.classList.add("arrastrando");
      e.dataTransfer.effectAllowed = "move";
      e.dataTransfer.setData("text/plain", tarjeta.getAttribute("data-id"));
    });
    tarjeta.addEventListener("dragend", function () {
      tarjeta.classList.remove("arrastrando");
      arrastrada = null;
      $$(".columna.sobre").forEach(function (c) { c.classList.remove("sobre"); });
    });
  });
  $$(".columna[data-estado]").forEach(function (columna) {
    columna.addEventListener("dragover", function (e) {
      if (!arrastrada) return;
      e.preventDefault();
      columna.classList.add("sobre");
    });
    columna.addEventListener("dragleave", function (e) {
      if (!columna.contains(e.relatedTarget)) columna.classList.remove("sobre");
    });
    columna.addEventListener("drop", function (e) {
      e.preventDefault();
      columna.classList.remove("sobre");
      if (!arrastrada) return;
      var estado = columna.getAttribute("data-estado");
      if (estado === arrastrada.getAttribute("data-estado")) return;
      // Se envía un formulario normal (POST) al servidor, igual que los botones.
      var form = document.createElement("form");
      form.method = "post";
      form.action = arrastrada.getAttribute("data-url-estado");
      [["estado", estado], ["vista", "kanban"]].forEach(function (par) {
        var campo = document.createElement("input");
        campo.type = "hidden";
        campo.name = par[0];
        campo.value = par[1];
        form.appendChild(campo);
      });
      document.body.appendChild(form);
      form.submit();
    });
  });

  /* 6. Formulario de tarea ------------------------------------------------ */
  var formTarea = $("#form-tarea");
  if (formTarea) {
    var titulo = $("#titulo");
    var contador = $("#contador-titulo");
    var errorTitulo = $("#error-titulo");
    var maximo = parseInt(titulo.getAttribute("maxlength"), 10);

    var actualizarContador = function () {
      contador.textContent = titulo.value.length + " / " + maximo;
    };
    var validarTitulo = function () {
      var vacio = titulo.value.trim() === "";
      titulo.setAttribute("aria-invalid", String(vacio));
      errorTitulo.hidden = !vacio;
      if (vacio) $("span", errorTitulo).textContent = "El título es obligatorio.";
      return !vacio;
    };
    titulo.addEventListener("input", function () {
      actualizarContador();
      if (titulo.getAttribute("aria-invalid") === "true") validarTitulo();
    });
    titulo.addEventListener("blur", validarTitulo);
    actualizarContador();

    formTarea.addEventListener("submit", function (e) {
      if (!validarTitulo()) {
        e.preventDefault();
        titulo.focus();
      }
    });

    // Botones de categorías sugeridas: rellenan el campo con un clic.
    $$(".sugerencia").forEach(function (boton) {
      boton.addEventListener("click", function () {
        var campo = $("#categoria");
        campo.value = boton.getAttribute("data-valor");
        campo.focus();
      });
    });
  }

  /* 7. Filtros: al cambiar un selector se aplican sin pulsar "Filtrar" ---- */
  var formFiltros = $("#form-filtros");
  if (formFiltros) {
    $$("select, input[type=checkbox]", formFiltros).forEach(function (campo) {
      campo.addEventListener("change", function () { formFiltros.submit(); });
    });
  }
})();
