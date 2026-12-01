const API_STATS = "/api/estadistica";
const API_IMAGES = "/api/imagenes";

const translations = {
    es: {
        brand: "MamaCare Puebla",
        subtitle: "Sistema inteligente de análisis",
        tag: "TECNOLOGÍA E INTELIGENCIA ARTIFICIAL",
        welcome: "Sistema de Predicción de Cáncer de Mama para Puebla",
        description: "Plataforma para el análisis de indicadores estadísticos y la clasificación experimental de imágenes histopatológicas mediante inteligencia artificial.",
        explore: "Explorar plataforma",
        viewStats: "Ver análisis estadístico",
        awareness: "Prevención, investigación y tecnología",
        overview: "PANEL GENERAL",
        overviewTitle: "Estado del sistema",
        statistics: "API Estadística",
        images: "API de Imágenes",
        database: "Base de datos",
        checking: "Comprobando conexión...",
        viewApi: "Consultar API",
        databaseText: "PostgreSQL integrado en el servidor",
        analysis: "ANÁLISIS",
        analysisTitle: "Clasificación de imágenes",
        analysisDescription: "Selecciona una imagen histopatológica JPG o PNG para analizarla mediante el modelo de inteligencia artificial CNN.",
        uploadTitle: "Cargar imagen",
        uploadDescription: "Selecciona una imagen desde tu dispositivo.",
        validate: "Analizar imagen",
        notice: "Importante: los resultados son experimentales y no constituyen un diagnóstico médico. No sustituyen la valoración de un profesional de salud.",
        about: "ACERCA DEL PROYECTO",
        aboutTitle: "Tecnología al servicio de la investigación",
        aboutText: "Este proyecto integra procesamiento de datos, análisis estadístico, almacenamiento en PostgreSQL y un modelo de aprendizaje profundo para la clasificación experimental de imágenes histopatológicas.",
        footer: "Proyecto académico de investigación",
        online: "Servicio conectado correctamente",
        offline: "No se pudo conectar con el servicio",
        selectImage: "Primero selecciona una imagen.",
        uploading: "Analizando imagen con inteligencia artificial...",
        invalid: "No fue posible analizar la imagen.",
        filename: "Nombre",
        benign: "Benigno",
        malignant: "Maligno",
        malignancy: "Probabilidad estimada de malignidad",
        benignity: "Probabilidad estimada de benignidad",
        resultTitle: "Resultado experimental de la CNN",
        model: "Modelo utilizado",
        disclaimer: "Este resultado es experimental y no constituye un diagnóstico médico.",
        imageTooLarge: "La imagen no debe superar los 10 MB.",
        invalidType: "Selecciona una imagen JPG o PNG."
    },

    en: {
        brand: "MamaCare Puebla",
        subtitle: "Intelligent analysis system",
        tag: "TECHNOLOGY AND ARTIFICIAL INTELLIGENCE",
        welcome: "Breast Cancer Prediction System for Puebla",
        description: "Platform for statistical indicator analysis and experimental classification of histopathological images using artificial intelligence.",
        explore: "Explore platform",
        viewStats: "View statistical analysis",
        awareness: "Prevention, research and technology",
        overview: "GENERAL DASHBOARD",
        overviewTitle: "System status",
        statistics: "Statistics API",
        images: "Image API",
        database: "Database",
        checking: "Checking connection...",
        viewApi: "View API",
        databaseText: "PostgreSQL integrated into the server",
        analysis: "ANALYSIS",
        analysisTitle: "Image classification",
        analysisDescription: "Select a JPG or PNG histopathological image for experimental analysis using the CNN artificial intelligence model.",
        uploadTitle: "Upload image",
        uploadDescription: "Select an image from your device.",
        validate: "Analyze image",
        notice: "Important: results are experimental and do not constitute a medical diagnosis. They do not replace professional medical assessment.",
        about: "ABOUT THE PROJECT",
        aboutTitle: "Technology in the service of research",
        aboutText: "This project integrates data processing, statistical analysis, PostgreSQL storage and a deep learning model for experimental classification of histopathological images.",
        footer: "Academic research project",
        online: "Service connected successfully",
        offline: "Could not connect to the service",
        selectImage: "Please select an image first.",
        uploading: "Analyzing image with artificial intelligence...",
        invalid: "Image analysis failed.",
        filename: "Name",
        benign: "Benign",
        malignant: "Malignant",
        malignancy: "Estimated malignancy probability",
        benignity: "Estimated benignity probability",
        resultTitle: "Experimental CNN result",
        model: "Model used",
        disclaimer: "This result is experimental and does not constitute a medical diagnosis.",
        imageTooLarge: "The image must not exceed 10 MB.",
        invalidType: "Select a JPG or PNG image."
    }
};

