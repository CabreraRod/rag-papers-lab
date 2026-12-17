# Tanda 2: 10 preguntas para revisar

Igual que la primera: abrí el paper, buscá la cita con Ctrl+F y anotá **bien**, **cambiar** (y qué) o **sacar**.

| # | Pregunta | Respuesta corta | Dónde está |
|---|---|---|---|
| q11 | ¿Cuál es el tamaño de chunk ideal para un RAG? | No hay uno: depende de la tarea, del modelo y de las consultas. | [Survey de RAG](https://arxiv.org/abs/2407.13193), sección 3.1.1: "no golden rule" |
| q12 | ¿Para qué agrega E5 los prefijos "query:" y "passage:" a los textos? | Usa un solo modelo para preguntas y pasajes; los prefijos le indican cuál es cuál. | [E5](https://arxiv.org/abs/2212.03533), sección 4.1: "break the symmetry" |
| q13 | Cuando un asistente legal inventa una respuesta, ¿la culpa es siempre del modelo de lenguaje? | No: muchos errores que parecen alucinaciones vienen de una búsqueda que falló. | [Legal RAG Bench](https://arxiv.org/abs/2603.01710), Abstract: "triggered by retrieval failures" |
| q14 | ¿Qué problemas aparecen cuando la respuesta está repartida entre varios fragmentos de un documento? | Cuesta saber a qué se refiere cada mención, distinguir entidades y juntar la evidencia dispersa. | [Re-ranker con contexto](https://arxiv.org/abs/2510.13329), Abstract: "inference across passages" |
| q15 | ¿Qué mide Chunk Coverage? | Qué parte de todos los chunks se recupera al menos una vez con un conjunto de pruebas. | [Cobertura de chunks](https://arxiv.org/abs/2607.18155), Abstract: "retrieved at least once" |
| q16 | ¿Qué se puede configurar en DataMorgana al generar preguntas de prueba? | Las categorías de usuarios y de preguntas, y qué proporción hay de cada una. | [DataMorgana](https://arxiv.org/abs/2501.12789), Abstract: "user and question categories" |
| q17 | Si dos papers tienen embeddings parecidos, ¿podemos asumir que investigan lo mismo? | No: solo entre el 15 y el 21 % de los 10 más cercanos comparte la línea de investigación. | [Auditoría con citas](https://arxiv.org/abs/2605.07158), Abstract: "research agenda" |
| q18 | ¿Cómo se generan los datos de entrenamiento FRet de Gecko? | Un LLM inventa una tarea y una pregunta para un pasaje; después se buscan pasajes cercanos y el LLM los puntúa para elegir ejemplos positivos y negativos. | [Gecko](https://arxiv.org/abs/2403.20327), sección 3.2: "Overview of FRet" |
| q19 | ¿En qué se diferencian DrBoost y CL-DRD al entrenar modelos de búsqueda densa? | DrBoost suma modelos que corrigen los errores de los anteriores. CL-DRD entrena uno con ejemplos cada vez más difíciles, tomados de un re-ranker. | [DrBoost](https://arxiv.org/abs/2112.07771), Abstract: "retrieval mistakes" · [CL-DRD](https://arxiv.org/abs/2204.13679), Abstract: "difficulty level" |
| q20 | ¿Qué encontraron StratRAG y SciRet al comparar la búsqueda híbrida con BM25 y con embeddings por separado? | En los dos, la híbrida funcionó mejor o fue más robusta. | [StratRAG](https://arxiv.org/abs/2604.22757), Abstract: "best overall performance" · [SciRet](https://arxiv.org/abs/2608.03860), Abstract: "more robust" |
