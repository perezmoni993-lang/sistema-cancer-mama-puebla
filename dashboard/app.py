import os
import json
import requests
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(
    page_title="MamaCare Analytics",
    page_icon="🩷",
    layout="wide",
    initial_sidebar_state="expanded"
)

API_STATS = os.getenv(
    "API_STATS_URL",
    "http://api-estadistica:8000"
)

API_IMAGES = os.getenv(
    "API_IMAGES_URL",
    "http://api-imagenes:8000"
)

ROSA = "#D94683"


def consultar(url):
    try:
        respuesta = requests.get(url, timeout=20)
        respuesta.raise_for_status()
        return respuesta.json()
    except requests.RequestException as error:
        st.error(f"No fue posible consultar el servicio: {error}")
        return None


@st.cache_data(ttl=60)
def cargar_indicadores():
    return consultar(f"{API_STATS}/indicadores")


@st.cache_data(ttl=60)
def cargar_histopatologia(anio):
    return consultar(
        f"{API_STATS}/histopatologia?anio={anio}"
    )


@st.cache_data(ttl=60)
def cargar_tratamientos(anio):
    return consultar(
        f"{API_STATS}/tratamientos?anio={anio}"
    )


@st.cache_data(ttl=60)
def cargar_modelos():
    return consultar(f"{API_IMAGES}/modelos")


@st.cache_data(ttl=30)
def cargar_historial():
    return consultar(f"{API_IMAGES}/historial")


@st.cache_data(ttl=60)
def cargar_validacion_cruzada():
    ruta = os.path.join(
        os.path.dirname(__file__),
        "resumen_validacion_cruzada.json"
    )
    try:
        with open(ruta, "r", encoding="utf-8") as archivo:
            return json.load(archivo)
    except (OSError, json.JSONDecodeError) as error:
        st.error(f"No fue posible cargar la validación: {error}")
        return None


# ESTILOS
px.defaults.template = "plotly_white"

st.markdown("""
<style>

/* Fondo general */
.stApp {
    background-color: #FFF8FB;
    color: #30303A;
}

/* Titulos */
h1, h2, h3, h4 {
    color: #9D285D !important;
}

/* Texto general */
.stApp p,
.stApp label,
.stApp [data-testid="stMarkdownContainer"] {
    color: #30303A;
}

/* Barra lateral */
section[data-testid="stSidebar"] {
    background-color: #FCEAF2;
    border-right: 1px solid #F2C8DA;
}

section[data-testid="stSidebar"] * {
    color: #49313D;
}

/* Titulo lateral */
section[data-testid="stSidebar"] h1 {
    color: #9D285D !important;
}

/* Navegacion */
section[data-testid="stSidebar"] [role="radiogroup"] label {
    background-color: transparent;
    border-radius: 9px;
    padding: 8px;
}

section[data-testid="stSidebar"] [role="radiogroup"] label:hover {
    background-color: #F7D5E4;
}

/* Botones */
.stButton > button {
    background-color: #D94683;
    color: white !important;
    border: none;
    border-radius: 9px;
    font-weight: 600;
}

.stButton > button:hover {
    background-color: #9D285D;
    color: white !important;
}

/* Indicadores */
[data-testid="stMetric"] {
    background: white;
    border: 1px solid #F2C8DA;
    padding: 18px;
    border-radius: 12px;
    box-shadow: 0 2px 8px rgba(157,40,93,0.06);
}

/* Tablas */
[data-testid="stDataFrame"] {
    background-color: white;
    border-radius: 10px;
}

/* Mensajes */
[data-testid="stAlert"] {
    border-radius: 10px;
}

/* Selectores */
.stSelectbox div[data-baseweb="select"] {
    background-color: white;
}

/* Enlaces */
a {
    color: #D94683 !important;
}

</style>
""", unsafe_allow_html=True)


# MENU
st.sidebar.title("🩷 MamaCare Puebla")
st.sidebar.caption("Panel de análisis e inteligencia artificial")

