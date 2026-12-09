// Scala a semaforo per i valori (regola in docs/design.md §2.9): verde = meglio,
// giallo = a metà, rosso = peggio. Unico punto da usare per colorare un valore
// in tabelle, mappe e grafici: niente tinte scelte al call-site.
// I colori sono token CSS (`--scale-bad|mid|good` in globals.css, con variante .dark).

export interface ScaleDomain {
    min: number;
    max: number;
    // true quando il numero più basso è il migliore (es. lodi, errori, costi, secondi).
    lowerIsBetter?: boolean;
}

// Intensità della tinta sopra la superficie: abbastanza per leggere il colore,
// abbastanza poca perché il testo `ink` resti leggibile sopra.
export const SCALE_STRENGTH = 42;

const clamp01 = (x: number) => Math.max(0, Math.min(1, x));

// Posizione 0 (peggio) … 1 (meglio) del valore nel dominio.
export function scalePosition(value: number, { min, max, lowerIsBetter }: ScaleDomain): number {
    const t = max > min ? clamp01((value - min) / (max - min)) : 0.5;
    return lowerIsBetter ? 1 - t : t;
}

// Colore di sfondo per una posizione 0…1: rosso → giallo → verde, mescolato con la superficie.
export function scaleColor(position: number): string {
    const t = clamp01(position);
    const tint = t <= 0.5
        ? `color-mix(in oklab, var(--scale-mid) ${Math.round(t * 200)}%, var(--scale-bad))`
        : `color-mix(in oklab, var(--scale-good) ${Math.round((t - 0.5) * 200)}%, var(--scale-mid))`;
    return `color-mix(in oklab, ${tint} ${SCALE_STRENGTH}%, var(--surface))`;
}

export const valueColor = (value: number, domain: ScaleDomain) => scaleColor(scalePosition(value, domain));

// Dominio relativo: dal peggiore al migliore dei valori mostrati (per colonna).
// Da usare quando la scala non ha un centro con un significato proprio.
export function relativeDomain(values: (number | null | undefined)[], lowerIsBetter = false): ScaleDomain {
    const nums = values.filter((v): v is number => typeof v === 'number' && Number.isFinite(v));
    return nums.length ? { min: Math.min(...nums), max: Math.max(...nums), lowerIsBetter } : { min: 0, max: 0, lowerIsBetter };
}

// Dominio centrato: il giallo sta su un valore che ha un significato (es. 50% di vittorie = parità);
// `span` è la distanza dal centro a cui il colore è pieno.
export const centredDomain = (centre: number, span: number, lowerIsBetter = false): ScaleDomain =>
    ({ min: centre - span, max: centre + span, lowerIsBetter });
