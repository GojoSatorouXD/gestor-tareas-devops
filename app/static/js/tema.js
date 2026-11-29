/* Aplica el tema guardado (claro/oscuro) ANTES de pintar la página para evitar
   un parpadeo. Sin preferencia guardada se usa la del sistema operativo (CSS). */
(function () {
  try {
    var tema = localStorage.getItem("tema");
    if (tema === "claro" || tema === "oscuro") {
      document.documentElement.setAttribute("data-tema", tema);
    }
  } catch (e) {
    /* localStorage puede no estar disponible (modo privado): se usa el del sistema. */
  }
})();