let currentLanguage = "es";

function setLanguage(language) {
    currentLanguage = translations[language] ? language : "es";

    document.documentElement.lang = currentLanguage;

    document.querySelectorAll("[data-i18n]").forEach(element => {
        const key = element.dataset.i18n;

        if (translations[currentLanguage][key]) {
            element.textContent = translations[currentLanguage][key];
        }
    });

    document.getElementById("language").value = currentLanguage;
}

document.getElementById("language").addEventListener("change", event => {
    setLanguage(event.target.value);
});

async function checkService(url, elementId) {
    const element = document.getElementById(elementId);

    try {
        const response = await fetch(url + "/health");

        if (!response.ok) {
            throw new Error("Connection failed");
        }

        element.textContent = translations[currentLanguage].online;
        element.className = "service-online";

    } catch {
        element.textContent = translations[currentLanguage].offline;
        element.className = "service-offline";
    }
}

async function checkConnections() {
    await Promise.all([
        checkService(API_STATS, "stats-status"),
        checkService(API_IMAGES, "images-status")
    ]);
}

// Vista previa de la imagen seleccionada
const imageInput = document.getElementById("imageInput");
const uploadBox = document.querySelector(".upload-box");

const preview = document.createElement("img");

preview.id = "image-preview";
preview.alt = "Vista previa de imagen histopatológica";
preview.style.cssText = `
    display: none;
    max-width: 100%;
    max-height: 300px;
    object-fit: contain;
    margin: 20px auto;
    border-radius: 12px;
    border: 1px solid #f2d6e4;
`;

uploadBox.insertBefore(
    preview,
    document.getElementById("uploadButton")
);

let previewURL = null;

imageInput.addEventListener("change", () => {
    const file = imageInput.files[0];
    const result = document.getElementById("image-result");

    result.textContent = "";
    result.className = "result";

    if (previewURL) {
        URL.revokeObjectURL(previewURL);
        previewURL = null;
    }

    if (!file) {
        preview.style.display = "none";
        preview.removeAttribute("src");
        return;
    }

    if (!["image/jpeg", "image/png"].includes(file.type)) {
        result.className = "result error";
        result.textContent = translations[currentLanguage].invalidType;
        imageInput.value = "";
        preview.style.display = "none";
        return;
    }

    if (file.size > 10 * 1024 * 1024) {
        result.className = "result error";
        result.textContent = translations[currentLanguage].imageTooLarge;
        imageInput.value = "";
        preview.style.display = "none";
        return;
    }

    previewURL = URL.createObjectURL(file);
    preview.src = previewURL;
    preview.style.display = "block";
});


