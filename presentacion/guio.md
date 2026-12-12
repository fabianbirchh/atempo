# Atempo · Guió de la presentació (5 minuts)

> Presentació: `presentacion/atempo_presentacion.html` · **F** pantalla completa · **→** o clic per avançar · **T** amaga el cronòmetre.
> El cronòmetre de dalt a la dreta compta 5:00 des del primer clic i es posa vermell l'últim minut.
> Abans de començar: l'app oberta a `localhost:8501`, amb la sessió de **doctor / 123** ja iniciada en una altra pestanya.

| # | Diapositiva | Temps | Acumulat |
|---|---|---|---|
| 1 | La teva mare | 0:20 | 0:20 |
| 2 | Problema | 0:30 | 0:50 |
| 3 | Dades | 0:30 | 1:20 |
| 4 | Model | 0:40 | 2:00 |
| 5 | Resultats | 0:35 | 2:35 |
| 6 | Decisió | 0:30 | 3:05 |
| 7 | Producte | 0:20 | 3:25 |
| 8 | Demo | 1:35 | 5:00 |

---

## 1 · La teva mare (0:20)

*Cada frase apareix amb un clic. Parla a poc a poc, mirant el jurat.*

> Imagineu que és la vostra mare. **(clic)**
> Li acaben de diagnosticar ELA. **(clic)**
> Encara menja bé, però la neuròloga ja li parla d'un tub a l'estómac. **(clic)**
> Si diu que sí massa aviat, no calia. Si espera massa, potser ja no respira prou per operar-la. **(clic)**
> Quan li diríeu que sí?

*Pausa de 2 segons en silenci.*

## 2 · Problema (0:30)

> Aquesta és la pregunta que ens va fer l'IDIBELL. Som **Atempo**: menjar i respirar, a temps.
> Avui, gairebé la meitat de les gastrostomies, **el 47 %**, es fan tard, quan la respiració ja ha caigut per sota del 50 %.
> Per què? Perquè a l'ELA corren dos rellotges alhora: el de menjar, que porta a la sonda, i el de respirar, que porta a la ventilació i fa que operar sigui més arriscat.
> I la pregunta és: **quin arribarà primer, i quant marge queda per operar amb seguretat?**

## 3 · Dades (0:30)

> Per respondre-la hem fet servir PRO-ACT, la base de dades d'assaigs clínics en ELA més gran: **més de 9.400 pacients i 83.000 visites**.
> Hem definit els dos esdeveniments amb l'escala que el neuròleg ja passa a cada visita: la sonda, amb l'ítem de deglució, i la ventilació, amb l'ítem de respiració.
> I hem trobat una cosa clau: quan arriben tots dos, **la respiració s'avança més sovint**, 250 casos contra 150. Per això cal pensar en la gastrostomia abans que empassar ho demani.
> Les dades reals no surten mai dels nostres ordinadors; la demo fa servir pacients sintètics.

## 4 · Model (0:40)

> El model, pas a pas.
> A cada visita agafem el que mesura la consulta: l'escala, la capacitat respiratòria, el pes i l'analítica.
> En traiem l'estat i la tendència: com està i a quina velocitat empitjora.
> I fem servir un **model de supervivència de Cox amb riscos competitius**: un per menjar, un per respirar i la defunció competint, perquè no són independents. LASSO només es queda les variables que aporten.
> El resultat és el risc de sonda i de ventilació a 3, 6 i 12 mesos, que es recalcula a cada visita.
> L'hem entrenat amb rigor: separant per pacient, 1.885 pacients que el model no veu fins al final, validació creuada i 50 models bootstrap per mesurar la incertesa. Tot això, al **MareNostrum 5**.

## 5 · Resultats (0:35)

> I funciona. En pacients que no havia vist mai, ordena el risc de sonda amb un **C-index de 0,88**, per sobre del model publicat més recent, el de Lizio, amb 0,86, i la diferència és significativa.
> Està ben calibrat: quan diu un 10 %, passa un 10 %.
> I el més important: en una simulació amb gastrostomies reals, **Atempo hauria avisat 2,8 mesos abans**, amb la respiració encara al 57 %, per sobre del límit del 50 %.
> I sí, també hem provat les caixes negres: **Random Forest i XGBoost** queden al mateix nivell en menjar, i en respirar Cox supera XGBoost. Triem Cox perquè **explica cada decisió** al metge.

