// Every word the page shows, in both languages. `data-word` in index.html names one of these.
import { CANDIDATES, SHOWN } from "./engine.js";

export const MODEL_MB = 38; // each of the two models

const rules = new Intl.PluralRules("en", { type: "ordinal" });
const SUFFIX = { one: "st", two: "nd", few: "rd", other: "th" };
const formats = (locale) => ({
  number: (n) => n.toLocaleString(locale, { useGrouping: "always" }),
  decimal: (n, digits = 2) => n.toLocaleString(locale, { minimumFractionDigits: digits, maximumFractionDigits: digits }),
});
const en = formats("en");
const es = formats("es-AR");
const ordinal = (n) => `${en.number(n)}${SUFFIX[rules.select(n)]}`;

export const WORDS = {
  en: {
    ...en,
    title: "RAG Papers Lab: how deep does search bury the answer?",
    otherLanguage: "Español",
    menu: "Main",
    tryLink: "Try a question",
    resultsLink: "Results",
    codeLink: "Code",
    heading: "How deep does search bury the answer?",
    opening: "An assistant that answers from documents can only use what its search brings up. I built that search from its parts and gave it 30 questions with a known answer. Each dot is one of those answers: pick one and follow it down.",

    chart: "Where each step ranked the right passage",
    askedIn: "Question in",
    languages: { en: "English", es: "Spanish" },
    previous: "Previous question",
    next: "Next question",
    position: (n, total) => `Question ${n} of ${total}`,
    answerIn: "The answer is in ",
    returned: "The five passages it returned",
    instead: "What came up instead",
    rightPassage: "right passage",
    abstract: "abstract",
    and: " and ",
    steps: { bm25: "Keywords", dense: "Meaning", hybrid: "Fused", hybrid_rerank: "Re-ranked" },
    narrowSteps: {},
    methods: { bm25: "BM25", dense: "embeddings", hybrid: "RRF", hybrid_rerank: "cross-encoder" },
    zones: [["Top 5", "an answer uses it"], ["Top 20", "the re-ranker reads it"], ["Deeper", "nobody reads it"]],
    noWord: "no word",
    noSharedWord: "no shared word",
    cut: "cut",
    cutFromList: "cut from the list",
    outcome: (language, { top, low, lost }) => `Asked in ${{ en: "English", es: "Spanish" }[language]}: ${top} question${top === 1 ? "" : "s"} ended with a right passage in the top ${SHOWN}, ${low} between ${SHOWN + 1} and ${CANDIDATES}, and ${lost} had every right passage cut before re-ranking.`,
    story: {
      unshared: (rank, total) => `No right passage shares a word with the question. By meaning, the best one came ${ordinal(rank)} of ${en.number(total)}.`,
      both: (keywords, meaning) => `Keywords put a right passage ${ordinal(keywords)} and meaning ${ordinal(meaning)}.`,
      dropped: `Fusion favours passages both lists rank high, so it missed the last of the ${CANDIDATES} places. The re-ranker never read it.`,
      limit: `Only ${CANDIDATES} passages move on, so the re-ranker never read it.`,
      kept: (rank) => `Fused ${ordinal(rank)}, and the re-ranker left it there`,
      moved: (from, to) => `Fused ${ordinal(from)}, then the re-ranker ${to < from ? "raised" : "lowered"} it to ${ordinal(to)}`,
      outside: `, outside the ${SHOWN} an answer would use`,
    },

    finding: ({ cut, missed }) => `${cut} of ${missed} misses happened before the re-ranker read a word`,
    findingText: ({ searches, missed, cut, unfound, dropped }) => [
      `Across both languages, ${missed} of ${searches} searches left every right passage out of the top ${SHOWN}. In ${cut} of them none made the list of ${CANDIDATES}, so no re-ranker could have saved it.`,
      `The answer was always in the index. In ${unfound} of the ${cut}, neither keywords nor meaning had it in its top ${CANDIDATES}. In the other ${dropped}, one of them did and fusion dropped it.`,
    ],
    asTable: "All 30 questions as a table",
    question: "Question",

    tryHeading: "Try your own question",
    tryText: "The same search runs here, on your device. Nothing you type is sent anywhere. The papers are in English; you can ask in Spanish too. Search always returns something, even when no paper has the answer.",
    askLabel: "Your question about RAG",
    askExample: "What is the ideal chunk size?",
    searchButton: "Search",
    offer: (found) => `${found ? "" : "No passage shares a word with your question. "}To also search by meaning and re-rank, load the two language models once.`,
    load: `Load models (${MODEL_MB * 2 + 1} MB)`,
    again: "Try again",
    showAll: `Show all ${CANDIDATES}`,
    whole: "Read the whole passage",
    below: `below ${CANDIDATES}`,
    unread: "Not read yet",
    progress: {
      found: () => "Showing keyword matches.",
      nothing: () => "No keyword matches.",
      searching: () => "Searching by meaning…",
      loadingMeaning: (mb) => `Loading the meaning model: ${mb} of ${MODEL_MB} MB`,
      loadingReranker: (mb) => `Loading the re-ranker: ${mb} of ${MODEL_MB} MB`,
      fused: () => "Fused. Starting the re-ranker…",
      reading: (n, total) => `The re-ranker has read ${n} of ${total}`,
      done: (total) => `Done: found by keywords and meaning, fused, then all ${total} read by the re-ranker.`,
      failed: () => "The models could not be loaded. The results so far are still valid.",
    },

    stepsHeading: "What each step is worth",
    stepsText: "nDCG@10 is 1 when the right passages come first, and 0 when none is in the top 10. The 95% interval comes from 30 questions: where two overlap widely, the difference may be chance.",
    columns: ["Search", "Asked in", "nDCG@10, from 0 to 1", "Score", "95% interval", "Time per question"],
    variants: {
      bm25: ["Keywords", "BM25"],
      dense: ["Meaning", "embeddings"],
      hybrid: ["Fused", "both lists, RRF"],
      dense_rerank: ["Meaning, re-ranked", "no keywords"],
      hybrid_rerank: ["Fused, re-ranked", "the full search"],
    },
    range: (low, high) => `${low} to ${high}`,
    instant: "under 10 ms",
    paired: (mean, low, high) => `Compared question by question, the full search beats meaning alone by ${mean} (95% interval ${low} to ${high}, both languages together). It is the only variant whose interval stays clear of zero, and it costs seconds instead of a tenth of one, on a laptop CPU.`,

    limitsHeading: "Read this before trusting the numbers",
    limitFew: "30 questions is few. The settings were frozen before these were ever searched, and the published run happened once.",
    limitLabels: "Claude drafted the questions from the papers and screened for missing labels. I checked them, without a second reviewer. A passage counts as right when it holds a labelled quote, so some good passages may be marked wrong.",
    limitBest: "When several passages hold the answer, each step shows the one it placed best. It is not always the same one.",
    limitDeep: "Ranks below 20 were computed after the published run, to explain its failures. No setting was changed because of them.",
    limitModels: "Your browser runs smaller copies of the models: 8-bit weights and 40,000 word pieces of the original 250,000. In 58 of 60 test searches by meaning they left the right passage in the same zone as the published run.",
    github: "Read the code, the method and every run on GitHub",
    builtBy: "Built by",
    builtWith: "with Claude Code. The code is MIT.",
    papersHeading: "The 38 papers and their licenses",
    papersText: "Passages are cleaned text split from the papers below, each under the license shown.",
    broken: "The data could not be loaded. Reload the page to try again.",
  },

  es: {
    ...es,
    title: "RAG Papers Lab: ¿a qué profundidad queda la respuesta?",
    otherLanguage: "English",
    menu: "Principal",
    tryLink: "Probar una pregunta",
    resultsLink: "Resultados",
    codeLink: "Código",
    heading: "¿A qué profundidad queda la respuesta?",
    opening: "Un asistente que responde a partir de documentos solo puede usar lo que su búsqueda encuentra. Construí esa búsqueda pieza por pieza y le hice 30 preguntas con respuesta conocida. Cada punto es una de esas respuestas: al elegirlo, se ve hasta dónde cae.",

    chart: "En qué puesto dejó cada paso al pasaje correcto",
    askedIn: "Pregunta en",
    languages: { en: "Inglés", es: "Español" },
    previous: "Pregunta anterior",
    next: "Pregunta siguiente",
    position: (n, total) => `Pregunta ${n} de ${total}`,
    answerIn: "La respuesta está en ",
    returned: "Los cinco pasajes que devolvió",
    instead: "Qué apareció en su lugar",
    rightPassage: "pasaje correcto",
    abstract: "resumen",
    and: " y ",
    steps: { bm25: "Palabras clave", dense: "Significado", hybrid: "Fusión", hybrid_rerank: "Re-ranking" },
    narrowSteps: { bm25: "Palabras" },
    methods: { bm25: "BM25", dense: "embeddings", hybrid: "RRF", hybrid_rerank: "cross-encoder" },
    zones: [["Top 5", "la respuesta lo usa"], ["Top 20", "el re-ranker lo lee"], ["Fondo", "nadie lo lee"]],
    noWord: "sin palabra",
    noSharedWord: "ninguna palabra en común",
    cut: "fuera",
    cutFromList: "fuera de la lista",
    outcome: (language, { top, low, lost }) => `Preguntando en ${{ en: "inglés", es: "español" }[language]}: ${top} ${top === 1 ? "pregunta terminó" : "preguntas terminaron"} con un pasaje correcto entre los ${SHOWN} primeros, ${low} entre el ${SHOWN + 1} y el ${CANDIDATES}, y ${lost} ${lost === 1 ? "perdió" : "perdieron"} todos los pasajes correctos antes del re-ranking.`,
    story: {
      unshared: (rank, total) => `Ningún pasaje correcto comparte palabras con la pregunta. Por significado, el mejor quedó en el puesto ${es.number(rank)} de ${es.number(total)}.`,
      both: (keywords, meaning) => `Por palabras clave, un pasaje correcto quedó en el puesto ${es.number(keywords)}; por significado, en el ${es.number(meaning)}.`,
      dropped: `La fusión favorece a los pasajes que ambas listas ubican arriba, así que no entró entre los ${CANDIDATES}. El re-ranker nunca lo leyó.`,
      limit: `Solo avanzan ${CANDIDATES} pasajes, así que el re-ranker nunca lo leyó.`,
      kept: (rank) => `La fusión lo dejó en el puesto ${es.number(rank)} y el re-ranker lo mantuvo ahí`,
      moved: (from, to) => `La fusión lo dejó en el puesto ${es.number(from)} y el re-ranker lo ${to < from ? "subió" : "bajó"} al ${es.number(to)}`,
      outside: `, fuera de los ${SHOWN} que usaría una respuesta`,
    },

    finding: ({ cut, missed }) => `${cut} de ${missed} fallos ocurrieron antes de que el re-ranker leyera una palabra`,
    findingText: ({ searches, missed, cut, unfound, dropped }) => [
      `Sumando los dos idiomas, ${missed} de ${searches} búsquedas dejaron todos los pasajes correctos fuera de los ${SHOWN} primeros. En ${cut} de ellas, ninguno entró en la lista de ${CANDIDATES}: ningún re-ranker podría haberlo salvado.`,
      `La respuesta siempre estuvo en el índice. En ${unfound} de esas ${cut}, ni las palabras clave ni el significado la tuvieron entre sus ${CANDIDATES} primeros. En las otras ${dropped}, uno de los dos sí la tuvo y la fusión la dejó afuera.`,
    ],
    asTable: "Las 30 preguntas en una tabla",
    question: "Pregunta",

    tryHeading: "Probar con otra pregunta",
    tryText: "La misma búsqueda funciona acá, en este dispositivo. Lo que se escribe no se envía a ningún lado. Los papers están en inglés, pero se puede preguntar en español. La búsqueda siempre devuelve algo, aunque ningún paper tenga la respuesta.",
    askLabel: "Una pregunta sobre RAG",
    askExample: "¿Cuál es el tamaño ideal de un chunk?",
    searchButton: "Buscar",
    offer: (found) => `${found ? "" : "Ningún pasaje comparte palabras con la pregunta. "}Para buscar también por significado y hacer re-ranking, hay que cargar los dos modelos de lenguaje una sola vez.`,
    load: `Cargar modelos (${MODEL_MB * 2 + 1} MB)`,
    again: "Reintentar",
    showAll: `Mostrar los ${CANDIDATES}`,
    whole: "Leer el pasaje completo",
    below: `debajo del ${CANDIDATES}`,
    unread: "Todavía sin leer",
    progress: {
      found: () => "Resultados por palabras clave.",
      nothing: () => "Sin resultados por palabras clave.",
      searching: () => "Buscando por significado…",
      loadingMeaning: (mb) => `Cargando el modelo de significado: ${mb} de ${MODEL_MB} MB`,
      loadingReranker: (mb) => `Cargando el re-ranker: ${mb} de ${MODEL_MB} MB`,
      fused: () => "Listas fusionadas. Empieza el re-ranker…",
      reading: (n, total) => `El re-ranker leyó ${n} de ${total}`,
      done: (total) => `Listo: búsqueda por palabras clave y significado, fusión, y los ${total} leídos por el re-ranker.`,
      failed: () => "No se pudieron cargar los modelos. Los resultados que ya aparecen siguen siendo válidos.",
    },

    stepsHeading: "Cuánto aporta cada paso",
    stepsText: "nDCG@10 vale 1 cuando los pasajes correctos aparecen primeros y 0 cuando ninguno está entre los 10 primeros. El intervalo del 95% sale de 30 preguntas: si dos se superponen mucho, la diferencia puede ser azar.",
    columns: ["Búsqueda", "Pregunta en", "nDCG@10, de 0 a 1", "Puntaje", "Intervalo del 95%", "Tiempo por pregunta"],
    variants: {
      bm25: ["Palabras clave", "BM25"],
      dense: ["Significado", "embeddings"],
      hybrid: ["Fusión", "ambas listas, RRF"],
      dense_rerank: ["Significado con re-ranking", "sin palabras clave"],
      hybrid_rerank: ["Fusión con re-ranking", "la búsqueda completa"],
    },
    range: (low, high) => `${low} a ${high}`,
    instant: "menos de 10 ms",
    paired: (mean, low, high) => `Comparando pregunta por pregunta, la búsqueda completa supera en ${mean} a la de solo significado (intervalo del 95%: ${low} a ${high}, con los dos idiomas juntos). Es la única variante cuyo intervalo no toca el cero, y tarda segundos en lugar de una décima, en la CPU de una laptop.`,

    limitsHeading: "Antes de confiar en los números",
    limitFew: "30 preguntas son pocas. La configuración se congeló antes de buscarlas por primera vez, y la corrida publicada se hizo una sola vez.",
    limitLabels: "Claude redactó las preguntas a partir de los papers y buscó etiquetas faltantes. Yo las revisé, sin un segundo revisor. Un pasaje cuenta como correcto si contiene una cita etiquetada, así que algunos pasajes buenos pueden figurar como errores.",
    limitBest: "Cuando varios pasajes tienen la respuesta, cada paso muestra el que ubicó mejor. No siempre es el mismo.",
    limitDeep: "Los puestos por debajo del 20 se calcularon después de la corrida publicada, para explicar sus fallos. No se cambió ninguna configuración a partir de ellos.",
    limitModels: "El navegador usa copias más chicas de los modelos: pesos de 8 bits y 40.000 fragmentos de palabras de los 250.000 originales. En 58 de 60 búsquedas de prueba por significado, dejaron el pasaje correcto en la misma zona que la corrida publicada.",
    github: "Ver el código, el método y cada corrida en GitHub",
    builtBy: "Hecho por",
    builtWith: "con Claude Code. El código tiene licencia MIT.",
    papersHeading: "Los 38 papers y sus licencias",
    papersText: "Los pasajes son texto limpio extraído de estos papers, cada uno con la licencia indicada.",
    broken: "No se pudieron cargar los datos. Recargar la página para intentarlo de nuevo.",
  },
};

/** The language of the page: the address first, then the last choice, then the browser. */
export function pickLanguage(address, saved, preferred = []) {
  const known = (language) => Object.hasOwn(WORDS, language ?? "");
  const asked = new URLSearchParams(address).get("lang");
  if (known(asked)) return asked;
  if (known(saved)) return saved;
  return preferred.map((language) => language.slice(0, 2).toLowerCase()).find(known) ?? "en";
}
