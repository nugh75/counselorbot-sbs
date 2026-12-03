'use client';

import { Suspense, useEffect, useState } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import { apiFetch, getIdentity, type Identity } from '@/lib/auth';
import { fetchAccountPreferences } from '@/lib/account-preferences';
import { saveClassView } from '@/lib/class-view';
import { isFirstAccess, resolveAccessDestination } from '@/lib/first-access';
import { SignInCard } from '@/components/home/SignInCard';
import { useI18n } from '@/lib/i18n-context';
import { learningText } from '@/lib/i18n-assignment-work';
import { Users } from 'lucide-react';
import { PageHeader } from '@/components/ui/PageHeader';
import { Callout } from '@/components/ui/Callout';
import { ButtonLink } from '@/components/ui/Button';

// Local copy is complete for every supported interface language.
const TEXTS = {
    it: {
        title: 'Invito al gruppo',
        joining: 'Iscrizione in corso...',
        joined: 'Sei nel gruppo',
        instrument: 'Strumento del gruppo',
        goTools: 'Vai agli strumenti',
        goProfile: 'Vai al tuo profilo',
        invalid: 'Invito non valido o scaduto. Chiedi al docente un nuovo link.',
        alreadyMember: 'Facevi già parte di questo gruppo.',
        missing: 'Link senza codice gruppo.',
    },
    en: {
        title: 'Group invitation',
        joining: 'Joining the group...',
        joined: 'You joined the group',
        instrument: 'Group instrument',
        goTools: 'Go to the instruments',
        goProfile: 'Go to your profile',
        invalid: 'Invalid or expired invitation. Ask your teacher for a new link.',
        alreadyMember: 'You were already in this group.',
        missing: 'The link has no group code.',
    },
    es: {
        title: 'Invitación al grupo', joining: 'Uniéndote al grupo...', joined: 'Te has unido al grupo',
        instrument: 'Instrumento del grupo', goTools: 'Ir a los instrumentos', goProfile: 'Ir a tu perfil',
        invalid: 'Invitación no válida o caducada. Pide un nuevo enlace a tu docente.', alreadyMember: 'Ya formabas parte de este grupo.', missing: 'El enlace no contiene el código del grupo.',
    },
    fr: {
        title: 'Invitation au groupe', joining: 'Inscription au groupe...', joined: 'Vous avez rejoint le groupe',
        instrument: 'Outil du groupe', goTools: 'Accéder aux outils', goProfile: 'Accéder à votre profil',
        invalid: 'Invitation non valide ou expirée. Demandez un nouveau lien à votre enseignant.', alreadyMember: 'Vous faisiez déjà partie de ce groupe.', missing: 'Le lien ne contient aucun code de groupe.',
    },
    de: {
        title: 'Gruppeneinladung', joining: 'Beitritt zur Gruppe...', joined: 'Sie sind der Gruppe beigetreten',
        instrument: 'Instrument der Gruppe', goTools: 'Zu den Instrumenten', goProfile: 'Zu Ihrem Profil',
        invalid: 'Ungültige oder abgelaufene Einladung. Bitten Sie Ihre Lehrkraft um einen neuen Link.', alreadyMember: 'Sie waren bereits in dieser Gruppe.', missing: 'Der Link enthält keinen Gruppencode.',
    },
    sv: {
        title: 'Gruppinbjudan', joining: 'Går med i gruppen...', joined: 'Du har gått med i gruppen',
        instrument: 'Gruppens instrument', goTools: 'Gå till instrumenten', goProfile: 'Gå till din profil',
        invalid: 'Ogiltig eller utgången inbjudan. Be din lärare om en ny länk.', alreadyMember: 'Du var redan med i den här gruppen.', missing: 'Länken saknar gruppkod.',
    },
};

interface JoinedGroup {
    group_id: number;
    name: string;
    already_member?: boolean;
}

function GroupJoinInner() {
    const router = useRouter();
    const { lang } = useI18n();
    const texts = TEXTS[lang as keyof typeof TEXTS] ?? TEXTS.en;
    const searchParams = useSearchParams();
    const code = (searchParams.get('g') || searchParams.get('code') || '').trim();
    const [identity, setIdentity] = useState<Identity | null | undefined>(undefined);
    const [group, setGroup] = useState<JoinedGroup | null>(null);
    const [failed, setFailed] = useState(false);
    const error = !code ? texts.missing : (failed ? texts.invalid : '');

    useEffect(() => { void getIdentity().then(setIdentity); }, []);

    useEffect(() => {
        if (!code || !identity?.authenticated) return;
        let cancelled = false;
        const landInClass = async (joined: JoinedGroup) => {
            try {
                const prefs = await fetchAccountPreferences();
                if (cancelled || !isFirstAccess(prefs)) return;
                const destination = resolveAccessDestination(identity, {
                    firstAccess: true,
                    joinedClassId: joined.group_id,
                });
                // Solo lo studente cambia pagina: il docente resta sulla conferma
                // dell'invito e poi sceglie la sua area.
                if (destination.classView == null) return;
                await saveClassView(destination.classView);
                if (!cancelled) router.replace(destination.href);
            } catch {
                // La schermata di iscrizione resta disponibile se la vista non si salva.
            }
        };
        apiFetch('/api/groups/join', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ code }),
        })
            .then(async (res) => {
                if (!res.ok) throw new Error('join failed');
                const payload = await res.json() as JoinedGroup;
                if (cancelled) return;
                setGroup(payload);
                await landInClass(payload);
            })
            .catch(() => { if (!cancelled) setFailed(true); });
        return () => { cancelled = true; };
    }, [code, identity, router]);

    if (identity === undefined) return null;
    if (code && !identity?.authenticated) return <SignInCard returnPath={`/gruppo?g=${encodeURIComponent(code)}`} />;

    return (
        <main className="page-narrow flex min-h-screen flex-col justify-center gap-6 py-8">
            <PageHeader title={texts.title} icon={<Users className="h-7 w-7 text-link" aria-hidden />} />
            {error && <Callout variant="danger">{error}</Callout>}
            {!error && !group && <p role="status" className="text-sm text-ink-muted">{texts.joining}</p>}
            {group && (
                <>
                    <Callout variant="success" title={`${texts.joined}: ${group.name}`} />
                    {group.already_member && <p className="text-sm text-ink-body">{texts.alreadyMember}</p>}
                    <p className="text-xs text-ink-muted">{learningText(lang, 'groupVisibility')}</p>
                    <div className="flex flex-col gap-2 sm:flex-row">
                        <ButtonLink variant="primary" href="/profilo#profile-instrument-catalog">{texts.goTools}</ButtonLink>
                        <ButtonLink href="/profilo">{texts.goProfile}</ButtonLink>
                    </div>
                </>
            )}
        </main>
    );
}

export default function GroupJoinPage() {
    return (
        <Suspense fallback={null}>
            <GroupJoinInner />
        </Suspense>
    );
}