seccion = st.sidebar.radio(
    "Navegación",
    [
        "Resumen general",
        "Análisis estadístico",
        "Modelos de inteligencia artificial",
        "Análisis de imágenes",
        "Historial de predicciones",
        "Validación cruzada",
        "Conclusiones"
    ]
)

if st.sidebar.button("Actualizar información"):
    st.cache_data.clear()
    st.rerun()


st.title("MamaCare Analytics")
st.caption(
    "Sistema de análisis estadístico y clasificación experimental "
    "de imágenes histopatológicas"
)

st.info(
    "Plataforma académica de investigación. "
    "Los resultados no constituyen diagnósticos médicos."
)


# DATOS
indicadores = cargar_indicadores()
modelos_data = cargar_modelos()

if indicadores is None or modelos_data is None:
    st.warning(
        "No se pudieron cargar todos los servicios. "
        "Comprueba que las APIs estén activas."
    )
    st.stop()

datos = indicadores.get("datos", [])
df = pd.DataFrame(datos)

modelos = modelos_data.get("modelos", [])

if df.empty:
    st.warning("La API no devolvió indicadores estadísticos.")
    st.stop()

if seccion == "Resumen general":

    st.header("Resumen de información disponible")

    total = df.loc[
        df["indicador"] == "Total de registros reportados",
        "valor"
    ].sum()

    ductal = df.loc[
        df["indicador"] == "Carcinoma Ductal Invasor",
        "valor"
    ].sum()

    ductal_pct = (ductal / total * 100) if total else 0

    c1, c2, c3 = st.columns(3)

    c1.metric("Registros reportados", f"{total:,.0f}")
    c2.metric("Carcinoma ductal invasor", f"{ductal:,.0f}")
    c3.metric("Proporción reportada", f"{ductal_pct:.2f}%")

    st.subheader("Distribución de los registros")

    df_grafica = df[
        ~df["indicador"].str.contains(
            "Total de registros|Plan de tratamiento",
            case=False,
            na=False
        )
    ].copy()

    if not df_grafica.empty:
        figura = px.bar(
            df_grafica,
            x="indicador",
            y="valor",
            color="indicador",
            title="Registros por categoría histopatológica",
            labels={
                "indicador": "Categoría",
                "valor": "Número de registros"
            }
        )
        figura.update_layout(showlegend=False)
        st.plotly_chart(figura, use_container_width=True)

    st.subheader("Datos originales")
    st.dataframe(df, use_container_width=True)

    st.caption(
        "Fuente: información procesada de CNEGSR disponible "
        "en la API de estadísticas. Periodo reportado: 2025."
    )


elif seccion == "Análisis estadístico":

    st.header("Análisis histopatológico")

    anios_disponibles = sorted(
        df["anio"].dropna().astype(int).unique().tolist()
    )

    anio = st.selectbox(
        "Selecciona el año",
        anios_disponibles,
        index=len(anios_disponibles) - 1
    )

    histo = cargar_histopatologia(anio)
    tratamientos = cargar_tratamientos(anio)

    if histo:
        categorias = histo.get("categorias", [])
        df_histo = pd.DataFrame(categorias)

        if not df_histo.empty:
            figura = px.pie(
                df_histo,
                names="categoria",
                values="casos",
                hole=0.45,
                title=f"Distribución histopatológica — {anio}"
            )
            st.plotly_chart(figura, use_container_width=True)

            st.subheader("Detalle de categorías")
            st.dataframe(df_histo, use_container_width=True)

    if tratamientos:
        st.subheader("Información de tratamientos")
        df_trat = pd.DataFrame(
            tratamientos.get("tratamientos", [])
        )

        if not df_trat.empty:
            st.dataframe(df_trat, use_container_width=True)
        else:
            st.info("No hay registros de tratamientos para el periodo.")

    st.caption(
        "Los datos representan registros disponibles, "
        "no estimaciones de incidencia poblacional."
    )


