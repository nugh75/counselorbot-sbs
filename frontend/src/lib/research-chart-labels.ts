// Etichette dei grafici a punti della Classifica (#1141): ogni etichetta va
// vicino al suo punto senza coprire altre etichette o altri punti. Se il posto
// accanto è occupato l'etichetta si allontana e una linea la collega al punto.
// Funzione pura, testata senza browser.

export interface LabelInput {
    id: string;
    x: number; // centro del punto, in pixel
    y: number;
    width: number; // misura stimata dell'etichetta
    height: number;
}

export interface PlacedLabel {
    id: string;
    x: number; // angolo in alto a sinistra dell'etichetta
    y: number;
    width: number;
    height: number;
    leader: boolean; // true: disegnare la linea punto → etichetta
    anchorX: number; // dove la linea tocca l'etichetta
    anchorY: number;
}

interface Box { x: number; y: number; width: number; height: number }

const GAP = 6; // distanza minima tra etichetta e punto
const PAD = 2; // aria tra due etichette
const POINT_RADIUS = 6;

function overlaps(a: Box, b: Box): boolean {
    return a.x < b.x + b.width + PAD && b.x < a.x + a.width + PAD && a.y < b.y + b.height + PAD && b.y < a.y + a.height + PAD;
}

function inside(box: Box, bounds: Box): boolean {
    return box.x >= bounds.x && box.y >= bounds.y && box.x + box.width <= bounds.x + bounds.width && box.y + box.height <= bounds.y + bounds.height;
}

// Punto del rettangolo più vicino a (px, py): dove arriva la linea.
function nearestEdge(box: Box, px: number, py: number): [number, number] {
    return [Math.min(Math.max(px, box.x), box.x + box.width), Math.min(Math.max(py, box.y), box.y + box.height)];
}

// Posizioni provate per ogni punto, dalla più vicina: destra, sinistra, sopra,
// sotto; poi anelli sempre più larghi in otto direzioni.
function candidates(label: LabelInput): { box: Box; near: boolean }[] {
    const { x, y, width: w, height: h } = label;
    const near: Box[] = [
        { x: x + POINT_RADIUS + GAP, y: y - h / 2, width: w, height: h },
        { x: x - POINT_RADIUS - GAP - w, y: y - h / 2, width: w, height: h },
        { x: x - w / 2, y: y - POINT_RADIUS - GAP - h, width: w, height: h },
        { x: x - w / 2, y: y + POINT_RADIUS + GAP, width: w, height: h },
    ];
    const far: Box[] = [];
    const directions = [[1, 0], [-1, 0], [0, -1], [0, 1], [1, -1], [-1, -1], [1, 1], [-1, 1]];
    for (let ring = 1; ring <= 8; ring += 1) {
        const distance = ring * (h + 6);
        for (const [dx, dy] of directions) {
            const cx = x + dx * (distance + (dx === 0 ? 0 : w / 2 + POINT_RADIUS));
            const cy = y + dy * distance;
            far.push({ x: cx - w / 2, y: cy - h / 2, width: w, height: h });
        }
    }
    return [...near.map((box) => ({ box, near: true })), ...far.map((box) => ({ box, near: false }))];
}

export function placeLabels(labels: LabelInput[], bounds: Box): PlacedLabel[] {
    const points: Box[] = labels.map((label) => ({
        x: label.x - POINT_RADIUS, y: label.y - POINT_RADIUS, width: POINT_RADIUS * 2, height: POINT_RADIUS * 2,
    }));
    const placed: Box[] = [];
    // Prima i punti più affollati: prendono i posti vicini.
    const crowd = (label: LabelInput) => labels.filter((other) => Math.hypot(other.x - label.x, other.y - label.y) < 60).length;
    const order = [...labels].sort((a, b) => crowd(b) - crowd(a) || a.y - b.y || a.x - b.x);
    const result = new Map<string, PlacedLabel>();
    for (const label of order) {
        const options = candidates(label);
        const free = (box: Box) => inside(box, bounds) && !placed.some((other) => overlaps(box, other)) && !points.some((point) => overlaps(box, point));
        const choice = options.find((option) => free(option.box))
            // Nessun posto libero: quello che copre meno.
            ?? options.filter((option) => inside(option.box, bounds))
                .map((option) => ({ option, hits: placed.filter((other) => overlaps(option.box, other)).length + points.filter((point) => overlaps(option.box, point)).length }))
                .sort((a, b) => a.hits - b.hits)[0]?.option
            ?? options[0];
        placed.push(choice.box);
        const [anchorX, anchorY] = nearestEdge(choice.box, label.x, label.y);
        result.set(label.id, { id: label.id, ...choice.box, leader: !choice.near, anchorX, anchorY });
    }
    return labels.map((label) => result.get(label.id)!);
}

// Larghezza stimata di un testo (sans-serif): sufficiente per evitare
// sovrapposizioni, senza misurare nel DOM.
export function estimateTextWidth(text: string, fontSize: number): number {
    return Math.ceil(text.length * fontSize * 0.56) + 4;
}
