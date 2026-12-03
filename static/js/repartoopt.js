(function () {
    "use strict";

    var zona = document.querySelector("[data-dropzone]");
    if (zona) {
        var input = zona.querySelector('input[type="file"]');
        var texto = zona.querySelector("[data-dropzone-texto]");
        var archivo = zona.querySelector("[data-dropzone-archivo]");
        var quitar = document.querySelector("[data-dropzone-quitar]");
        var textoInicial = texto.textContent;

        var actualizar = function () {
            var f = input.files && input.files[0];
            if (f) {
                texto.textContent = "Archivo seleccionado (se validará al ejecutar):";
                archivo.textContent = f.name + " (" + Math.max(1, Math.round(f.size / 1024)) + " KB)";
                archivo.hidden = false;
                zona.classList.add("dropzone--con-archivo");
                zona.classList.remove("dropzone--error");
                input.removeAttribute("aria-invalid");
                if (quitar) quitar.hidden = false;
            } else {
                texto.textContent = textoInicial;
                archivo.hidden = true;
                zona.classList.remove("dropzone--con-archivo");
                if (quitar) quitar.hidden = true;
            }
        };

        input.addEventListener("change", actualizar);
        ["dragenter", "dragover"].forEach(function (ev) {
            zona.addEventListener(ev, function () { zona.classList.add("arrastrando"); });
        });
        ["dragleave", "drop"].forEach(function (ev) {
            zona.addEventListener(ev, function () { zona.classList.remove("arrastrando"); });
        });
        if (quitar) {
            quitar.addEventListener("click", function () {
                input.value = "";
                actualizar();
                input.focus();
            });
        }
        var form = input.form;
        if (form) form.addEventListener("reset", function () { setTimeout(actualizar, 0); });
    }

    var formConfig = document.getElementById("form-config");
    if (formConfig) {
        formConfig.addEventListener("submit", function () {
            var btn = formConfig.querySelector("[data-enviar]");
            var label = formConfig.querySelector("[data-enviar-texto]");
            var estado = formConfig.querySelector("[data-estado]");
            if (btn) {
                btn.classList.add("cargando");
                btn.setAttribute("aria-busy", "true");
                setTimeout(function () { btn.disabled = true; }, 0);
            }
            if (label) label.textContent = "Optimizando…";
            if (estado) estado.textContent = "Ejecutando el algoritmo genético. Puede tardar unos segundos.";
        });
        window.addEventListener("pageshow", function () {
            var btn = formConfig.querySelector("[data-enviar]");
            var label = formConfig.querySelector("[data-enviar-texto]");
            var estado = formConfig.querySelector("[data-estado]");
            if (btn) { btn.disabled = false; btn.classList.remove("cargando"); btn.removeAttribute("aria-busy"); }
            if (label) label.textContent = "Ejecutar optimización";
            if (estado) estado.textContent = "";
        });
    }

    var imprimir = document.querySelector("[data-imprimir]");
    if (imprimir) {
        imprimir.addEventListener("click", function () { window.print(); });
    }
    window.addEventListener("beforeprint", function () {
        document.querySelectorAll("details.individuo").forEach(function (d) { d.open = true; });
    });
})();