## 6 · Decisió (0:30)

> Un risc no és una decisió. Per passar del número a l'acció, el llindar no el posem a ull: surt d'una fórmula. Si arribar tard és quatre vegades pitjor que fer-ho abans d'hora, avisem a partir d'un **20 %**. I cada hospital pot ajustar-ho.
> Amb tres nivells, **el 94 %** dels qui necessitaran sonda reben un avís, i el 99 % dels pacients estables realment no la necessiten.
> A més, explica el perquè de cada pacient i funciona igual en homes, dones, joves i grans.

## 7 · Producte (0:20)

> Tot això ho hem convertit en una eina pensada com treballa un neuròleg, amb una vista clara per al pacient i la família, sense percentatges si no els volen.
> I aprèn de cada hospital: es recalibra amb els seus pacients i només s'actualitza si millora, amb l'aprovació d'una persona.
> El proper pas: validar-ho amb els pacients de Bellvitge.

## 8 · Demo (1:35)

> La vostra mare ja no ho ha d'endevinar. Us ho ensenyem.

*Clic a «Obrir Atempo». Recorregut suggerit:*

1. **Agenda (0:20):** «Això és el que veu la neuròloga al matí: les visites d'avui, ordenades per prioritat, i com està la unitat: quants pacients ja tenen la gastrostomia, quants s'han de plantejar ara i quants porten ventilació.»
2. **Un pacient prioritari (0:40):** obre un pacient en vermell («Plantejar la gastrostomia»). «Aquí veu el risc de sonda i de ventilació, la **finestra segura**, quin arribarà primer i per què, i pacients semblants.»
3. **Nova visita (0:20):** «A la consulta, introdueix l'escala, la capacitat respiratòria i el pes. En guardar-la, el pronòstic es recalcula a l'instant i la propera cita es programa sola.»
4. **Vista del pacient (0:20):** botó «Vista del paciente». «I això és el que veu la família: llenguatge clar, sense xifres si no les volen, en català o castellà.»

*Tancament (si queda temps):*

> Atempo no decideix: ajuda a decidir **a temps**. Moltes gràcies.

---

### Per si el jurat pregunta

- **Per què Cox i no XGBoost, Random Forest o xarxes neuronals?** Els hem provat com a «models reptadors», amb els mateixos pacients, variables i mètriques. En menjar empaten: Cox 0,882, XGBoost 0,884 i Random Forest 0,889 de C-index; la diferència amb XGBoost no és significativa i la del Random Forest és de menys d'una centèsima. En respirar, Cox (0,784) és significativament millor que XGBoost (0,767) i empata amb el Random Forest (0,786). XGBoost, a més, està pitjor calibrat en respiració. Amb el mateix rendiment, triem el model que **explica cada decisió** amb el pes de cada variable i interval de confiança (`reports/retadores_proact.md`).
- **D'on surt el 47 %?** De 71 pacients de prova amb data real de gastrostomia: el 47 % la van fer amb la FVC per sota del 50 %. És una mostra petita; per això volem validar-ho a Bellvitge.
- **I si el model s'equivoca?** És suport a la decisió: decideix l'equip mèdic amb la persona. A més, mostra la incertesa de cada pacient.
- **Per què 4 vegades pitjor?** És un criteri clínic explícit, no un número del model. La fórmula dona el llindar òptim per a aquest criteri, i cada hospital pot triar el seu.
- **La IA s'inventa coses?** No: el narrador només redacta. Comprovem que les xifres del text coincideixen amb les del model i, si no, fem servir plantilles.
- **Fonts de cada xifra:** `reports/modelo_final_proact.md`, `reports/aviso_temprano_proact.md`, `reports/umbrales_proact.md`, `reports/semaforo_proact.md`, `reports/retadores_proact.md`, `docs/11_datos_reales.md`.
