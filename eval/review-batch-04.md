# Tanda 4: 10 preguntas para revisar

Reservadas para el **resultado final**: no las pruebes en el buscador.

Abrí el paper, buscá la cita con Ctrl+F y anotá **bien**, **cambiar** (y qué) o **sacar**.

| # | Pregunta | Respuesta corta | Dónde está |
|---|---|---|---|
| q31 | ¿Por qué conviene usar embeddings compactos cuando la búsqueda es aproximada? | Porque los de muchas dimensiones rinden mal con índices como IVF. | [DrBoost](https://arxiv.org/abs/2112.07771), sección 4.2: "curse of dimensionality" |
| q32 | ¿Sirve DrBoost para buscar en temas distintos a los de su entrenamiento? | No especialmente; los autores sugieren combinarlo con otros métodos. | [DrBoost](https://arxiv.org/abs/2112.07771), sección 5.3: "cross-domain transfer" |
| q33 | ¿Cómo decide E5 qué pares de textos conservar al limpiar sus datos de entrenamiento? | Entrena un modelo con los datos ruidosos y conserva un par solo si queda entre los primeros al compararlo con pasajes al azar. | [E5](https://arxiv.org/abs/2212.03533), sección 3: "Consistency-based filter" |
| q34 | ¿Cuánto coincidieron entre sí las personas que anotaron WikiEval? | Cerca del 95 % en fidelidad y relevancia del contexto, y del 90 % en relevancia de la respuesta. | [Ragas](https://arxiv.org/abs/2309.15217), sección 4: "two annotators agreed" |
| q35 | ¿Cuál es la principal dificultad al crear el índice de una base vectorial? | Equilibrar la calidad de la búsqueda con su velocidad. | [Survey de RAG](https://arxiv.org/abs/2407.13193), sección 3.1.3: "key challenge of indexing" |
| q36 | ¿Qué se le exige al modelo que redacta las respuestas en un RAG, además de escribir bien? | Manejar contextos largos y con ruido, usar lo recuperado en vez de su memoria y, si se puede, citar fuentes. | [Survey de RAG](https://arxiv.org/abs/2407.13193), sección 5: "must not only be fluent" |
| q37 | ¿Qué tipos de compresores entrena RECOMP? | Dos: uno extractivo, que deja las oraciones más pertinentes, y uno abstractivo, que redacta un resumen. | [Compresión de contexto](https://arxiv.org/abs/2409.13385), sección 2.2.4: "Extractive Compressor" |
| q38 | ¿Por qué dividir un documento en afirmaciones sueltas puede empeorar la búsqueda? | Porque quedan chunks muy chicos que pierden el contexto del documento. | [Taxonomía de chunking](https://arxiv.org/abs/2602.16974), sección 4.2: "Proposition-based segmentation consistently underperforms" |
| q39 | ¿Alcanza con probar un RAG sobre pocos documentos para saber cómo va a funcionar con muchos? | No: algunos comportamientos cambian al crecer, así que son pruebas de desarrollo y no evidencia final. | [SciRet](https://arxiv.org/abs/2608.03860), sección 5: "Small-scale experiments" |
| q40 | ¿Qué desventaja tiene hacer el re-ranking en varias etapas? | Suma costo de cómputo frente a hacerlo en una sola. | [Re-ranking jerárquico](https://arxiv.org/abs/2607.27523), sección 6.2: "additional computational overhead" |
