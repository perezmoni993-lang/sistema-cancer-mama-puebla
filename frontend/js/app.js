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

// Clasificación mediante la CNN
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

        if (!cnn) {
            throw new Error(t.invalid);
        }

        const esMaligno = cnn.prediccion_experimental === "maligno";

        const malignidad = Number(cnn.probabilidad_malignidad) * 100;
        const benignidad = Number(cnn.probabilidad_benignidad) * 100;

        if (
            !Number.isFinite(malignidad) ||
            !Number.isFinite(benignidad)
        ) {
            throw new Error(t.invalid);
        }

        const limitar = valor => Math.min(100, Math.max(0, valor));

        result.className = "result success";

        result.innerHTML = `
            <div class="cnn-result">
                <h3>${t.resultTitle}</h3>

                <div class="prediction ${
                    esMaligno ? "prediction-malignant" : "prediction-benign"
                }">
                    ${esMaligno ? t.malignant : t.benign}
                </div>

                <p><strong>${t.filename}:</strong>
                    ${escapeHTML(data.nombre_archivo)}
                </p>

                <div class="probability">
                    <div class="probability-heading">
                        <span>${t.malignancy}</span>
                        <strong>${malignidad.toFixed(2)}%</strong>
                    </div>
                    <div class="progress">
                        <div class="progress-fill malignant-fill"
                            style="width:${limitar(malignidad)}%">
                        </div>
                    </div>
                </div>

                <div class="probability">
                    <div class="probability-heading">
                        <span>${t.benignity}</span>
                        <strong>${benignidad.toFixed(2)}%</strong>
                    </div>
                    <div class="progress">
                        <div class="progress-fill benign-fill"
                            style="width:${limitar(benignidad)}%">
                        </div>
                    </div>
                </div>

                <p><strong>${t.model}:</strong>
                    ${escapeHTML(cnn.modelo)}
                </p>

                <p class="cnn-disclaimer">
                    ⚠️ ${t.disclaimer}
                </p>
            </div>
        `;

    } catch (error) {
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