elif seccion == "Modelos de inteligencia artificial":

    st.header("Evaluación de modelos de Machine Learning")
    st.write(
        "Se utilizaron modelos de aprendizaje supervisado "
        "entrenados con imágenes etiquetadas del conjunto BreakHis."
    )

    for modelo in modelos:

        metricas = modelo.get("metricas", {})

        st.subheader(modelo.get("nombre", "Modelo"))

        st.write(
            f"**Arquitectura:** {modelo.get('arquitectura', 'No disponible')}"
        )
        st.write(
            f"**Dataset:** {modelo.get('dataset', 'No disponible')}"
        )
        st.write(
            f"**Clasificación:** {modelo.get('tipo_clasificacion', metricas.get('tipo_clasificacion', 'No especificada'))}"
        )

        a, b, c = st.columns(3)

        a.metric(
            "Accuracy",
            f"{metricas.get('accuracy', 0) * 100:.2f}%"
        )

        b.metric(
            "Precision macro",
            f"{metricas.get('precision_macro', metricas.get('precision_benigno', 0)) * 100:.2f}%"
        )

        c.metric(
            "Recall macro",
            f"{metricas.get('recall_macro', metricas.get('recall_benigno', 0)) * 100:.2f}%"
        )

        if "f1_macro" in metricas:
            st.metric(
                "F1 Macro",
                f"{metricas['f1_macro'] * 100:.2f}%"
            )

        if "matriz_confusion" in metricas:
            st.write("Matriz de confusión")
            st.dataframe(
                pd.DataFrame(
                    [metricas["matriz_confusion"]]
                ),
                use_container_width=True
            )

        if "categorias" in modelo:
            st.write("Categorías reconocidas:")
            st.write(", ".join(modelo["categorias"]))

        st.warning(
            metricas.get(
                "observacion",
                "Modelo experimental. No constituye diagnóstico médico."
            )
        )

        st.divider()


