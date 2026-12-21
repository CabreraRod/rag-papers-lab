# Diseño: asistente de preguntas sobre papers de RAG

Fecha: 2026-12-17 · Estado: aprobado el 2026-12-17

Las decisiones marcadas con **[propuesta]** las tomó Claude y se pueden cambiar. El resto lo decidió el autor del proyecto.

## 1. Objetivo

Construir un asistente que responde preguntas sobre papers de RAG y cita el fragmento de donde sacó cada dato.

Es un proyecto personal para postular a puestos de AI Engineer. Tiene que servir para dos cosas:

- **Aprender RAG** construyendo cada pieza.
- **Demostrarlo** con resultados medidos, explicables en una entrevista.

Piezas obligatorias: vector embeddings, retrieval evaluation y re-ranking.

### Criterios de éxito [propuesta]

- Cualquiera puede reproducir la tabla de resultados siguiendo el README.
- La tabla muestra cuánto aporta y cuánto demora cada pieza, aunque el aporte sea nulo o negativo.
- El autor puede explicar cada módulo sin ayuda.

### Fuera de alcance [propuesta]

- Entrenar o ajustar modelos.
- Cuentas de usuario, historial de chats y carga de documentos propios.
- Agentes, grafos de conocimiento y preguntas sobre imágenes o gráficos.
- Escalar a millones de documentos.

### Qué sería un fracaso [propuesta]

- Un chat que "anda bien" sin números que lo respalden.
- Métricas infladas por ajustar el sistema con las mismas preguntas con que se lo evalúa.
- Código que el autor no pueda explicar.

## 2. Enfoques considerados

| Enfoque | A favor | En contra |
|---|---|---|
| **A. Piezas propias (elegido)** | Se entiende y se puede explicar cada paso | Más código y más tiempo |
| B. Framework (LlamaIndex o LangChain) | Funciona antes; herramientas pedidas en avisos | Esconde lo que se quiere aprender |
| C. Servicios administrados | Menos infraestructura, modelos potentes | Costo por uso y menos control para experimentar |

"Piezas propias" significa escribir la división en chunks, BM25, la fusión de resultados y las métricas. Los modelos ya entrenados, Postgres y las librerías generales se usan como vienen.

## 3. Restricciones encontradas

- **La computadora no tiene placa NVIDIA** (Core i7-1365U, 32 GB de RAM). Los modelos corren en CPU, así que se empieza con modelos chicos.
- **Python instalado: 3.15.** No se pudo confirmar que PyTorch lo soporte en Windows. El proyecto usa su propio Python 3.13 con `uv`, sin tocar el instalado. Hay que instalar `uv`.
- **Docker está instalado**, pero Docker Desktop tiene que estar abierto para usar Postgres.
- **La licencia por defecto de arXiv no permite redistribuir el texto.** El paper original de RAG (2005.11401) la usa, por lo que queda fuera de los documentos del sistema.
- **Los papers están en inglés y habrá preguntas en español.** La búsqueda por palabras clave va a rendir peor en español; medir esa diferencia es parte del proyecto.

## 4. Cómo funciona

```
PREPARACIÓN   papers (HTML) → secciones → chunks → embeddings → Postgres + pgvector

CONSULTA      pregunta ─┬─ embeddings: top 20 ─┐
                        └─ BM25: top 20 ───────┴─ fusión: top 20 → re-ranking: top 5 → Claude → respuesta con citas

EVALUACIÓN    preguntas de prueba → cada variante → métricas + demora → tabla de resultados
```

### 4.1 Documentos

- Entre 30 y 50 papers de arXiv sobre RAG: embeddings, chunking, búsqueda híbrida, re-ranking y evaluación.
- Solo licencias CC BY, CC BY-SA o CC0, verificadas con los metadatos de arXiv (OAI-PMH). **[propuesta]** Así la demo y los resultados usan los mismos documentos.
- Si no se llega a 30 con esas licencias, se trabaja con los que haya y se informa la cantidad.
- Se usa la versión HTML. Un paper sin HTML se reemplaza por otro; procesar PDF queda fuera de la primera versión. **[propuesta]**
- El repositorio guarda la lista de papers (id, versión, título, autores, licencia) y el script de descarga, no los textos. La descarga respeta los límites de arXiv y cada cita enlaza al original.

