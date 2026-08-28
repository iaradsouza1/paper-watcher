# Screening rules — __WATCH_NAME__

## Topic

__WATCH_TOPIC__

## Primary-paper inclusion gates

Replace these prompts with criteria that can be applied consistently:

1. **Biological or clinical scope:** Define the species, tissue, disease, population, or model that must be present.
2. **Method or evidence scope:** Define which experimental or computational methods count and what must be measured directly.
3. **Scientific-question scope:** Define the mechanism, outcome, or application that makes a paper relevant.
4. **Publication type:** State whether peer-reviewed papers and preprints both qualify and whether original data are required.

A primary paper must pass every required gate. Do not include a paper merely because it uses a matching keyword.

## Discovery vocabulary

Add synonyms, disease names, methods, platforms, gene/protein names, and common abbreviations. Use these terms to broaden discovery, then decide inclusion from the paper's methods and results.

- TODO: add topic terms
- TODO: add method and platform terms
- TODO: add exclusions or ambiguous terms

## Strict exclusions

- Reviews, editorials, news, corrections, conference notices, and commercial announcements unless explicitly allowed below.
- Papers outside the biological or clinical scope.
- Papers that mention the method or topic but do not apply it to the required scientific question.
- TODO: add topic-specific exclusions.

## Secondary list

Define any high-value near-matches that may appear in a separate secondary table, such as important reviews, methods papers, atlases, or substantive preprint updates. Secondary papers do not count in the weekly title and must never be used to fill space.

## Required extraction details

Apply `config/extraction.json`. Add topic-specific requirements here, including exactly how samples, platforms, interventions, controls, or validation should be reported.

If a field is absent, write **Not reported**. If access or ambiguity prevents confirmation, write **Requires full-text verification**. Never infer a sample count from unrelated experimental units.

## Ranking

Rank primary records by:

1. Directness to the topic and inclusion gates.
2. Strength and transparency of the evidence.
3. Biological or clinical importance.
4. Methodological rigor and validation.
5. Recency.

Journal prestige may break a close tie but must not override relevance.