elif seccion == "Análisis de imágenes":

    st.header("Análisis de imágenes histopatológicas")

    st.write(
        "Carga una imagen histopatológica y selecciona uno de los "
        "modelos experimentales de MamaCare Puebla."
    )

    st.info(
        "Los resultados son experimentales y no constituyen "
        "un diagnóstico médico."
    )

    modelo_seleccionado = st.radio(
        "Selecciona el modelo de clasificación",
        ["Modelo binario", "Modelo multiclase"],
        horizontal=True
    )

    tipo_modelo = (
        "binaria"
        if modelo_seleccionado == "Modelo binario"
        else "multiclase"
    )

    if tipo_modelo == "binaria":
        st.caption("CNN propia: clasificación entre benigno y maligno.")
    else:
        st.caption(
            "MobileNetV2: clasificación en ocho categorías "
            "histopatológicas."
        )

    archivo = st.file_uploader(
        "Selecciona una imagen histopatológica",
        type=["jpg", "jpeg", "png"],
        help="Formatos JPG y PNG. Tamaño máximo: 10 MB."
    )

    if archivo is not None:

        contenido = archivo.getvalue()

        if len(contenido) > 10 * 1024 * 1024:
            st.error("La imagen supera el límite de 10 MB.")

        elif len(contenido) == 0:
            st.error("El archivo está vacío.")

        else:
            st.subheader("Vista previa de la imagen")

            st.image(
    contenido,
    caption=archivo.name,
    width=500
)

            st.write(f"**Archivo:** {archivo.name}")
            st.write(f"**Tamaño:** {len(contenido) / 1024:.2f} KB")

            if st.button(
                "Analizar imagen",
                type="primary",
                use_container_width=True
            ):

                with st.spinner(
                    "La inteligencia artificial está analizando la imagen..."
                ):
                    try:
                        respuesta = requests.post(
                            f"{API_IMAGES}/analizar-imagen",
                            params={"modelo": tipo_modelo},
                            files={
                                "archivo": (
                                    archivo.name,
                                    contenido,
                                    archivo.type or "image/png"
                                )
                            },
                            timeout=150
                        )

                        if respuesta.status_code == 200:

                            resultado = respuesta.json()
                            cnn = resultado.get("resultado_cnn", {})
                            registro = resultado.get(
                                "registro_base_datos", {}
                            )

                            st.success(
                                "Análisis completado y registrado correctamente."
                            )

                            st.subheader("Resultado de la clasificación")

                            prediccion = cnn.get(
                                "prediccion_experimental",
                                "No disponible"
                            )

                            st.metric(
                                "Clasificación obtenida",
                                str(prediccion)
                            )

                            probabilidades = cnn.get(
                                "probabilidades", {}
                            )

                            if isinstance(probabilidades, dict) and probabilidades:

                                st.subheader("Probabilidades por categoría")

                                try:
                                    df_probabilidades = pd.DataFrame(
                                        [
                                            {
                                                "Categoría": str(nombre),
                                                "Probabilidad": float(valor) * (
                                                    100 if float(valor) <= 1 else 1
                                                )
                                            }
                                            for nombre, valor
                                            in probabilidades.items()
                                        ]
                                    )

                                    figura = px.bar(
                                        df_probabilidades,
                                        x="Categoría",
                                        y="Probabilidad",
                                        color="Probabilidad",
                                        title="Distribución de probabilidades",
                                        labels={
                                            "Probabilidad": "Probabilidad (%)"
                                        },
                                        color_continuous_scale=[
                                            "#FCEAF2",
                                            "#D94683",
                                            "#9D285D"
                                        ]
                                    )

                                    figura.update_layout(
                                        plot_bgcolor="white",
                                        paper_bgcolor="white",
                                        yaxis_range=[0, 100]
                                    )

                                    st.plotly_chart(
                                        figura,
                                        use_container_width=True
                                    )

                                except (ValueError, TypeError):
                                    st.json(probabilidades)

                            st.subheader("Registro del análisis")

                            col1, col2, col3 = st.columns(3)

                            col1.metric(
                                "ID de predicción",
                                registro.get("prediccion_id", "N/D")
                            )

                            col2.metric(
                                "ID de imagen",
                                registro.get("imagen_id", "N/D")
                            )

                            col3.metric(
                                "ID del modelo",
                                registro.get("modelo_id", "N/D")
                            )

                            st.caption(
                                "Imagen almacenada en AWS S3 y predicción "
                                "registrada en PostgreSQL."
                            )

                            st.warning(
                                resultado.get(
                                    "aviso",
                                    "Resultado experimental. "
                                    "No constituye diagnóstico médico."
                                )
                            )

                            with st.expander("Ver respuesta completa del modelo"):
                                st.json(resultado)

                            st.cache_data.clear()

                        else:
                            try:
                                detalle = respuesta.json().get(
                                    "detail", respuesta.text
                                )
                            except ValueError:
                                detalle = respuesta.text

                            st.error(
                                f"No fue posible analizar la imagen: {detalle}"
                            )

                    except requests.RequestException as error:
                        st.error(
                            f"No fue posible conectar con la API: {error}"
                        )


elif seccion == "Historial de predicciones":

    st.header("Historial de análisis")

    historial = cargar_historial()

    if historial:
        registros = historial.get("historial", [])
        df_historial = pd.DataFrame(registros)

        st.metric(
            "Total de predicciones registradas",
            historial.get("total", len(registros))
        )

        if not df_historial.empty:
            columnas = [
                c for c in [
                    "id", "imagen", "clasificacion",
                    "modelo", "fecha"
                ] if c in df_historial.columns
            ]

            st.dataframe(
                df_historial[columnas],
                use_container_width=True
            )
        else:
            st.info("Todavía no hay predicciones registradas.")
    else:
        st.error("No fue posible consultar el historial.")


