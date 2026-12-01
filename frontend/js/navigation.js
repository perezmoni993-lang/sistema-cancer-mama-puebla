document.addEventListener("DOMContentLoaded", () => {
    const main = document.querySelector("main");

    const hero = main.querySelector(".hero");
    const overview = main.querySelector(".section:not(.statistics-dashboard):not(#analisis):not(.about)");
    const stats = document.getElementById("dashboard-estadistico");
    const analysis = document.getElementById("analisis");
    const about = main.querySelector(".about");
    const history = document.getElementById("historial-predicciones");

    if (!hero || !overview || !stats || !analysis || !about || !history) {
        console.error("No se encontraron todas las secciones.");
        return;
    }

    const layout = document.createElement("div");
    layout.className = "app-layout";

    const sidebar = document.createElement("aside");
    sidebar.className = "app-sidebar";

    sidebar.innerHTML = `
        <div class="sidebar-heading">
            <span class="sidebar-symbol">MP</span>
            <div>
                <strong>MamaCare</strong>
                <small>Puebla</small>
            </div>
        </div>

        <span class="menu-caption" data-es="MENÚ PRINCIPAL"
              data-en="MAIN MENU">MENÚ PRINCIPAL</span>

        <nav class="side-navigation">
            <button class="nav-item active" data-view="home"
                data-es="Inicio" data-en="Home">
                <span>⌂</span> Inicio
            </button>

            <button class="nav-item" data-view="stats"
                data-es="Estadísticas" data-en="Statistics">
                <span>▥</span> Estadísticas
            </button>

            <button class="nav-item" data-view="analysis"
                data-es="Análisis de imágenes" data-en="Image analysis">
                <span>◎</span> Análisis de imágenes
            </button>

            <button class="nav-item" data-view="history" data-es="Historial de predicciones" data-en="Prediction history">
                <span>▤</span> Historial de predicciones
            </button>

            <button class="nav-item" data-view="about"
                data-es="Acerca del proyecto" data-en="About the project">
                <span>ⓘ</span> Acerca del proyecto
            </button>
        </nav>

        <div class="sidebar-footer">
            <span class="footer-dot"></span>
            <span data-es="Plataforma de investigación"
                  data-en="Research platform">
                Plataforma de investigación
            </span>
        </div>
    `;

    const workspace = document.createElement("div");
    workspace.className = "app-workspace";

    const topbar = document.createElement("div");
    topbar.className = "workspace-topbar";

    topbar.innerHTML = `
        <div>
            <span class="topbar-label">MAMACARE PUEBLA</span>
            <h2 id="current-view-title">Inicio</h2>
        </div>
        <span class="topbar-tag">INVESTIGACIÓN E IA</span>
    `;

    const content = document.createElement("div");
    content.className = "view-container";

    function createView(id, elements) {
        const view = document.createElement("section");
        view.className = "app-view";
        view.dataset.view = id;

        elements.forEach(element => view.appendChild(element));

        content.appendChild(view);
        return view;
    }

    createView("home", [hero, overview]);
    createView("stats", [stats]);
    createView("analysis", [analysis]);
    createView("history", [history]);
    createView("about", [about]);

    workspace.append(topbar, content);
    layout.append(sidebar, workspace);

    main.replaceChildren(layout);

    const titles = {
        home: ["Inicio", "Home"],
        stats: ["Estadísticas", "Statistics"],
        analysis: ["Análisis de imágenes", "Image analysis"],
        history: ["Historial de predicciones", "Prediction history"],
        about: ["Acerca del proyecto", "About the project"]
    };

    function showView(name) {
        if (!titles[name]) return;

        document.querySelectorAll(".app-view").forEach(view => {
            view.classList.toggle("active", view.dataset.view === name);
        });

        document.querySelectorAll(".nav-item").forEach(button => {
            const active = button.dataset.view === name;
            button.classList.toggle("active", active);

            if (active) {
                button.setAttribute("aria-current", "page");
            } else {
                button.removeAttribute("aria-current");
            }
        });

        const language = document.getElementById("language").value;
        document.getElementById("current-view-title").textContent =
            titles[name][language === "en" ? 1 : 0];

        window.scrollTo({ top: 0, behavior: "smooth" });
    }

    sidebar.querySelectorAll(".nav-item").forEach(button => {
        button.addEventListener("click", () => {
            showView(button.dataset.view);
        });
    });

    const heroButton = hero.querySelector(".main-button");

    if (heroButton) {
        heroButton.addEventListener("click", event => {
            event.preventDefault();
            showView("stats");
        });
    }

    document.getElementById("language").addEventListener("change", event => {
        const language = event.target.value;

        sidebar.querySelectorAll("[data-es]").forEach(element => {
            element.childNodes.forEach(node => {
                if (node.nodeType === Node.TEXT_NODE &&
                    node.textContent.trim()) {
                    node.textContent = " " + element.dataset[
                        language === "en" ? "en" : "es"
                    ];
                }
            });
        });

        sidebar.querySelector(".menu-caption").textContent =
            sidebar.querySelector(".menu-caption").dataset[
                language === "en" ? "en" : "es"
            ];

        sidebar.querySelector(".sidebar-footer span:last-child").textContent =
            sidebar.querySelector(".sidebar-footer span:last-child").dataset[
                language === "en" ? "en" : "es"
            ];

        sidebar.querySelectorAll(".nav-item").forEach(button => {
            const icon = button.querySelector("span").outerHTML;
            const label = button.dataset[language === "en" ? "en" : "es"];
            button.innerHTML = icon + " " + label;
        });

        topbar.querySelector(".topbar-tag").textContent =
            language === "en" ? "RESEARCH AND AI" : "INVESTIGACIÓN E IA";

        showView(
            document.querySelector(".app-view.active").dataset.view
        );
    });

    showView("home");
});
