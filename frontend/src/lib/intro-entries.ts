// Le quattro voci della presentazione («Da dove vuoi iniziare?»). Dati puri,
// così le destinazioni si verificano con un test unitario senza montare la
// pagina: la Bussola avvia la conversazione (bottone), le altre aprono una
// pagina dell'Area studente. #1096: «Profilo» porta al taccuino e «Strumenti»
// al catalogo, senza creare una pagina /strumenti (resta un redirect legacy).
export interface IntroEntry {
    key: 'compass' | 'profiles' | 'paths' | 'workspace';
    image: string;
    title: string;
    href: string | null;
}

export const INTRO_ENTRIES: readonly IntroEntry[] = [
    { key: 'compass', image: 'compass', title: 'app.intro.action.compass.label', href: null },
    { key: 'profiles', image: 'profiles', title: 'base.category.assessment', href: '/profilo/taccuino' },
    { key: 'paths', image: 'paths', title: 'app.intro.compact.paths.title', href: '/profilo#tools-guided' },
    { key: 'workspace', image: 'tools', title: 'app.intro.compact.workspace.title', href: '/profilo#profile-instrument-catalog' },
] as const;
