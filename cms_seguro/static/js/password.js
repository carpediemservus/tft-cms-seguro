// Muestra u oculta la contraseña (ASVS V2.1.12) e indica su fortaleza aproximada (ASVS V2.1.8).
// Archivo propio servido desde el mismo origen: compatible con la CSP script-src 'self'.
document.addEventListener("DOMContentLoaded", function () {
  document.querySelectorAll('input[type="password"]').forEach(function (input) {
    var toggle = document.createElement("button");
    toggle.type = "button";
    toggle.className = "pw-toggle";
    toggle.textContent = "Mostrar";
    toggle.addEventListener("click", function () {
      var hidden = input.type === "password";
      input.type = hidden ? "text" : "password";
      toggle.textContent = hidden ? "Ocultar" : "Mostrar";
    });
    input.insertAdjacentElement("afterend", toggle);
    if (/new_password1|password1/.test(input.name)) {
      var meter = document.createElement("span");
      meter.className = "pw-meter";
      toggle.insertAdjacentElement("afterend", meter);
      input.addEventListener("input", function () {
        var v = input.value, score = 0;
        if (v.length >= 12) score++;
        if (v.length >= 16) score++;
        if (/[a-z]/.test(v) && /[A-Z]/.test(v)) score++;
        if (/\d/.test(v) || /[^\w]/.test(v)) score++;
        meter.textContent = ["Muy débil", "Débil", "Aceptable", "Buena", "Fuerte"][score];
      });
    }
  });
});
