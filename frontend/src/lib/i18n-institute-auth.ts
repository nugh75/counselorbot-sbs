import type { Lang } from './i18n';

// Testi del fornitore d'istituto (#209) in sei lingue, come per il pairing locale:
// tuple [it, en, es, fr, de, sv], niente dipendenza dal grande dizionario.
type InstituteText = readonly [string, string, string, string, string, string];

export const instituteTexts = {
    loginTitle: ['Accesso d’istituto', 'Institute sign-in', 'Acceso del centro', 'Connexion de l’établissement', 'Zugang der Einrichtung', 'Inloggning för skolan'],
    loginSubtitle: ['Entra con l’account che ti ha assegnato l’amministratore d’istituto.', 'Sign in with the account your institute administrator gave you.', 'Entra con la cuenta que te asignó el administrador del centro.', 'Connectez-vous avec le compte fourni par l’administrateur de l’établissement.', 'Melde dich mit dem Konto an, das dir die Schulverwaltung gegeben hat.', 'Logga in med kontot som skolans administratör gav dig.'],
    usernameLabel: ['Nome utente', 'Username', 'Nombre de usuario', 'Nom d’utilisateur', 'Benutzername', 'Användarnamn'],
    usernamePlaceholder: ['es. prof.rossi', 'e.g. prof.rossi', 'p. ej. prof.rossi', 'ex. prof.rossi', 'z. B. prof.rossi', 't.ex. prof.rossi'],
    passwordLabel: ['Password', 'Password', 'Contraseña', 'Mot de passe', 'Passwort', 'Lösenord'],
    loginSubmit: ['Accedi', 'Sign in', 'Entrar', 'Se connecter', 'Anmelden', 'Logga in'],
    loginBusy: ['Accesso in corso…', 'Signing in…', 'Entrando…', 'Connexion…', 'Anmeldung läuft…', 'Loggar in…'],
    loginError: ['Nome utente o password non corretti.', 'Incorrect username or password.', 'Usuario o contraseña incorrectos.', 'Nom d’utilisateur ou mot de passe incorrect.', 'Benutzername oder Passwort falsch.', 'Felaktigt användarnamn eller lösenord.'],
    rateLimited: ['Troppi tentativi. Attendi {seconds} secondi prima di riprovare.', 'Too many attempts. Wait {seconds} seconds before trying again.', 'Demasiados intentos. Espera {seconds} segundos antes de volver a intentarlo.', 'Trop de tentatives. Attendez {seconds} secondes avant de réessayer.', 'Zu viele Versuche. Warte {seconds} Sekunden, bevor du es erneut versuchst.', 'För många försök. Vänta {seconds} sekunder innan du försöker igen.'],
    networkError: ['Il servizio non è raggiungibile. Riprova tra poco.', 'The service is unreachable. Try again shortly.', 'El servicio no está disponible. Inténtalo de nuevo en breve.', 'Le service est injoignable. Réessayez bientôt.', 'Der Dienst ist nicht erreichbar. Versuche es gleich noch einmal.', 'Tjänsten går inte att nå. Försök igen om en stund.'],
    changeTitle: ['Cambia la password', 'Change your password', 'Cambia la contraseña', 'Changez votre mot de passe', 'Passwort ändern', 'Byt lösenord'],
    changeSubtitle: ['Per continuare devi scegliere una password personale.', 'To continue, choose a personal password.', 'Para continuar, elige una contraseña personal.', 'Pour continuer, choisissez un mot de passe personnel.', 'Um fortzufahren, wähle ein persönliches Passwort.', 'För att fortsätta, välj ett personligt lösenord.'],
    currentPasswordLabel: ['Password attuale', 'Current password', 'Contraseña actual', 'Mot de passe actuel', 'Aktuelles Passwort', 'Nuvarande lösenord'],
    newPasswordLabel: ['Nuova password', 'New password', 'Nueva contraseña', 'Nouveau mot de passe', 'Neues Passwort', 'Nytt lösenord'],
    confirmPasswordLabel: ['Ripeti la nuova password', 'Repeat the new password', 'Repite la nueva contraseña', 'Répétez le nouveau mot de passe', 'Neues Passwort wiederholen', 'Upprepa det nya lösenordet'],
    changeSubmit: ['Salva la nuova password', 'Save the new password', 'Guardar la nueva contraseña', 'Enregistrer le nouveau mot de passe', 'Neues Passwort speichern', 'Spara det nya lösenordet'],
    changeBusy: ['Salvataggio…', 'Saving…', 'Guardando…', 'Enregistrement…', 'Wird gespeichert…', 'Sparar…'],
    passwordMismatch: ['Le due password non coincidono.', 'The passwords do not match.', 'Las contraseñas no coinciden.', 'Les mots de passe ne correspondent pas.', 'Die Passwörter stimmen nicht überein.', 'Lösenorden matchar inte.'],
    passwordTooShort: ['La password deve avere almeno {min} caratteri.', 'The password must be at least {min} characters.', 'La contraseña debe tener al menos {min} caracteres.', 'Le mot de passe doit contenir au moins {min} caractères.', 'Das Passwort muss mindestens {min} Zeichen haben.', 'Lösenordet måste ha minst {min} tecken.'],
    changeError: ['Non è stato possibile cambiare la password. Controlla quella attuale e riprova.', 'The password could not be changed. Check the current one and try again.', 'No se pudo cambiar la contraseña. Comprueba la actual e inténtalo de nuevo.', 'Impossible de changer le mot de passe. Vérifiez l’actuel et réessayez.', 'Das Passwort konnte nicht geändert werden. Prüfe das aktuelle und versuche es erneut.', 'Lösenordet kunde inte ändras. Kontrollera det nuvarande och försök igen.'],
    changeSuccess: ['Password aggiornata.', 'Password updated.', 'Contraseña actualizada.', 'Mot de passe mis à jour.', 'Passwort aktualisiert.', 'Lösenordet uppdaterat.'],
    resetTitle: ['Reimposta la password', 'Reset your password', 'Restablece la contraseña', 'Réinitialisez le mot de passe', 'Passwort zurücksetzen', 'Återställ lösenordet'],
    resetSubtitle: ['Scegli una nuova password con il link monouso ricevuto dall’amministratore.', 'Choose a new password with the single-use link from your administrator.', 'Elige una nueva contraseña con el enlace de un solo uso del administrador.', 'Choisissez un nouveau mot de passe avec le lien à usage unique de l’administrateur.', 'Wähle mit dem Einmal-Link der Verwaltung ein neues Passwort.', 'Välj ett nytt lösenord med engångslänken från administratören.'],
    resetSubmit: ['Imposta la password', 'Set the password', 'Establecer la contraseña', 'Définir le mot de passe', 'Passwort festlegen', 'Ange lösenordet'],
    resetBusy: ['Salvataggio…', 'Saving…', 'Guardando…', 'Enregistrement…', 'Wird gespeichert…', 'Sparar…'],
    resetMissingToken: ['Il link non contiene il codice di reimpostazione. Aprine uno nuovo.', 'The link has no reset code. Ask for a new one.', 'El enlace no contiene el código de restablecimiento. Pide uno nuevo.', 'Le lien ne contient pas de code de réinitialisation. Demandez-en un nouveau.', 'Der Link enthält keinen Rücksetzcode. Bitte um einen neuen.', 'Länken saknar återställningskod. Be om en ny.'],
    resetInvalidToken: ['Il link è scaduto o è già stato usato. Chiedine uno nuovo all’amministratore.', 'The link has expired or was already used. Ask your administrator for a new one.', 'El enlace ha caducado o ya se usó. Pide uno nuevo al administrador.', 'Le lien a expiré ou a déjà été utilisé. Demandez-en un nouveau à l’administrateur.', 'Der Link ist abgelaufen oder wurde bereits verwendet. Bitte die Verwaltung um einen neuen.', 'Länken har gått ut eller använts. Be administratören om en ny.'],
    resetSuccess: ['Password impostata. Ora puoi accedere.', 'Password set. You can now sign in.', 'Contraseña establecida. Ya puedes entrar.', 'Mot de passe défini. Vous pouvez vous connecter.', 'Passwort festgelegt. Du kannst dich jetzt anmelden.', 'Lösenordet är angett. Du kan logga in nu.'],
    backToLogin: ['Torna all’accesso', 'Back to sign-in', 'Volver al acceso', 'Retour à la connexion', 'Zurück zur Anmeldung', 'Tillbaka till inloggningen'],
    adminUsersTitle: ['Utenti dell’istituto', 'Institute users', 'Usuarios del centro', 'Utilisateurs de l’établissement', 'Nutzer der Einrichtung', 'Skolans användare'],
    adminUsersSubtitle: ['Crea docenti e studenti, assegna il ruolo e disattiva gli account.', 'Create teachers and students, assign roles and deactivate accounts.', 'Crea docentes y estudiantes, asigna el rol y desactiva cuentas.', 'Créez des enseignants et des élèves, attribuez les rôles et désactivez les comptes.', 'Lehrkräfte und Lernende anlegen, Rollen zuweisen und Konten deaktivieren.', 'Skapa lärare och elever, tilldela roller och inaktivera konton.'],
    usersLoading: ['Caricamento utenti…', 'Loading users…', 'Cargando usuarios…', 'Chargement des utilisateurs…', 'Nutzer werden geladen…', 'Läser in användare…'],
    usersError: ['Non è stato possibile caricare gli utenti.', 'The users could not be loaded.', 'No se pudieron cargar los usuarios.', 'Impossible de charger les utilisateurs.', 'Die Nutzer konnten nicht geladen werden.', 'Användarna kunde inte läsas in.'],
    noUsers: ['Nessun utente oltre all’amministratore.', 'No users besides the administrator.', 'No hay usuarios además del administrador.', 'Aucun utilisateur en dehors de l’administrateur.', 'Keine Nutzer außer der Verwaltung.', 'Inga användare utöver administratören.'],
    roleLabel: ['Ruolo', 'Role', 'Rol', 'Rôle', 'Rolle', 'Roll'],
    roleTeacher: ['Docente', 'Teacher', 'Docente', 'Enseignant', 'Lehrkraft', 'Lärare'],
    roleStudent: ['Studente', 'Student', 'Estudiante', 'Élève', 'Lernende/r', 'Elev'],
    roleAdmin: ['Admin d’istituto', 'Institute admin', 'Administrador del centro', 'Administrateur de l’établissement', 'Einrichtungsadmin', 'Skoladministratör'],
    displayNameLabel: ['Nome visualizzato (facoltativo)', 'Display name (optional)', 'Nombre visible (opcional)', 'Nom affiché (facultatif)', 'Anzeigename (optional)', 'Visningsnamn (valfritt)'],
    tempPasswordLabel: ['Password temporanea', 'Temporary password', 'Contraseña temporal', 'Mot de passe temporaire', 'Temporäres Passwort', 'Tillfälligt lösenord'],
    tempPasswordHint: ['La persona dovrà cambiarla al primo accesso. Non viene mai mostrata nei log.', 'The person must change it at first sign-in. It is never shown in the logs.', 'La persona deberá cambiarla en el primer acceso. Nunca aparece en los registros.', 'La personne devra la changer à la première connexion. Elle n’apparaît jamais dans les journaux.', 'Die Person muss sie bei der ersten Anmeldung ändern. Sie erscheint nie in den Protokollen.', 'Personen måste byta det vid första inloggningen. Det visas aldrig i loggarna.'],
    createUserSubmit: ['Crea utente', 'Create user', 'Crear usuario', 'Créer l’utilisateur', 'Nutzer anlegen', 'Skapa användare'],
    createUserBusy: ['Creazione…', 'Creating…', 'Creando…', 'Création…', 'Wird angelegt…', 'Skapar…'],
    createUserError: ['Non è stato possibile creare l’utente. Controlla i dati.', 'The user could not be created. Check the details.', 'No se pudo crear el usuario. Revisa los datos.', 'Impossible de créer l’utilisateur. Vérifiez les données.', 'Der Nutzer konnte nicht angelegt werden. Prüfe die Angaben.', 'Användaren kunde inte skapas. Kontrollera uppgifterna.'],
    usernameTaken: ['Questo nome utente è già in uso.', 'This username is already in use.', 'Este nombre de usuario ya está en uso.', 'Ce nom d’utilisateur est déjà utilisé.', 'Dieser Benutzername ist bereits vergeben.', 'Användarnamnet används redan.'],
    statusActive: ['Attivo', 'Active', 'Activo', 'Actif', 'Aktiv', 'Aktiv'],
    statusInactive: ['Disattivato', 'Deactivated', 'Desactivado', 'Désactivé', 'Deaktiviert', 'Inaktiverad'],
    deactivate: ['Disattiva', 'Deactivate', 'Desactivar', 'Désactiver', 'Deaktivieren', 'Inaktivera'],
    activate: ['Riattiva', 'Reactivate', 'Reactivar', 'Réactiver', 'Reaktivieren', 'Återaktivera'],
    updateError: ['Aggiornamento non riuscito. Ricarica e riprova.', 'Update failed. Reload and try again.', 'La actualización falló. Recarga e inténtalo de nuevo.', 'La mise à jour a échoué. Rechargez et réessayez.', 'Aktualisierung fehlgeschlagen. Neu laden und erneut versuchen.', 'Uppdateringen misslyckades. Ladda om och försök igen.'],
    resetTempTitle: ['Password temporanea', 'Temporary password', 'Contraseña temporal', 'Mot de passe temporaire', 'Temporäres Passwort', 'Tillfälligt lösenord'],
    resetTempSubmit: ['Imposta password temporanea', 'Set temporary password', 'Establecer contraseña temporal', 'Définir un mot de passe temporaire', 'Temporäres Passwort setzen', 'Ange tillfälligt lösenord'],
    resetLinkSubmit: ['Genera link monouso', 'Generate single-use link', 'Generar enlace de un solo uso', 'Générer un lien à usage unique', 'Einmal-Link erstellen', 'Skapa engångslänk'],
    resetLinkCreated: ['Link monouso creato. Consegnalo solo alla persona interessata.', 'Single-use link created. Give it only to the person concerned.', 'Enlace de un solo uso creado. Entrégalo solo a la persona interesada.', 'Lien à usage unique créé. Remettez-le uniquement à la personne concernée.', 'Einmal-Link erstellt. Gib ihn nur der betroffenen Person.', 'Engångslänk skapad. Ge den bara till personen det gäller.'],
    resetTempCreated: ['Password temporanea impostata. La persona dovrà cambiarla al primo accesso.', 'Temporary password set. The person must change it at first sign-in.', 'Contraseña temporal establecida. La persona deberá cambiarla en el primer acceso.', 'Mot de passe temporaire défini. La personne devra le changer à la première connexion.', 'Temporäres Passwort gesetzt. Die Person muss es bei der ersten Anmeldung ändern.', 'Tillfälligt lösenord angett. Personen måste byta det vid första inloggningen.'],
    resetError: ['Non è stato possibile reimpostare la password.', 'The password could not be reset.', 'No se pudo restablecer la contraseña.', 'Impossible de réinitialiser le mot de passe.', 'Das Passwort konnte nicht zurückgesetzt werden.', 'Lösenordet kunde inte återställas.'],
    copyLink: ['Copia link', 'Copy link', 'Copiar enlace', 'Copier le lien', 'Link kopieren', 'Kopiera länk'],
    openResetLink: ['Apri il link', 'Open the link', 'Abrir el enlace', 'Ouvrir le lien', 'Link öffnen', 'Öppna länken'],
    cancel: ['Annulla', 'Cancel', 'Cancelar', 'Annuler', 'Abbrechen', 'Avbryt'],
    actionBusy: ['Operazione in corso…', 'Working…', 'Procesando…', 'Traitement…', 'Wird ausgeführt…', 'Arbetar…'],
} as const satisfies Record<string, InstituteText>;

export type InstituteTextKey = keyof typeof instituteTexts;

export function instituteText(
    lang: Lang | string,
    key: InstituteTextKey,
    vars?: Record<string, string | number>,
): string {
    const index = ['it', 'en', 'es', 'fr', 'de', 'sv'].indexOf(lang);
    let text: string = instituteTexts[key][index < 0 ? 1 : index];
    for (const [name, value] of Object.entries(vars ?? {})) {
        text = text.replaceAll(`{${name}}`, String(value));
    }
    return text;
}
