# Tanda 3: 10 preguntas para revisar

Son las primeras reservadas para el **resultado final**. No se prueban en el buscador hasta la corrida final.

Igual que antes: abrí el paper, buscá la cita con Ctrl+F y anotá **bien**, **cambiar** (y qué) o **sacar**.

| # | Pregunta | Respuesta corta | Dónde está |
|---|---|---|---|
| q21 | ¿Cuál es la mejor forma de dividir un texto legal para buscar en él? | Respetando su propia estructura, por secciones y subsecciones. | [Código legal alemán](https://arxiv.org/abs/2605.19806), Abstract: "inherent legal structure" |
| q22 | ¿Qué pasa si se comprimen los tokens en las primeras capas de un re-ranker? | La calidad del orden empeora bastante: esas capas captan señales clave de coincidencia. | [Compresión de tokens](https://arxiv.org/abs/2605.20683), sección 5: "early-layer compression" |
| q23 | ¿El re-ranking puede arreglar una búsqueda que no trajo el documento correcto? | No, y a veces agranda el error. Por eso la primera búsqueda tiene que traerlo. | [Búsqueda científica multilingüe](https://arxiv.org/abs/2610.15837), sección 6.1: "amplified dense retrieval errors" |
| q24 | ¿Cómo se pueden descartar documentos poco relevantes sin hacer una llamada extra a un LLM por cada uno? | Comparando los embeddings de la pregunta y de cada documento, y dejando solo los parecidos. | [Compresión de contexto](https://arxiv.org/abs/2409.13385), sección 2.3.2: "EmbeddingsFilter" |
| q25 | ¿Hace falta un modelo comercial como GPT-4 para evaluar las respuestas de un RAG? | No siempre: en ese estudio, dos modelos abiertos y comprimidos rindieron parecido a los comerciales. | [Evaluación liviana](https://arxiv.org/abs/2503.16161), sección 6: "perform similarly" |
| q26 | En la búsqueda híbrida, ¿qué valor de alfa funcionó mejor para ponderar la parte de palabras clave? | 0,3. | [Buenas prácticas](https://arxiv.org/abs/2407.01219), sección 3.4.3: "value of 0.3" |
| q27 | ¿Cómo calcula Deepchecks la métrica Grounded in Context? | Separa la respuesta en afirmaciones, busca pasajes para cada una, revisa si la respaldan y combina los puntajes. | [Deepchecks](https://arxiv.org/abs/2605.14488), sección 4: "Extracting factual statements" |
| q28 | ¿Cuánta memoria adicional necesita Glance para que el modelo que responde también haga el re-ranking? | Unos 0,1 GiB por cada habilidad de decisión. | [Glance](https://arxiv.org/abs/2610.40454), Abstract: "0.1 GiB" |
| q29 | ¿En qué se diferencian LTC y el re-ranker basado en LLaMA 3 para reducir el costo de cómputo? | LTC junta tokens en las capas intermedias del modelo. El otro ajusta LLaMA 3 y lo comprime a 4 bits. | [Compresión de tokens](https://arxiv.org/abs/2605.20683), Abstract: "adaptive token pooling" · [Destilación](https://arxiv.org/abs/2607.11933), Abstract: "4-bit quantization" |
| q30 | ¿Cómo intentan mejorar la búsqueda LegalRAG y el sistema biomédico de BioASQ cuando los primeros resultados son flojos? | LegalRAG revisa la relevancia y reformula la pregunta. El biomédico amplía la pregunta y combina resultados, solo en los casos flojos. | [LegalRAG](https://arxiv.org/abs/2504.16121), sección VI: "relevance check" · [Biomedicina](https://arxiv.org/abs/2608.01468), Abstract: "weak-question recovery" |