elif seccion == "Validación cruzada":

    st.header("Validación cruzada de MobileNetV2")

    st.write(
        "Evaluación experimental del modelo multiclase "
        "utilizando el conjunto BreakHis y separación por pacientes."
    )

    validacion = cargar_validacion_cruzada()

    if validacion:

        st.info(
            f"Dataset: {validacion.get('dataset')} | "
            f"Método: {validacion.get('validacion')} | "
            f"Folds: {validacion.get('numero_folds')}"
        )

        promedio = validacion.get("metricas_promedio", {})

        st.subheader("Resultados promedio")

        c1, c2, c3, c4 = st.columns(4)

        metricas = [
            ("accuracy", "Accuracy"),
            ("precision_macro", "Precision macro"),
            ("recall_macro", "Recall macro"),
            ("f1_macro", "F1 Macro")
        ]

        for columna, (clave, nombre) in zip(
            [c1, c2, c3, c4], metricas
        ):
            valor = promedio.get(clave, {}).get("promedio", 0)
            columna.metric(nombre, f"{valor * 100:.2f}%")

        st.subheader("Comparación entre los tres folds")

        folds = validacion.get("metricas_por_fold", [])
        df_folds = pd.DataFrame(folds)

        if not df_folds.empty:

            columnas_grafica = [
                "accuracy",
                "precision_macro",
                "recall_macro",
                "f1_macro"
            ]

            df_grafica = df_folds[
                ["fold"] + columnas_grafica
            ].copy()

            df_grafica[columnas_grafica] *= 100

            df_largo = df_grafica.melt(
                id_vars="fold",
                var_name="Métrica",
                value_name="Resultado"
            )

            df_largo["Fold"] = (
                "Fold " + df_largo["fold"].astype(str)
            )

            figura = px.bar(
                df_largo,
                x="Fold",
                y="Resultado",
                color="Métrica",
                barmode="group",
                title="Comparación de métricas por fold",
                labels={"Resultado": "Porcentaje (%)"}
            )

            figura.update_layout(
                plot_bgcolor="white",
                paper_bgcolor="white",
                yaxis_range=[0, 100]
            )

            st.plotly_chart(
                figura,
                use_container_width=True
            )

            st.subheader("Detalle de cada experimento")

            columnas = [
                "fold",
                "accuracy",
                "precision_macro",
                "recall_macro",
                "f1_macro",
                "imagenes_entrenamiento",
                "imagenes_validacion",
                "imagenes_prueba",
                "pacientes_entrenamiento",
                "pacientes_validacion",
                "pacientes_prueba"
            ]

            disponibles = [
                c for c in columnas if c in df_folds.columns
            ]

            st.dataframe(
                df_folds[disponibles],
                use_container_width=True
            )

        st.subheader("Categorías histopatológicas")

        categorias = validacion.get("categorias", [])
        st.write(", ".join(categorias))

        st.subheader("Interpretación")

        st.write(
            "La validación cruzada permite observar el comportamiento "
            "del modelo en diferentes particiones de pacientes."
        )

        st.warning(
            validacion.get(
                "observacion",
                "Resultados experimentales. No constituyen diagnóstico médico."
            )
        )

        st.caption(
            "Los resultados corresponden a una evaluación experimental "
            "y no representan una validación clínica."
        )

    else:
        st.error(
            "No se encontraron resultados de validación cruzada."
        )


elif seccion == "Conclusiones":

    st.header("Interpretación de resultados")

    st.subheader("1. Problemática")
    st.write(
        "El proyecto organiza información estadística disponible "
        "sobre cáncer de mama en Puebla y desarrolla herramientas "
        "experimentales para analizar imágenes histopatológicas."
    )

    st.subheader("2. Procesamiento de datos")
    st.write(
        "Se procesó información de CNEGSR y se utilizó BreakHis "
        "para entrenar los modelos de clasificación."
    )

    st.subheader("3. Inteligencia artificial")
    st.write(
        "Se implementaron dos modelos supervisados: una CNN binaria "
        "y MobileNetV2 multiclase."
    )

    st.subheader("4. Limitaciones")
    st.write(
        "Los modelos presentan rendimientos distintos entre clases. "
        "Se requiere validación adicional con datos independientes "
        "y evaluación de sesgos antes de cualquier uso clínico."
    )

    st.subheader("5. Consideraciones")
    st.write(
        "La plataforma es académica y experimental. "
        "No sustituye la valoración de profesionales de salud."
    )

st.divider()
st.caption(
    "© 2026 MamaCare Puebla | Dashboard académico de investigación"
)