// Clasificación multiclase mediante la CNN
document.getElementById("uploadButton").addEventListener("click", async () => {
    const input = document.getElementById("imageInput");
    const result = document.getElementById("image-result");
    const button = document.getElementById("uploadButton");

    const t = translations[currentLanguage];

    if (!input.files.length) {
        result.className = "result error";
        result.textContent = t.selectImage;
        return;
    }

    const archivo = input.files[0];

    if (!["image/jpeg", "image/png"].includes(archivo.type)) {
        result.className = "result error";
        result.textContent = t.invalidType;
        return;
    }

    if (archivo.size > 10 * 1024 * 1024) {
        result.className = "result error";
        result.textContent = t.imageTooLarge;
        return;
    }

    const formData = new FormData();
    formData.append("archivo", archivo);

    button.disabled = true;
    result.className = "result";
    result.textContent = t.uploading;

    try {
        const response = await fetch(
            API_IMAGES + "/analizar-imagen",
            {
                method: "POST",
                body: formData
            }
        );

        const data = await response.json();

        if (!response.ok) {
            throw new Error(
                typeof data.detail === "string"
                    ? data.detail
                    : t.invalid
            );
        }

        const cnn = data.resultado_cnn;

        if (
            !cnn ||
            cnn.tipo_clasificacion !== "multiclase" ||
            !cnn.probabilidades ||
            cnn.numero_categorias !== 8
        ) {
            throw new Error("La respuesta del modelo CNN no es válida.");
        }

        const confianza = Number(cnn.confianza) * 100;

        if (
            !Number.isFinite(confianza) ||
            confianza < 0 ||
            confianza > 100 ||
            !cnn.categoria
        ) {
            throw new Error("No se pudieron interpretar las predicciones.");
        }

        const nombres = {
            adenosis: "Adenosis",
            ductal_carcinoma: "Carcinoma ductal",
            fibroadenoma: "Fibroadenoma",
            lobular_carcinoma: "Carcinoma lobulillar",
            mucinous_carcinoma: "Carcinoma mucinoso",
            papillary_carcinoma: "Carcinoma papilar",
            phyllodes_tumor: "Tumor phyllodes",
            tubular_adenoma: "Adenoma tubular"
        };

        const categorias = Object.entries(cnn.probabilidades)
            .map(([nombre, valor]) => ({
                nombre,
                etiqueta: nombres[nombre] || nombre,
                porcentaje: Number(valor) * 100
            }))
            .sort((a, b) => b.porcentaje - a.porcentaje);

        if (
            categorias.length !== 8 ||
            categorias.some(c =>
                !Number.isFinite(c.porcentaje) ||
                c.porcentaje < 0 ||
                c.porcentaje > 100
            )
        ) {
            throw new Error("Las probabilidades del modelo no son válidas.");
        }

        const prediccion = cnn.prediccion_experimental;

        result.className = "result success";

        result.innerHTML = `
            <div class="cnn-result">
                <h3>Resultado experimental de la CNN</h3>

                <div class="prediction prediction-benign">
                    ${escapeHTML(cnn.categoria)}
                </div>

                <p>
                    <strong>Subtipo identificado:</strong>
                    ${escapeHTML(nombres[prediccion] || cnn.categoria)}
                </p>

                <p>
                    <strong>Nombre del archivo:</strong>
                    ${escapeHTML(data.nombre_archivo || archivo.name)}
                </p>

                <details class="cnn-details">
                    <summary>Consultar las ocho categorías evaluadas</summary>

                    <div class="cnn-details-content">
                        ${categorias.map(c => `
                            <div class="probability">
                                <div class="probability-heading">
                                    <span>${escapeHTML(c.etiqueta)}</span>
                                    <strong>${c.porcentaje.toFixed(2)}%</strong>
                                </div>
                                <div class="progress">
                                    <div class="progress-fill malignant-fill"
                                        style="width:${c.porcentaje}%">
                                    </div>
                                </div>
                            </div>
                        `).join("")}
                    </div>
                </details>

                <p>
                    <strong>Modelo:</strong>
                    ${escapeHTML(cnn.modelo || "CNN multiclase BreakHis")}
                </p>

                <p class="cnn-disclaimer">
                    ⚠️ Resultado experimental de investigación.
                    No constituye un diagnóstico médico ni sustituye
                    la valoración de un especialista.
                </p>
            </div>
        `;

    } catch (error) {
        console.error("Error al analizar imagen:", error);
        result.className = "result error";
        result.textContent = error.message || t.invalid;

    } finally {
        button.disabled = false;
    }
});

function escapeHTML(value) {
    return String(value).replace(/[&<>"']/g, char => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#039;"
    })[char]);
}

setLanguage("es");
checkConnections();


/* ==========================================
   DASHBOARD ESTADISTICO MAMACARE PUEBLA
   ========================================== */

