# Tanda 5: 10 preguntas para revisar

Reservadas para el **resultado final**: no las pruebes en el buscador.

Abrí el paper, buscá la cita con Ctrl+F y anotá **bien**, **cambiar** (y qué) o **sacar**.

| # | Pregunta | Respuesta corta | Dónde está |
|---|---|---|---|
| q41 | ¿Cuántos documentos correctos y cuántos distractores tiene cada ejemplo de StratRAG? | 2 correctos y 13 distractores, 15 en total. | [StratRAG](https://arxiv.org/abs/2604.22757), sección 1: "2 gold and 13 distractors" |
| q42 | ¿Qué método de búsqueda usa RankLLM si no se elige otro? | BM25, que trae los 100 documentos más relevantes por pregunta. | [RankLLM](https://arxiv.org/abs/2505.19284), sección 4.2: "default retrieval method" |
| q43 | ¿Cómo comprobaron los autores de MIRAGE que las etiquetas automáticas eran confiables? | Con personas que revisaron una muestra de 100 consultas; coincidieron con el modelo en un 95 %. | [MIRAGE](https://arxiv.org/abs/2504.17137), sección 3.5: "human validation" |
| q44 | ¿Para qué usa LegalRAG la estrategia Maximum Marginal Relevance? | Para que los resultados sean relevantes y también variados. | [LegalRAG](https://arxiv.org/abs/2504.16121), sección III-C: "both relevant and diverse" |
| q45 | En las preguntas de varios pasos de SeedRG, ¿qué determina la dificultad del razonamiento? | La estructura del grafo que conecta los datos. | [SeedRG](https://arxiv.org/abs/2605.08838), sección 5.3.2: "governed by graph structure" |
| q46 | ¿Qué costos prácticos agrega la búsqueda a un asistente, frente a responder solo con lo que el modelo sabe? | Más demora, tiempo para construir los índices y espacio para guardarlos. | [Código legal alemán](https://arxiv.org/abs/2605.19806), sección 1: "Chunking introduces tradeoffs" |
| q47 | ¿Por qué un LLM ajustado podría ordenar documentos mejor que un cross-encoder tradicional? | Los autores creen que es porque sabe más sobre el mundo y distingue mejor lo informativo de lo parecido. Es una hipótesis. | [Destilación](https://arxiv.org/abs/2607.11933), sección V-D: "richer world-knowledge" |
| q48 | ¿En qué se fijan para reordenar documentos el sistema financiero jerárquico y el biomédico de BioASQ? | El financiero, en relaciones entre oraciones y en que los números coincidan. El biomédico suma señales como palabras del título, frases clave y entidades. | [Re-ranking jerárquico](https://arxiv.org/abs/2607.27523), sección 4.2.2: "numerical consistency" · [Biomedicina](https://arxiv.org/abs/2608.01468), sección 4.1: "title overlap" |
| q49 | ¿A partir de qué datos existentes se armaron MIRAGE y StratRAG? | MIRAGE, de PopQA, Natural Questions, TriviaQA, IfQA y DROP. StratRAG, de HotpotQA. | [MIRAGE](https://arxiv.org/abs/2504.17137), sección 3.1: "Datasets such as PopQA" · [StratRAG](https://arxiv.org/abs/2604.22757), sección 1: "restructures HotpotQA" |
| q50 | ¿De dónde salen los datos de entrenamiento de E5 y los de Gecko? | E5 junta pares de textos de la web, como Reddit y Wikipedia. Gecko usa datos sintéticos creados por un LLM. | [E5](https://arxiv.org/abs/2212.03533), sección 3: "harvesting heterogeneous" · [Gecko](https://arxiv.org/abs/2403.20327), sección 5: "LLM-generated synthetic dataset" |
