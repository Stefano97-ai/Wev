# SIPRA · Sistema local con PostgreSQL

La interfaz ahora ejecuta operaciones persistentes: registros, periodos, notas,
predicciones individuales/masivas, seguimiento, historial, importación CSV,
modelos versionados, entrenamiento y reportes.

## Abrir, iniciar y detener

Aplicación: http://127.0.0.1:8501

PostgreSQL exclusivo de SIPRA: 127.0.0.1:5433, base sipra_local.

Ejecuta **start-sipra.cmd** desde esta carpeta. Inicia la instancia PostgreSQL
del proyecto si está detenida y después la aplicación. Utiliza los binarios
existentes de PostgreSQL 18 en C:\Program Files\PostgreSQL\18\bin.

Inicio manual:

~~~powershell
.\.venv\Scripts\python.exe setup_local_postgres.py
.\.venv\Scripts\python.exe server.py --port 8501
~~~

Ctrl+C detiene el servidor iniciado en consola. Para detener servidor y PostgreSQL:

~~~powershell
.\stop-sipra.ps1
~~~

El servicio PostgreSQL preexistente en el puerto 5432 no se modifica.
SIPRA y su base escuchan únicamente en 127.0.0.1.

## Datos cargados

- Original: 1.044 observaciones de student-performance-combined.csv en Descargas
  (395 Matemáticas y 649 Portugués).
- Limpio: 966 filas de student-performance-clean.csv, conservadas como versión
  experimental; no se insertan otra vez como alumnos.
- Las copias de origen y sus SHA-256 se conservan en data/datasets/ y PostgreSQL.
- El dataset no contiene nombres ni identificadores personales fiables.
  Cada fila se identifica como registro anónimo UCI-0001, etc.
  **1.044 filas no significa 1.044 personas únicas**; una persona puede aparecer
  en ambas asignaturas.
- Se usa el periodo UCI-HIST sin fechas inventadas. Puedes crear periodos reales.
- Se guardaron 1.044 predicciones E2 reales sobre esas observaciones.
  Son inferencias retrospectivas, no una evaluación independiente.
- Las importaciones CSV son atómicas: si una fila es inválida no se importa
  parcialmente el archivo. El hash impide duplicar el mismo contenido.
- Los registros manuales, notas y observaciones se guardan en PostgreSQL.
  Los cambios conservan auditoría. Las predicciones se marcan desactualizadas
  cuando cambia la versión de los datos de entrada.

## El modelo solicitado del 86.75%

**No se recuperó el artefacto ni la configuración final exacta del experimento
histórico del 86.75%. Ese número no es la métrica del modelo instalado.**

Los cuadernos locales contienen experimentación previa, pero no la regresión
logística final mencionada. Se reconstruyó una receta explícita con scikit-learn
1.6.1: StandardScaler + LogisticRegression, C=1, class_weight=balanced,
max_iter=3000 y semilla 42.

| Etapa | Datos necesarios | Accuracy medida |
| --- | --- | --- |
| E0 | Edad, desaprobaciones, traslado y riesgo histórico derivado | 45.67% |
| E1 | Los anteriores y G1 | 78.85% |
| E2 | Los anteriores, G2 y características derivadas de G1/G2 | 83.17% |

E2 obtiene F1 macro 82.31% y recall de rendimiento bajo 75.00%.
Cada modelo usa 836 observaciones de entrenamiento y 208 de prueba, separadas
por grupos aproximados de identidad (13 atributos), semilla 42. Los grupos de
entrenamiento y prueba no se solapan. G3, nombres y asignatura no son entradas.
G3 define las etiquetas Bajo (0–9), Medio (10–13) y Alto (14–20).

Se evalúa sobre datos originales sin eliminar filas por su resultado. La versión
limpia se conserva para trazabilidad, ya que su filtrado histórico consideró
variaciones que incluyen G3. No se alteró la prueba para alcanzar el porcentaje solicitado.

Las métricas no constituyen validación externa ni garantía de rendimiento en
otra institución. La agrupación es aproximada porque faltan identificadores
personales. Los modelos se conservan como fueron evaluados, sin reajustarlos
posteriormente sobre las filas de prueba.

Los archivos en models/ incluyen metadatos con hash del dataset, particiones
exactas, variables, matriz de confusión, métricas y configuración.
El Random Forest original, modelo_rendimiento.joblib, se conserva intacto;
no es el modelo activo de la nueva interfaz.

## Funciones disponibles y límites

- Predicciones reales E0/E1/E2 individuales y por lote, con modelo activo por etapa.
- Historial con probabilidad por clase, modelo, fecha y entradas utilizadas.
- Dashboard y seguimiento derivados de resultados guardados, sin simulaciones.
- Importación/descarga CSV, búsqueda, paginación y edición.
- Entrenamiento real de la receta documentada sobre el dataset original.
  Genera candidatos que se activan desde Modelos ML, nunca automáticamente.
- Los CSV nuevos se usan para gestión y predicción. **No se incorporan
  automáticamente a la receta de entrenamiento**: requiere definir un protocolo
  de validación y las características.
- CSV de todo el historial; impresión/guardar PDF de la página visible mediante
  el navegador. No hay exportador nativo Excel/PDF.
- Configuración persistente. El intervalo de seguimiento es orientativo;
  no envía avisos ni programa entrenamientos.
- Entorno local sin autenticación multiusuario ni publicación.
  No se implementó la arquitectura futura Spring Boot/FastAPI/React del SRS;
  se usa el servidor Python con PostgreSQL.

## Instalación y credenciales

~~~powershell
uv venv --python 3.11 .venv
uv pip install --python .venv\Scripts\python.exe --only-binary :all: -r requirements.txt
.\.venv\Scripts\python.exe setup_local_postgres.py
~~~

La instancia está en data/postgres/. Las credenciales aleatorias están en
.env.local y .env.database.local, excluidos de Git. No publiques estos archivos.
El usuario de aplicación no es superusuario y no puede crear bases ni roles.

La carga inicial es idempotente:

~~~powershell
.\.venv\Scripts\python.exe import_dataset.py --original "C:\Users\ADM\Downloads\student-performance-combined.csv" --clean "C:\Users\ADM\Downloads\student-performance-clean.csv"
~~~

## Respaldos

~~~powershell
.\.venv\Scripts\python.exe backup_database.py
~~~

Genera un respaldo consistente de PostgreSQL en backups/ sin mostrar contraseñas.
Conserva también models/ y data/datasets/: el respaldo contiene referencias y
metadatos, no esos archivos binarios. No copies el directorio de PostgreSQL mientras
esté activo; utiliza el comando de respaldo. Datos, modelos y respaldos se excluyen de Git.

## Verificación

~~~powershell
$env:SIPRA_TEST_DB='1'
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
node --check web/app.js
~~~

13 pruebas aprobadas: validación, ausencia de G3 en entradas, separación por etapa,
persistencia, idempotencia, lotes incompletos, importación atómica, edición
concurrente y reproducción de métricas contra el artefacto guardado.
La integración usa un esquema temporal aislado, que se elimina al finalizar.

Verificación en navegador: lote de 1.044 predicciones, historial tras recargar,
alta y edición persistentes, entrenamiento candidato, navegación y vistas de
1440/390 px. La ficha temporal de prueba se retiró; quedaron las 1.044 filas originales.
