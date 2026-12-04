import type { Metadata } from 'next';

// Scheda, cronologia e segnalibri identificano la pagina: prima ogni rotta
// dell'app portava lo stesso titolo generico, e più schede aperte erano
// indistinguibili.
export const metadata: Metadata = {
    title: 'Primi passi / Riprendi il filo - CounselorBot',
    description: 'Lo spazio di orientamento che riprende questionari, attività e compiti da dove li hai lasciati.',
};

export default function FiloLayout({ children }: { children: React.ReactNode }) {
    return children;
}
