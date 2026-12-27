# Tanda 7: 40 preguntas nuevas para medir la mejora

Sirven para una sola medición: ¿conviene que el re-ranker lea 30 pasajes en vez de 20? Se redactaron a partir de pasajes sorteados al azar, sin ver resultados de búsqueda. Todavía no se buscó ninguna.

En cada una, comprobá que **la cita responda la pregunta** y que **se entienda sin haber leído el paper**. El enlace abre el paper en la cita. Anotá los números de las que no te convenzan: se sacan antes de medir.

### q87. En un RAG multilingüe, ¿los modelos llegan a citar documentos en inglés que no tienen que ver con la pregunta?

*In multilingual RAG, do models end up citing English documents that have nothing to do with the question?*

> models frequently cite English documents even when they are irrelevant to the user query, suggesting that language itself exerts a stronger influence than document relevance

[Linguistic Nepotism: Trading-off Quality for Language Preference in Multilingual RAG](https://arxiv.org/html/2509.13930v3#:~:text=models%20frequently%20cite%20English%20documents%20even%20when%20they%20are%20irrelevant%20to%20the%20user%20query%2C%20suggesting%20that%20language%20itself%20exerts%20a%20stronger%20influence%20than%20document%20relevance)

### q88. Si le paso a Glance los mismos pasajes en otro orden, ¿con qué frecuencia mantiene el mismo resultado en primer lugar?

*If I give Glance the same passages in a different order, how often does it keep the same result in first place?*

> the top-ranked passage is the same as under BM25 order in 91% of cases

[Glance: The Generator Is Its Own Reranker](https://arxiv.org/html/2610.40454v1#:~:text=the%20top%2Dranked%20passage%20is%20the%20same%20as%20under%20BM25%20order%20in%2091%25%20of%20cases)

### q89. En la búsqueda de documentos técnicos de telecomunicaciones, ¿por qué no alcanza con un solo método de recuperación, según los creadores de DocuSearch?

*In telecom technical document search, why is a single retrieval method not enough, according to the makers of DocuSearch?*

> signal incompleteness, where a single retrieval function misses chunks that are relevant in semantic, lexical, and structural senses simultaneously

[Hybrid Retrieval-Augmented Generation with Knowledge Graph Expansion, RRF Fusion, and Per-Chunk Grounded Evaluation for Enterprise Document Search](https://arxiv.org/html/2609.01617v1#:~:text=signal%20incompleteness%2C%20where%20a%20single%20retrieval%20function%20misses%20chunks%20that%20are%20relevant%20in%20semantic%2C%20lexical%2C%20and%20structural%20senses%20simultaneously)

### q90. ¿En qué se diferencia lo que hace HyDE con una consulta de lo que hace TOC?

*How does what HyDE does with a query differ from what TOC does?*

> HyDE [10] generate pseudo-documents from original queries to enhance retrieval, while TOC [18] decomposes queries into subqueries, aggregating the retrieved content for final results

[Searching for Best Practices in Retrieval-Augmented Generation](https://arxiv.org/html/2407.01219v1#:~:text=HyDE%20%5B10%5D%20generate%20pseudo%2Ddocuments%20from%20original%20queries%20to%20enhance%20retrieval%2C%20while%20TOC%20%5B18%5D%20decomposes%20queries%20into%20subqueries%2C%20aggregating%20the%20retrieved%20content%20for%20final%20results)

### q91. ¿Qué propiedad de Deepchecks indica si la respuesta de un RAG contradice sus fuentes?

*Which Deepchecks property tells you whether a RAG answer contradicts its sources?*

> Grounded in Context: Measures that the generated answer is factually consistent with the source of truth, synonymous with faithfulness and adherence to the source of truth.

[Deepchecks: Evaluating Retrieval-Augmented Generation (RAG)](https://arxiv.org/html/2605.14488v1#:~:text=Grounded%20in%20Context%3A%20Measures%20that%20the%20generated%20answer%20is%20factually%20consistent%20with%20the%20source%20of%20truth%2C%20synonymous%20with%20faithfulness%20and%20adherence%20to%20the%20source%20of%20truth.)

### q92. ¿Qué inconveniente práctico tiene usar toda Wikipedia como corpus para evaluar un sistema RAG?

*What is the practical downside of using all of Wikipedia as the corpus for evaluating a RAG system?*

> Indexing such large datasets incurs significant computational costs and introduces substantial delays.

[MIRAGE: A Metric-Intensive Benchmark for Retrieval-Augmented Generation Evaluation](https://arxiv.org/html/2504.17137v1#:~:text=Indexing%20such%20large%20datasets%20incurs%20significant%20computational%20costs%20and%20introduces%20substantial%20delays.)

### q93. ¿Qué se gana al dividir una respuesta generada en afirmaciones sueltas antes de comprobar si es verdadera?

*What is gained by splitting a generated answer into separate claims before checking whether it is true?*

> By breaking the generated answers into smaller units, we can reduce the complexity of evaluating the truthfulness of each individual fact

[Towards Lighter and Robust Evaluation for Retrieval Augmented Generation](https://arxiv.org/html/2503.16161v1#:~:text=By%20breaking%20the%20generated%20answers%20into%20smaller%20units%2C%20we%20can%20reduce%20the%20complexity%20of%20evaluating%20the%20truthfulness%20of%20each%20individual%20fact)

### q94. ¿Con qué tipo de temas o preguntas médicas suelen traer fragmentos poco útiles los buscadores biomédicos?

*For what kinds of medical topics or questions do biomedical search systems tend to bring back unhelpful snippets?*

> Biomedical retrieval pipelines frequently produce noisy or weakly relevant snippets, especially for rare diseases, complex relationships, or multi-hop questions

[Retrieval Augmented Biomedical Question Answering with Weak Question Recovery and Neural Reranking for BioASQ Task 14b](https://arxiv.org/html/2608.01468v1#:~:text=Biomedical%20retrieval%20pipelines%20frequently%20produce%20noisy%20or%20weakly%20relevant%20snippets%2C%20especially%20for%20rare%20diseases%2C%20complex%20relationships%2C%20or%20multi%2Dhop%20questions)

### q95. ¿Cómo aprovecha un agente basado en LLM su memoria externa cuando le llega una tarea nueva?

*How does an LLM agent make use of its external memory when a new task comes in?*

> When faced with a query or a task, the agent retrieves relevant memory items and integrates them into the generation process of the LLM

[Retrieval-Augmented Generation for Natural Language Processing: A Survey](https://arxiv.org/html/2407.13193v4#:~:text=When%20faced%20with%20a%20query%20or%20a%20task%2C%20the%20agent%20retrieves%20relevant%20memory%20items%20and%20integrates%20them%20into%20the%20generation%20process%20of%20the%20LLM)

### q96. ¿En qué capa de LLaMA-3.1 8B se define el formato de salida cuando el modelo elige qué documento citar en un RAG multilingüe?

*At which layer does LLaMA-3.1 8B settle its output format when choosing which document to cite in multilingual RAG?*

> Layer 22 marks a sharp peak for both correct and incorrect predictions, suggesting this is the stage where the model settles on the output format

[Linguistic Nepotism: Trading-off Quality for Language Preference in Multilingual RAG](https://arxiv.org/html/2509.13930v3#:~:text=Layer%2022%20marks%20a%20sharp%20peak%20for%20both%20correct%20and%20incorrect%20predictions%2C%20suggesting%20this%20is%20the%20stage%20where%20the%20model%20settles%20on%20the%20output%20format)

### q97. ¿Cómo se establecen en el benchmark MIRAGE el peor y el mejor rendimiento esperable de un sistema RAG?

*How does the MIRAGE benchmark establish the worst and best performance to expect from a RAG system?*

> the base and oracle settings serve as the lower and upper performance bounds, respectively, for each system

[MIRAGE: A Metric-Intensive Benchmark for Retrieval-Augmented Generation Evaluation](https://arxiv.org/html/2504.17137v1#:~:text=the%20base%20and%20oracle%20settings%20serve%20as%20the%20lower%20and%20upper%20performance%20bounds%2C%20respectively%2C%20for%20each%20system)

### q98. ¿Qué tipos de modelos de búsqueda se entrenaron solo para amárico al compararlos con los codificadores multilingües?

*Which types of search models were trained specifically for Amharic only, to compare against multilingual encoders?*

> We train monolingual Amharic retrievers across four paradigms: dense bi-encoders (Reimers and Gurevych, 2019), late-interaction retrievers (Khattab and Zaharia, 2020), learned sparse retrievers (Formal et al., 2021), and cross-encoder re-rankers

[The Multilingual Curse at the Retrieval Layer: Evidence from Amharic](https://arxiv.org/html/2605.24556v1#:~:text=We%20train%20monolingual%20Amharic%20retrievers%20across%20four%20paradigms%3A%20dense%20bi%2Dencoders%20%28Reimers%20and%20Gurevych%2C%202019%29%2C%20late%2Dinteraction%20retrievers%20%28Khattab%20and%20Zaharia%2C%202020%29%2C%20learned%20sparse%20retrievers%20%28Formal%20et%20al.%2C%202021%29%2C%20and%20cross%2Dencoder%20re%2Drankers)

### q99. ¿Por qué un sistema RAG puede responder mal aunque haya recuperado los documentos correctos?

*Why can a RAG system answer poorly even though it retrieved the right documents?*

> when retrieving relevant documents, the important information may be buried in a large amount of irrelevant text, leading to inefficient and poor responses

[Contextual Compression in Retrieval-Augmented Generation for Large Language Models: A Survey](https://arxiv.org/html/2409.13385v2#:~:text=when%20retrieving%20relevant%20documents%2C%20the%20important%20information%20may%20be%20buried%20in%20a%20large%20amount%20of%20irrelevant%20text%2C%20leading%20to%20inefficient%20and%20poor%20responses)

### q100. ¿Cómo le va al reranker italiano Setaccio frente a otros modelos de tamaño parecido, incluidos los que ya existían solo para italiano?

*How does the Italian reranker Setaccio do against other models of similar size, including the earlier Italian-only ones?*

> Setaccio has a higher public mean than every other model up to about 300M parameters, including the two existing monolingual Italian cross-encoders, and is significantly better than them on most benchmarks

[Nostrano: Native Italian Retrieval Data and a Compact Reranker Trained on It](https://arxiv.org/html/2612.08384v1#:~:text=Setaccio%20has%20a%20higher%20public%20mean%20than%20every%20other%20model%20up%20to%20about%20300M%20parameters%2C%20including%20the%20two%20existing%20monolingual%20Italian%20cross%2Dencoders%2C%20and%20is%20significantly%20better%20than%20them%20on%20most%20benchmarks)

### q101. ¿Cómo funciona dividir un documento en fragmentos después de calcular los embeddings, y qué se gana con eso?

*How does splitting a document into chunks after computing embeddings work, and what do you gain from it?*

> post-embedding chunking (also called contextualized chunking) [5] embeds entire documents first using long-context embedding models (thus preserving global context within individual chunk representations) before pooling token embeddings to form a final embedding.

[Beyond Chunk-Then-Embed: A Comprehensive Taxonomy and Evaluation of Document Chunking Strategies for Information Retrieval](https://arxiv.org/html/2602.16974v1#:~:text=post%2Dembedding%20chunking%20%28also%20called%20contextualized%20chunking%29%20%5B5%5D%20embeds%20entire%20documents%20first%20using%20long%2Dcontext%20embedding%20models%20%28thus%20preserving%20global%20context%20within%20individual%20chunk%20representations%29%20before%20pooling%20token%20embeddings%20to%20form%20a%20final%20embedding.)

### q102. Si armo una base vectorial para responder preguntas con RAG, ¿qué conviene indexar y qué conviene guardar como contenido asociado?

*If I build a vector database for question answering with RAG, what should I index and what should I save as the associated content?*

> the naive but effective way is to store the question embedding as the key and question-answer pairs as the value

[Retrieval-Augmented Generation for Natural Language Processing: A Survey](https://arxiv.org/html/2407.13193v4#:~:text=the%20naive%20but%20effective%20way%20is%20to%20store%20the%20question%20embedding%20as%20the%20key%20and%20question%2Danswer%20pairs%20as%20the%20value)

### q103. ¿Qué pasa con el reranker EBCAR si se le quita la información sobre el documento de origen y la posición de cada pasaje?

*What happens to the EBCAR reranker if you take away the information about each passage's source document and position?*

> Removing positional information (w/o Pos), which includes document ID embeddings and passage position encodings, leads to notable performance degradation, particularly on datasets like Insurance

[Embedding-Based Context-Aware Reranker](https://arxiv.org/html/2510.13329v2#:~:text=Removing%20positional%20information%20%28w%2Fo%20Pos%29%2C%20which%20includes%20document%20ID%20embeddings%20and%20passage%20position%20encodings%2C%20leads%20to%20notable%20performance%20degradation%2C%20particularly%20on%20datasets%20like%20Insurance)

### q104. ¿Cómo logra Glance reordenar pasajes y responder la pregunta sin cargar dos modelos distintos?

*How does Glance manage to rerank passages and answer the question without loading two separate models?*

> one bf16 copy of the 9B backbone serves both roles: Glance reranks with the decision adapter on, then the same backbone answers greedily

[Glance: The Generator Is Its Own Reranker](https://arxiv.org/html/2610.40454v1#:~:text=one%20bf16%20copy%20of%20the%209B%20backbone%20serves%20both%20roles%3A%20Glance%20reranks%20with%20the%20decision%20adapter%20on%2C%20then%20the%20same%20backbone%20answers%20greedily)

### q105. ¿Qué condición usan Prompagator y ARES para decidir si conservan una pregunta sintética?

*What check do Prompagator and ARES use to decide whether a synthetic question is worth keeping?*

> keeping generated pairs only if the associated document appears on top of the result list when the question is submitted as a query to a given IR system

[Generating Diverse Q&A Benchmarks for RAG Evaluation with DataMorgana](https://arxiv.org/html/2501.12789v1#:~:text=keeping%20generated%20pairs%20only%20if%20the%20associated%20document%20appears%20on%20top%20of%20the%20result%20list%20when%20the%20question%20is%20submitted%20as%20a%20query%20to%20a%20given%20IR%20system)

### q106. En un RAG financiero, ¿para qué sirve pasar las tablas de Markdown a JSON antes de buscar?

*In a financial RAG system, what is the point of turning Markdown tables into JSON before searching?*

> deterministically convert Markdown tables to JSON so that numeric values stay bound to their headers — producing measurable gains in retrieval quality without introducing LLM-induced hallucinations during preprocessing

[Hierarchical Reranking for Scalable Financial RAG System](https://arxiv.org/html/2607.27523v1#:~:text=deterministically%20convert%20Markdown%20tables%20to%20JSON%20so%20that%20numeric%20values%20stay%20bound%20to%20their%20headers%20%E2%80%94%20producing%20measurable%20gains%20in%20retrieval%20quality%20without%20introducing%20LLM%2Dinduced%20hallucinations%20during%20preprocessing)

### q107. ¿Qué riesgo tiene cortar los documentos siempre cada cierto número de tokens?

*What is the risk of always cutting documents every set number of tokens?*

> While highly efficient, it can arbitrarily split coherent sentences or concepts, potentially degrading embedding quality

[Beyond Chunk-Then-Embed: A Comprehensive Taxonomy and Evaluation of Document Chunking Strategies for Information Retrieval](https://arxiv.org/html/2602.16974v1#:~:text=While%20highly%20efficient%2C%20it%20can%20arbitrarily%20split%20coherent%20sentences%20or%20concepts%2C%20potentially%20degrading%20embedding%20quality)

### q108. ¿Por qué un reranker basado en embeddings como EBCAR a veces queda por detrás de los que usan un LLM?

*Why does an embedding-based reranker like EBCAR sometimes fall behind those that use an LLM?*

> since each passage is compressed into a fixed-size embedding, some fine-grained information may be lost, a limitation not shared by LLM rerankers that directly process the full text of each passage

[Embedding-Based Context-Aware Reranker](https://arxiv.org/html/2510.13329v2#:~:text=since%20each%20passage%20is%20compressed%20into%20a%20fixed%2Dsize%20embedding%2C%20some%20fine%2Dgrained%20information%20may%20be%20lost%2C%20a%20limitation%20not%20shared%20by%20LLM%20rerankers%20that%20directly%20process%20the%20full%20text%20of%20each%20passage)

### q109. ¿Por qué MS MARCO y BEIR no sirven para saber si un reranker combina información de varios pasajes?

*Why are MS MARCO and BEIR a poor test of whether a reranker can combine information from several passages?*

> they predominantly feature self-contained passages that independently provide sufficient information to answer a query

[Embedding-Based Context-Aware Reranker](https://arxiv.org/html/2510.13329v2#:~:text=they%20predominantly%20feature%20self%2Dcontained%20passages%20that%20independently%20provide%20sufficient%20information%20to%20answer%20a%20query)

### q110. ¿Alcanza con entrenar embeddings con pares de artículos que se citan, como SPECTER2, para que los vecinos reflejen las comunidades de citas?

*Is training embeddings on pairs of papers that cite each other, as SPECTER2 does, enough for neighbors to reflect citation communities?*

> Training-time proximity on a subset of citations does not, on its own, produce cosine neighborhoods that match a carefully constructed citation partition.

[Topic Is Not Agenda: A Citation-Community Audit of Text Embeddings](https://arxiv.org/html/2605.07158v1#:~:text=Training%2Dtime%20proximity%20on%20a%20subset%20of%20citations%20does%20not%2C%20on%20its%20own%2C%20produce%20cosine%20neighborhoods%20that%20match%20a%20carefully%20constructed%20citation%20partition.)

### q111. ¿Qué pasa al comparar sistemas RAG con preguntas que el LLM ya sabe contestar de memoria?

*What happens when you compare RAG systems using questions the LLM already knows by heart?*

> When benchmarks can be solved from parametric memory, performance is dominated by the underlying model rather than the retriever, collapsing the observable differences between systems.

[Generating Leakage-Free Benchmarks for Robust RAG Evaluation](https://arxiv.org/html/2605.08838v1#:~:text=When%20benchmarks%20can%20be%20solved%20from%20parametric%20memory%2C%20performance%20is%20dominated%20by%20the%20underlying%20model%20rather%20than%20the%20retriever%2C%20collapsing%20the%20observable%20differences%20between%20systems.)

### q112. Cuando un LLM actúa como juez de la relevancia del contexto recuperado, ¿qué mide exactamente y cómo lo calcula?

*When an LLM judges the relevance of retrieved context, what exactly does it measure and how is it computed?*

> Context relevance assessment measures the proportion of retrieved documents actually needed to answer the query, calculated through LLM-based sentence-level necessity analysis

[Deepchecks: Evaluating Retrieval-Augmented Generation (RAG)](https://arxiv.org/html/2605.14488v1#:~:text=Context%20relevance%20assessment%20measures%20the%20proportion%20of%20retrieved%20documents%20actually%20needed%20to%20answer%20the%20query%2C%20calculated%20through%20LLM%2Dbased%20sentence%2Dlevel%20necessity%20analysis)

### q113. ¿Por qué es difícil encontrar el artículo científico del que habla una publicación en redes sociales?

*Why is it hard to find the scientific article that a social media post is talking about?*

> The task is particularly challenging because social media claims are often short, noisy, paraphrased, and semantically incomplete.

[KhyontekAI at CheckThat! 2026: Multilingual Dense Retrieval and Cross-Encoder Reranking for Scientific Web Claims](https://arxiv.org/html/2610.15837v1#:~:text=The%20task%20is%20particularly%20challenging%20because%20social%20media%20claims%20are%20often%20short%2C%20noisy%2C%20paraphrased%2C%20and%20semantically%20incomplete.)

### q114. ¿Es mejor pasarle al LLM cinco fragmentos en lugar de tres, o puede empeorar las respuestas?

*Is it better to give the LLM five chunks instead of three, or can that make answers worse?*

> advancing to Top-5 retrieval often introduces additional noise, leading to performance degradation in some configurations

[MIRAGE: A Metric-Intensive Benchmark for Retrieval-Augmented Generation Evaluation](https://arxiv.org/html/2504.17137v1#:~:text=advancing%20to%20Top%2D5%20retrieval%20often%20introduces%20additional%20noise%2C%20leading%20to%20performance%20degradation%20in%20some%20configurations)

### q115. Al crear los datos sintéticos FRet para Gecko, ¿cómo se consigue que el LLM invente consultas variadas?

*When creating the synthetic FRet data for Gecko, how is the LLM made to come up with varied queries?*

> by adding many diverse task descriptions in the prompt, we encourage the LLM to generate more diverse task descriptions and therefore more diverse queries

[Gecko: Versatile Text Embeddings Distilled from Large Language Models](https://arxiv.org/html/2403.20327v1#:~:text=by%20adding%20many%20diverse%20task%20descriptions%20in%20the%20prompt%2C%20we%20encourage%20the%20LLM%20to%20generate%20more%20diverse%20task%20descriptions%20and%20therefore%20more%20diverse%20queries)

### q116. Para evaluar respuestas de RAG con un LLM que las divide en afirmaciones simples, ¿qué hace falta después de clasificar esas afirmaciones para llegar a un puntaje?

*When an LLM evaluates RAG answers by splitting them into simple claims, what is needed after those claims are classified to arrive at a score?*

> The third one is the parser P, which extracts the classified statements to calculate the final score

[Towards Lighter and Robust Evaluation for Retrieval Augmented Generation](https://arxiv.org/html/2503.16161v1#:~:text=The%20third%20one%20is%20the%20parser%20P%2C%20which%20extracts%20the%20classified%20statements%20to%20calculate%20the%20final%20score)

### q117. Al usar GPT-4o-mini para reordenar resultados, ¿con qué frecuencia se olvida de incluir algunos de los candidatos?

*When GPT-4o-mini is used to rerank results, how often does it leave out some of the candidates?*

> between 28% to 75% of GPT4o-mini responses have missing candidate ids

[RankLLM: A Python Package for Reranking with LLMs](https://arxiv.org/html/2505.19284v1#:~:text=between%2028%25%20to%2075%25%20of%20GPT4o%2Dmini%20responses%20have%20missing%20candidate%20ids)

### q118. Si mis pruebas de un RAG de conocimiento general solo tocan una pequeña parte de los fragmentos del corpus, ¿significa que son insuficientes?

*If my tests for a general-knowledge RAG only touch a small share of the chunks in the corpus, does that mean they are insufficient?*

> In open-knowledge tasks, where an LLM can often answer queries correctly without relying on retrieved documents, low coverage does not necessarily indicate inadequate testing, and full coverage is neither required nor expected.

[Testing Retrieval-Augmented Generation Systems with Chunk Coverage](https://arxiv.org/html/2607.18155v1#:~:text=In%20open%2Dknowledge%20tasks%2C%20where%20an%20LLM%20can%20often%20answer%20queries%20correctly%20without%20relying%20on%20retrieved%20documents%2C%20low%20coverage%20does%20not%20necessarily%20indicate%20inadequate%20testing%2C%20and%20full%20coverage%20is%20neither%20required%20nor%20expected.)

### q119. Cuando un LLM hace de juez, ¿en qué se diferencia comparar respuestas de a dos de puntuar una sola?

*When an LLM acts as a judge, how does comparing answers in pairs differ from rating a single one?*

> pairwise comparison, the model receives a question and two answers and is asked to choose the better one. For pointwise scoring, the model is given a single answer and is asked to assign a score

[Towards Lighter and Robust Evaluation for Retrieval Augmented Generation](https://arxiv.org/html/2503.16161v1#:~:text=pairwise%20comparison%2C%20the%20model%20receives%20a%20question%20and%20two%20answers%20and%20is%20asked%20to%20choose%20the%20better%20one.%20For%20pointwise%20scoring%2C%20the%20model%20is%20given%20a%20single%20answer%20and%20is%20asked%20to%20assign%20a%20score)

### q120. ¿Durante cuántas épocas y con qué tamaño de lote efectivo se ajustaron embeddinggemma-300m y harrier-oss-v1-270m para amárico?

*For how many epochs and with what effective batch size were embeddinggemma-300m and harrier-oss-v1-270m fine-tuned for Amharic?*

> Both models are trained for 6 epochs with batch size 32 and 4 gradient accumulation steps, giving an effective batch size of 128

[The Multilingual Curse at the Retrieval Layer: Evidence from Amharic](https://arxiv.org/html/2605.24556v1#:~:text=Both%20models%20are%20trained%20for%206%20epochs%20with%20batch%20size%2032%20and%204%20gradient%20accumulation%20steps%2C%20giving%20an%20effective%20batch%20size%20of%20128)

### q121. ¿Qué partes de Glance se entrenan para que el modelo tome decisiones y cuáles quedan fijas?

*Which parts of Glance are trained so the model can make decisions, and which stay fixed?*

> The head and a rank-16 LoRA [9] adapter are the only trained parameters; the backbone is frozen.

[Glance: The Generator Is Its Own Reranker](https://arxiv.org/html/2610.40454v1#:~:text=The%20head%20and%20a%20rank%2D16%20LoRA%20%5B9%5D%20adapter%20are%20the%20only%20trained%20parameters%3B%20the%20backbone%20is%20frozen.)

### q122. ¿Por qué se critica que LegalBench y LegalBench-RAG no ponen realmente a prueba el razonamiento jurídico de los modelos?

*Why are LegalBench and LegalBench-RAG criticized for not really testing the legal reasoning of models?*

> the vast majority of their data is in fact comprised of low-value, relatively trivial text classification and sentiment analysis tasks requiring simple yes or no answers

[Legal RAG Bench: an end-to-end benchmark for legal RAG](https://arxiv.org/html/2603.01710v1#:~:text=the%20vast%20majority%20of%20their%20data%20is%20in%20fact%20comprised%20of%20low%2Dvalue%2C%20relatively%20trivial%20text%20classification%20and%20sentiment%20analysis%20tasks%20requiring%20simple%20yes%20or%20no%20answers)

### q123. En Legal RAG Bench, ¿qué modelo alucina menos en promedio, Gemini 3.1 Pro o GPT-5.2, y con qué tasas?

*On Legal RAG Bench, which model hallucinates less on average, Gemini 3.1 Pro or GPT-5.2, and at what rates?*

> Gemini 3.1 Pro having an average hallucination rate of 5.7% and GPT-5.2 having a rate of 11.3%

[Legal RAG Bench: an end-to-end benchmark for legal RAG](https://arxiv.org/html/2603.01710v1#:~:text=Gemini%203.1%20Pro%20having%20an%20average%20hallucination%20rate%20of%205.7%25%20and%20GPT%2D5.2%20having%20a%20rate%20of%2011.3%25)

### q124. Además de preguntas y respuestas de foros, ¿qué pares de texto sacados de la web se usaron en la etapa previa al ajuste fino de Gecko?

*Besides forum questions and answers, what text pairs taken from the web were used in the stage before Gecko's fine-tuning?*

> we crawl a corpus of title-body text pairs from the Web, which can be found from almost every website as naturally occurring pairs

[Gecko: Versatile Text Embeddings Distilled from Large Language Models](https://arxiv.org/html/2403.20327v1#:~:text=we%20crawl%20a%20corpus%20of%20title%2Dbody%20text%20pairs%20from%20the%20Web%2C%20which%20can%20be%20found%20from%20almost%20every%20website%20as%20naturally%20occurring%20pairs)

### q125. En DrBoost, ¿vale la pena aprender cuánto pesa cada modelo débil o alcanza con darles a todos el mismo peso?

*In DrBoost, is it worth learning how much each weak model counts, or is giving them all the same weight enough?*

> using development data, however this did not significantly improve results over simply setting them all to 1

[Boosted Dense Retriever](https://arxiv.org/html/2112.07771v1#:~:text=using%20development%20data%2C%20however%20this%20did%20not%20significantly%20improve%20results%20over%20simply%20setting%20them%20all%20to%201)

### q126. Entre monoT5, RankLLaMA y TILDEv2, ¿cuál conviene para reordenar resultados si busco la mejor calidad y cuál si quiero la mayor velocidad?

*Among monoT5, RankLLaMA and TILDEv2, which reranker should I pick for the best quality and which for the most speed?*

> RankLLaMA is suitable for achieving the best performance, while TILDEv2 is ideal for the quickest experience on a fixed collection

[Searching for Best Practices in Retrieval-Augmented Generation](https://arxiv.org/html/2407.01219v1#:~:text=RankLLaMA%20is%20suitable%20for%20achieving%20the%20best%20performance%2C%20while%20TILDEv2%20is%20ideal%20for%20the%20quickest%20experience%20on%20a%20fixed%20collection)