### 4.2 Chunks [propuesta]

- Se corta por sección y, dentro de ella, por párrafos, hasta unos 300 tokens y con un párrafo corto de superposición.
- Cada chunk guarda paper, sección, posición y texto.
- Se excluyen bibliografía y apéndices. Las tablas se conservan como texto y las fórmulas, en LaTeX.

### 4.3 Modelos iniciales [propuesta]

| Uso | Modelo | Parámetros | Licencia |
|---|---|---|---|
| Embeddings | `intfloat/multilingual-e5-small` | 118 M | MIT |
| Re-ranking | `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1` | 118 M | Apache 2.0 |
| Respuesta | Claude por API, modelo configurable | – | Pago por uso |

Los dos primeros son multilingües y chicos. Si la demora lo permite, se comparan con `BAAI/bge-m3` y `BAAI/bge-reranker-v2-m3`, de unos 570 M de parámetros. Los modelos E5 requieren anteponer `query: ` a las preguntas y `passage: ` a los chunks.

### 4.4 Búsqueda

- **Embeddings:** similitud coseno en pgvector, con búsqueda exacta. Con pocos miles de chunks no hace falta un índice aproximado. **[propuesta]**
- **Palabras clave:** BM25 propio, en memoria.
- **Fusión:** Reciprocal Rank Fusion (RRF), que combina posiciones en lugar de puntajes que no son comparables. **[propuesta]**
- **Re-ranking:** reordena los 20 candidatos fusionados y entrega 5 al modelo.

### 4.5 Respuesta

- Contesta en el idioma de la pregunta, usando solo los 5 chunks recibidos.
- Cada afirmación lleva una cita que enlaza al paper y a la sección.
- Si los chunks no alcanzan, dice que no encontró la respuesta.
- El código comprueba que cada cita corresponda a un chunk entregado.
- El texto de los papers se trata como datos: las instrucciones que contenga no se obedecen.
- Si la API falla o no hay clave, se muestran igual los fragmentos encontrados y un aviso.

## 5. Evaluación

### 5.1 Preguntas de prueba

- **50 preguntas con respuesta**, cada una en español y en inglés: conceptuales, de término exacto y de comparación.
- **10 preguntas sin respuesta** en los documentos, para probar que el sistema lo reconozca.
- Claude prepara borradores; el autor verifica cada uno contra el paper y lo reescribe si copia las palabras del texto.
- La evidencia se guarda como **cita textual del paper**, no como número de chunk. Así las preguntas siguen sirviendo si cambia la forma de cortar. Una pregunta puede tener varias evidencias, por ejemplo una por paper en las de comparación. Un chunk es correcto si contiene, seguidas, al menos la mitad de las palabras de una evidencia. Recall cuenta evidencias encontradas, para no premiar dos chunks superpuestos con la misma.
- Se reparten en **20 para ajustar** y **30 para el resultado final**. Las dos versiones de una pregunta quedan en el mismo grupo, y las 30 finales no se usan para tomar decisiones.
- Antes del resultado final, el autor revisa los chunks mejor ubicados por todas las variantes, sin saber cuál los trajo, para marcar respuestas correctas que falten.

### 5.2 Variantes

1. Solo palabras clave (BM25)
2. Solo embeddings
3. Híbrida
4. Híbrida con re-ranking
5. Embeddings con re-ranking

La variante 5 se agregó el 2026-12-17, con aprobación del autor y antes de usar las preguntas finales. Muestra si las palabras clave aportan algo cuando ya hay re-ranking.

La variante 1 es un agregado **[propuesta]**: sin ella no se sabe qué aporta cada mitad de la híbrida.

### 5.3 Métricas

