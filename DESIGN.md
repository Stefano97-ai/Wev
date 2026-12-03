---
name: SIPRA
description: Interfaz académica local adaptada del prototipo SIPRA.
colors:
  nav: "#172554"
  accent: "#2563eb"
  accent-hover: "#1d4ed8"
  nav-active: "#2b4686"
  surface: "#f3f6fb"
  panel: "#ffffff"
  line: "#e0e6ef"
  text: "#1e293b"
  muted: "#64748b"
  focus: "#60a5fa"
typography:
  headline:
    fontSize: "30px"
    fontWeight: 700
    lineHeight: 1.2
    letterSpacing: "-0.025em"
  title:
    fontSize: "18px"
    letterSpacing: "-0.01em"
  body:
    fontFamily: "Inter, system-ui, sans-serif"
    fontSize: "16px"
  label:
    fontSize: "14px"
    fontWeight: 600
    lineHeight: 1.5
rounded:
  control: "6px"
  notice: "8px"
  panel: "12px"
spacing:
  compact: "10px"
  small: "16px"
  medium: "20px"
  panel: "23px"
components:
  button-primary:
    backgroundColor: "{colors.accent}"
    textColor: "{colors.panel}"
    rounded: "{rounded.control}"
    padding: "10px 15px"
  button-primary-hover:
    backgroundColor: "{colors.accent-hover}"
  button-secondary:
    backgroundColor: "{colors.panel}"
    textColor: "#334155"
    rounded: "{rounded.control}"
    padding: "10px 15px"
  input:
    backgroundColor: "{colors.panel}"
    textColor: "{colors.text}"
    rounded: "{rounded.control}"
    padding: "9px 10px"
  nav-active:
    backgroundColor: "{colors.nav-active}"
    textColor: "{colors.panel}"
    rounded: "{rounded.control}"
    padding: "12px 10px"
  panel:
    backgroundColor: "{colors.panel}"
    rounded: "{rounded.panel}"
    padding: "{spacing.panel}"
---

# Design System: SIPRA

## Overview

Documentación descriptiva del prototipo implementado en `web/style.css` y `web/app.js`. La referencia visual es el prototipo SIPRA recuperado de la conversación anterior: navegación azul marino, espacio de trabajo claro y componentes de gestión académica.

La interfaz prioriza lectura de tablas, formularios y resultados. La separación entre datos de demostración y el predictor real se expresa mediante avisos y nombres de controles, sin depender únicamente del color.

**Key Characteristics:**

- Navegación lateral persistente.
- Superficies blancas sobre un fondo frío claro.
- Azul para acciones y selección; etiquetas con texto para estados.
- Formularios, tablas y gráficos dentro del mismo sistema visual.

No se ha definido una metáfora creativa adicional ni una personalidad de marca más allá de la referencia solicitada.

## Colors

### Primary

El azul de acción identifica botones principales, enlaces y pestañas activas. El azul marino sostiene la navegación, los títulos y las notificaciones. La selección del menú usa un azul intermedio.

### Neutral

El fondo claro separa el área de trabajo de los paneles blancos. Los bordes suaves delimitan tablas, campos y contenedores. El texto principal y secundario mantienen niveles de lectura diferenciados.

Los gráficos de rendimiento usan rojo para Bajo, ámbar para Medio y verde para Alto; las etiquetas también escriben el nivel. Sus valores se definen en el mapa `colors` de `web/app.js`.

**The Estado explícito Rule.** Cada nivel de rendimiento se presenta con su nombre; el color no es la única señal.

## Typography

La interfaz declara Inter con alternativas de sistema; no se incluye un archivo de fuente propio. Se registra la tipografía del cuerpo tal como existe, sin establecer la fuente de sistema como una nueva identidad de titulares.

Los titulares principales usan el nivel headline, los títulos de panel el nivel title y los controles un tamaño de 14–15 px. Las tablas usan 14 px y sus cabeceras 13 px. Los metadatos secundarios se sitúan entre 12 y 13 px. En móvil el título principal pasa a 26 px.

## Layout

La aplicación ocupa la ventana completa, con un área de contenido que se desplaza independientemente de la navegación. El lateral mide 254 px en escritorio y 222 px por debajo de 1100 px. La cabecera mide 74 px y el contenido recibe un margen interior de 32 px verticales y 34 px horizontales.

Las métricas usan cuatro columnas en escritorio y dos por debajo de 1100 px. Las áreas dobles y el formulario de predicción pasan a una columna en ese mismo punto. Por debajo de 680 px, la navegación se reduce a una franja de iconos de 60 px, los formularios usan una columna y el contenido recibe 22 px verticales y 16 px horizontales.

Las tablas conservan su estructura y permiten desplazamiento horizontal dentro de su contenedor. Por encima de 1600 px, el área de contenido usa un margen horizontal del 5 %.

## Elevation & Depth

Los paneles son planos y se separan mediante borde y contraste tonal. La notificación temporal usa una sombra suave desplazada (`0 5px 20px #0003`). No se extiende esa sombra a todos los paneles.

El foco de teclado se muestra con contorno azul de 3 px y separación de 3 px. La selección de texto y las barras de desplazamiento tienen colores acordes con la interfaz.

## Shapes

Los paneles usan esquinas de 12 px, los controles 6 px y los avisos 8 px. Los estados se presentan como etiquetas compactas de 5 px de radio. Los gráficos circulares representan datos; no son ornamentos.

## Components

### Buttons

Las acciones principales tienen fondo azul y texto blanco; las secundarias tienen fondo blanco y borde suave. Su altura mínima es 42 px. El cambio de fondo dura 150 ms y se desactiva cuando el usuario solicita movimiento reducido. Los botones deshabilitados muestran una superficie neutra y cursor de indisponibilidad.

### Inputs / Fields

Los campos tienen fondo blanco, borde visible y etiqueta encima. Su altura mínima es 42 px. Los errores aparecen como texto rojo con un mensaje concreto. El foco cambia el borde y conserva el contorno de teclado global.

### Navigation

Los elementos combinan iconos SVG lineales con etiquetas y tienen una altura mínima de 44 px. El elemento activo cambia de fondo. En móvil se ocultan las etiquetas visuales, pero se conservan sus nombres accesibles.

### Chips

Los estados muestran nombre y color semántico. Los estados que no pertenecen a una clase reconocida reciben un tratamiento neutro.

### Cards / Containers

Los paneles blancos usan borde de 1 px y relleno de 23 px en escritorio, reducido a 16 px en móvil. Las tablas contienen cabeceras claras, separadores finos y un fondo de fila al pasar el cursor.

### Results

Las probabilidades se muestran mediante barras horizontales, etiqueta de clase y porcentaje. La predicción real y la simulación tienen textos de origen diferentes. Las secciones plegables organizan el formulario real en grupos existentes.

## Do's and Don'ts

### Do:

- **Do** mantener etiquetas textuales para los niveles de rendimiento.
- **Do** conservar nombres accesibles en la navegación compacta.
- **Do** identificar los datos y operaciones de demostración.
- **Do** usar desplazamiento interno para tablas anchas.

### Don't:

- **Don't** presentar métricas de referencia como mediciones del modelo real.
- **Don't** convertir la sombra de notificación en tratamiento general de paneles.
- **Don't** depender únicamente del color para comunicar resultados.
