// Destinazione dopo l'accesso (#1095). Il ruolo sceglie l'area (#848); al primo
// accesso lo studente vede la presentazione, chi arriva da un invito la vista
// della sua classe. Un `next` esplicito e valido ha sempre la precedenza
// (loginReturnPath, #1101). «Primo accesso» riusa account_preferences:
// setup_completed resta falso finché l'onboarding non è concluso.
import type { Identity } from './auth';
// @ts-expect-error -- Node's direct TypeScript runner requires the extension.
import { canUseTeacherAssistant } from './roles.ts';
// @ts-expect-error -- Node's direct TypeScript runner requires the extension.
import { loginReturnPath } from './auth-urls.ts';

export const INTRO_HREF = '/?view=intro';
export const TEACHER_AREA_HREF = '/docente';
export const STUDENT_AREA_HREF = '/profilo';

export interface AccountSetupState {
    setup_completed: boolean;
}

export interface AccessDestinationInput {
    firstAccess: boolean;
    joinedClassId?: number | null;
    search?: string;
}

export interface AccessDestination {
    href: string;
    classView: number | null;
}

export function isFirstAccess(prefs: AccountSetupState | null | undefined): boolean {
    return !prefs?.setup_completed;
}

export function resolveAccessDestination(identity: Identity, input: AccessDestinationInput): AccessDestination {
    const next = loginReturnPath(input.search ?? '', '');
    if (next) return { href: next, classView: null };
    if (canUseTeacherAssistant(identity)) return { href: TEACHER_AREA_HREF, classView: null };
    if (!input.firstAccess) return { href: STUDENT_AREA_HREF, classView: null };
    if (input.joinedClassId != null) return { href: STUDENT_AREA_HREF, classView: input.joinedClassId };
    return { href: INTRO_HREF, classView: null };
}