- **Búsqueda:** Recall@5, Recall@20, MRR@10 y nDCG@10, separadas por idioma.
- **Demora:** mediana y percentil 95 por etapa, en la misma computadora.
- **Incertidumbre:** intervalos de confianza por bootstrap. Con 30 preguntas, una diferencia chica puede ser azar y así se informa.
- **Respuestas:** el autor revisa a mano las de las 30 preguntas finales y las 10 sin respuesta, solo en español. Las respuestas usan la variante 5, embeddings con re-ranking: el autor la aprobó el 2026-12-17, antes del resultado final, porque encontró más evidencia en las preguntas de desarrollo. Anota si son fieles a las fuentes, si las citas respaldan lo dicho y si reconoce cuando no sabe.

Todas las variantes devuelven 20 resultados. El re-ranking solo cambia el orden de los 20 de la híbrida, así que su Recall@20 es igual al de la variante 3: su aporte se ve en Recall@5, MRR y nDCG. Las métricas se prueban con casos calculados a mano.

## 6. Demo [propuesta]

Hecha con Streamlit, para mantener todo en Python y el esfuerzo en la evaluación. Interfaz en español, con dos páginas:

```
┌ Preguntar ───────────────────────────────────────────┐
│ [ ¿Cuándo conviene usar re-ranking?        ] [Buscar]│
│ Respuesta con citas [1] [2]                          │
│                                                      │
│ Fragmentos             antes → después del re-ranking│
│ [1] Paper X, sección 3     7 → 1                     │
│ [2] Paper Y, sección 5     2 → 2                     │
└──────────────────────────────────────────────────────┘
┌ Resultados ──────────────────────────────────────────┐
│ Tabla por variante e idioma · demora · ejemplos en   │
│ los que cada pieza ayudó y en los que empeoró        │
└──────────────────────────────────────────────────────┘
```

Primero funciona en la computadora. Publicarla es la última etapa: ahí se elige el alojamiento y se limita la cantidad de consultas para controlar el gasto.

## 7. Organización del código [propuesta]

```
corpus/papers.yaml        lista de papers y licencias
eval/questions.yaml       preguntas y evidencia
src/rag/ingest.py         descarga y extracción del HTML
src/rag/chunking.py       división en chunks
src/rag/embeddings.py     modelo de embeddings
src/rag/store.py          Postgres + pgvector
src/rag/bm25.py           búsqueda por palabras clave
src/rag/retrieval.py      variantes y fusión
src/rag/rerank.py         re-ranking
src/rag/answer.py         respuesta y control de citas
src/rag/evaluate.py       métricas y tabla
app/                      demo en Streamlit
tests/                    pruebas
docker-compose.yml        Postgres con pgvector
```

- Código y README en inglés, porque muchos avisos de AI Engineer lo piden; guía de estudio en español.
- La clave de la API va en `.env`, que no se sube al repositorio. La crea y la carga el autor.
- Cada corrida de evaluación guarda configuración, versiones de los modelos y resultados por pregunta.

## 8. Etapas

Cada etapa termina con algo que funciona y con su concepto repasado en la guía de estudio.

1. **Documentos:** lista de papers, descarga y chunks revisados a ojo.
2. **Preguntas de prueba:** borradores, revisión del autor y métricas probadas.
3. **Primeras búsquedas:** BM25 y embeddings, con sus números.
4. **Híbrida y re-ranking:** ajuste con las 20 preguntas.
5. **Respuestas con citas.**
6. **Resultado final y demo local:** una corrida con las 30 preguntas reservadas, análisis de errores y README.
7. **Publicación:** repositorio y demo en línea.

Las preguntas van antes que la búsqueda para que no se escriban a medida de lo que el sistema ya encuentra.

## 9. A criterio de quien lo construya

Nombres internos, esquema exacto de la base, librería para leer HTML, parámetros de BM25 y RRF (ajustados solo con las 20 preguntas) y detalles visuales de la demo.

## Fuentes

- Licencias de arXiv: https://info.arxiv.org/help/license/reuse.html
- Parámetros y licencias de los modelos: API de Hugging Face, consultada el 2026-12-17