async function cargarDashboardEstadistico() {
    const chart = document.getElementById("histopathology-chart");
    const treatmentsBox = document.getElementById("treatment-results");

    if (!chart || !treatmentsBox) return;

    try {
        const [indicadoresResponse, histoResponse, treatmentResponse] =
            await Promise.all([
                fetch(API_STATS + "/indicadores"),
                fetch(API_STATS + "/histopatologia?anio=2025"),
                fetch(API_STATS + "/tratamientos?anio=2025")
            ]);

        if (!indicadoresResponse.ok ||
            !histoResponse.ok ||
            !treatmentResponse.ok) {
            throw new Error("No fue posible consultar las estadísticas.");
        }

        const indicadores = await indicadoresResponse.json();
        const histologia = await histoResponse.json();
        const tratamientos = await treatmentResponse.json();

        const total = indicadores.datos.find(
            item => item.indicador === "Total de registros reportados"
        );

        const totalTratamientos = tratamientos.tratamientos.reduce(
            (suma, item) => suma + Number(item.casos), 0
        );

        document.getElementById("stat-total").textContent =
            total ? Number(total.valor).toLocaleString() : "--";

        document.getElementById("stat-categories").textContent =
            histologia.total_categorias;

        document.getElementById("stat-treatments").textContent =
            totalTratamientos.toLocaleString();

        const ingles = currentLanguage === "en";

        chart.innerHTML = histologia.categorias.map(item => {
            const porcentaje = Number(item.porcentaje);

            return `
                <div class="stat-row">
                    <div class="stat-row-heading">
                        <span>${escapeHTML(item.categoria)}</span>
                        <strong>
                            ${Number(item.casos).toLocaleString()}
                            (${porcentaje.toFixed(2)}%)
                        </strong>
                    </div>
                    <div class="stat-bar">
                        <div class="stat-bar-fill"
                             style="width:${Math.min(100, Math.max(0, porcentaje))}%">
                        </div>
                    </div>
                </div>
            `;
        }).join("");

        treatmentsBox.innerHTML = tratamientos.tratamientos.map(item => `
            <div class="stat-row">
                <div class="stat-row-heading">
                    <span>${escapeHTML(
                        item.tratamiento.replace("Plan de tratamiento: ", "")
                    )}</span>
                    <strong>${Number(item.casos).toLocaleString()}</strong>
                </div>
            </div>
        `).join("");

        if (ingles) {
            chart.setAttribute("aria-label", "Histopathological distribution");
        }

    } catch (error) {
        chart.innerHTML =
            '<p class="statistics-error">No fue posible cargar las estadísticas. Verifica la conexión con la API.</p>';

        treatmentsBox.innerHTML =
            '<p class="statistics-error">No fue posible cargar los tratamientos.</p>';

        console.error("Error en dashboard estadístico:", error);
    }
}

document.getElementById("language").addEventListener(
    "change",
    cargarDashboardEstadistico
);

cargarDashboardEstadistico();


// Clasificación mediante la CNN
// Clasificación multiclase mediante la CNN


// ==========================================
// HISTORIAL DE PREDICCIONES
// ==========================================

async function cargarHistorial() {
    const lista = document.getElementById("history-list");
    const total = document.getElementById("history-total");

    if (!lista || !total) return;

    lista.innerHTML = "<p>Consultando historial...</p>";

    try {
        const respuesta = await fetch(API_IMAGES + "/historial");

        if (!respuesta.ok) {
            throw new Error("No fue posible consultar el historial.");
        }

        const datos = await respuesta.json();
        const registros = datos.historial || [];

        total.textContent = `Total de análisis: ${registros.length}`;

        if (!registros.length) {
            lista.innerHTML = "<p>Aún no existen predicciones registradas.</p>";
            return;
        }

        lista.innerHTML = registros.map(item => {
            const fecha = item.fecha
                ? new Date(item.fecha).toLocaleString("es-MX")
                : "Sin fecha";

            const probabilidades = Object.entries(
                item.probabilidades || {}
            ).map(([nombre, valor]) => `
                <div class="history-probability">
                    <span>${escapeHTML(nombre)}</span>
                    <strong>${(Number(valor) * 100).toFixed(2)}%</strong>
                </div>
            `).join("");

            return `
                <article class="history-card">
                    <h3>${escapeHTML(item.imagen)}</h3>

                    <p><strong>Resultado:</strong>
                    ${escapeHTML(item.clasificacion)}</p>

                    <p><strong>Modelo:</strong>
                    ${escapeHTML(item.modelo)}</p>

                    <p><strong>Fecha:</strong>
                    ${escapeHTML(fecha)}</p>

                    <details>
                        <summary>Consultar probabilidades</summary>
                        ${probabilidades}
                    </details>
                </article>
            `;
        }).join("");

    } catch (error) {
        total.textContent = "Error al consultar registros.";
        lista.innerHTML = `<p>${escapeHTML(error.message)}</p>`;
        console.error("Error en historial:", error);
    }
}

document.getElementById("refresh-history")?.addEventListener(
    "click",
    cargarHistorial
);

cargarHistorial();
