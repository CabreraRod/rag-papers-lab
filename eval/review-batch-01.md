# Tanda 1: 10 preguntas para revisar

Para cada una, abrí el paper, buscá la cita (Ctrl+F con unas pocas palabras) y respondé:

1. ¿La cita responde de verdad la pregunta?
2. ¿La pregunta suena a algo que alguien preguntaría?
3. ¿La respuesta corta dice lo mismo que el paper, sin exagerar?

Anotá **bien**, **cambiar** (y qué) o **sacar**.

| # | Pregunta | Respuesta corta | Dónde está |
|---|---|---|---|
| q01 | ¿Por qué evaluar un RAG con benchmarks conocidos puede dar resultados engañosos? | Porque el modelo ya puede saber muchas respuestas de memoria, sin buscar nada. | [SeedRG](https://arxiv.org/abs/2605.08838), Abstract: "already be answered from an LLM's parametric memory" |
| q02 | ¿Vale la pena pagar el costo de un método de chunking complejo en lugar de uno sencillo? | Pocas veces: los métodos costosos rara vez dan mejoras consistentes. | [Chunking complejo](https://arxiv.org/abs/2608.16586), Abstract y sección 5: "rarely provide consistent gains" |
| q03 | ¿Por qué un re-ranker entrenado con búsquedas web puede empeorar los resultados en textos científicos? | Porque el tipo de texto es distinto al de su entrenamiento, y eso puede pesar más que leer pregunta y pasaje juntos. | [SciRet](https://arxiv.org/abs/2608.03860), Abstract: "domain mismatch can outweigh" |
| q04 | ¿Qué aspectos de calidad mide Ragas cuando no hay respuestas de referencia? | Tres: fidelidad al contexto, relevancia de la respuesta y relevancia del contexto. | [Ragas](https://arxiv.org/abs/2309.15217), sección 3: "three quality aspects" |
| q05 | ¿Cómo decide eRAG si un documento recuperado es relevante? | Le da cada documento por separado al modelo y mide qué tan bien resuelve la tarea con él. | [eRAG](https://arxiv.org/abs/2404.13781), Abstract: "serves as its relevance label" |
| q06 | ¿Para qué sirve la constante k=60 en Reciprocal Rank Fusion? | Evita que los primeros puestos dominen por completo el puntaje combinado. | [RRF y grafos](https://arxiv.org/abs/2609.01617), sección V-C: "smoothing constant" |
| q07 | ¿En qué consiste la técnica de chunking small-to-big? | Busca con bloques chicos y devuelve los bloques grandes que los contienen, con más contexto. | [Buenas prácticas](https://arxiv.org/abs/2407.01219), sección 3.2.2: "Small-sized blocks" |
| q08 | ¿Qué información guarda un InferenceInvocation en RankLLM? | Los detalles de cada llamada al modelo: prompt, respuesta y cantidad de tokens. | [RankLLM](https://arxiv.org/abs/2505.19284), sección 3: "InferenceInvocation objects" |
| q09 | ¿Qué desventajas tienen los idiomas con pocos recursos, tanto al buscar documentos como al elegir qué fuentes citar? | Al buscar, los modelos multilingües sin ajustar rinden menos que uno propio del idioma (caso amárico). Al citar, los modelos prefieren fuentes en inglés si la pregunta está en inglés. | [Amárico](https://arxiv.org/abs/2605.24556), Abstract: "underperforms the strongest monolingual" · [Preferencia de idioma](https://arxiv.org/abs/2509.13930), Abstract: "preferentially cite English sources" |
| q10 | ¿Qué diferencia hay entre cortar un texto por cantidad de tokens y cortarlo por oraciones? | Por tokens es simple, pero puede partir oraciones. Por oraciones conserva mejor el sentido y sigue siendo simple. | [Buenas prácticas](https://arxiv.org/abs/2407.01219), sección 3.2: "Token-level Chunking" |
