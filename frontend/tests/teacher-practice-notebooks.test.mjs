// Taccuini studente di prova: pagina /docente/taccuini-prova e scelta «Prova»
// nelle Opzioni della Bussola. Solo fixture anonime intercettate: nessun
// backend, SSO o database. TEACHER_PRACTICE_BASE_URL sceglie il frontend.
import assert from 'node:assert/strict';
import { after, test } from 'node:test';
import { chromium } from 'playwright';

const origin = new URL(process.env.TEACHER_PRACTICE_BASE_URL || 'http://127.0.0.1:3141').origin;
const browser = await chromium.launch({ headless: true });
after(() => browser.close());

async function prepare(page, { lang = 'it', teacher = true, initStorage = {}, compass = false } = {}) {
    page.setDefaultTimeout(20000);
    const errors = [];
    const requests = [];
    const store = { nextId: 2, nextResultId: 2, results: [], listFailure: null, classSaveFailure: null, rows: [{ id: 1, title: 'Giulia, 3ª liceo', data: { main_difficulty: 'Ansia da verifica' }, group_ids: [], archived_at: null }] };
    const snapshots = new Map();
    page.on('pageerror', e => errors.push(e.message));
    await page.addInitScript(({ lang, initStorage }) => {
        localStorage.setItem('cb_lang', lang);
        localStorage.setItem('cb_theme', 'light');
        for (const [key, value] of Object.entries(initStorage)) localStorage.setItem(key, value);
    }, { lang, initStorage });
    await page.route('**/*', async route => {
        const request = route.request();
        const url = new URL(request.url());
        if (url.origin !== origin) return route.abort();
        if (!url.pathname.startsWith('/api/')) return route.continue();
        const method = request.method();
        const body = request.postData() ? JSON.parse(request.postData()) : null;
        requests.push({ method, path: url.pathname, search: url.search, body });
        const json = (data, status = 200) => route.fulfill({ status, contentType: 'application/json', body: JSON.stringify(data) });
        if (url.pathname === '/api/auth/me') return json({
            authenticated: true, is_admin: false, is_researcher: false, username: 'teacher.test',
            name: 'Docente di prova', email: 'teacher@example.invalid', groups: teacher ? ['docenti'] : ['studenti'],
        });
        if (url.pathname === '/api/user/account') return json({ setup_complete: true, notebook_completed: true });
        if (url.pathname === '/api/counselors') return json([{ id: 1, name: 'Demo', slug: 'fixture', language: ['*'], suitable: true, is_active: true }]);
        if (url.pathname === '/api/user/teacher-notebook') return json(null);
        if (url.pathname === '/api/qsa/guided-ui-texts') return json({ guided_steps: [{ id: 'intro', label: 'Introduzione', sort_order: 0, system_prompt_mode: 'generic' }] });
        if (url.pathname === '/api/tavolo/enabled') return json({ enabled: false });
        if (url.pathname.endsWith('/recommendations')) return json({ reading: [], strategy: [] });
        if (url.pathname === '/api/session/freeze') {
            snapshots.set(body.session_id, body);
            return json(body);
        }
        if (url.pathname === '/api/session/frozen') return json([...snapshots.values()].map(row => ({
            session_id: row.session_id, questionnaire_type: row.questionnaire_type, label: row.label, current_phase: row.current_phase,
            updated_at: '2026-10-06T09:00:00Z', practice_notebook_id: row.notebook_context === 'practice' ? row.practice_notebook_id : null,
        })));
        if (url.pathname.startsWith('/api/session/frozen/')) return json(snapshots.get(url.pathname.split('/').at(-1)) ?? null);
        if (url.pathname === '/api/chat/stream') {
            const reply = `Risposta: ${body.message}`;
            return route.fulfill({ contentType: 'text/event-stream', body: stream({ conversation_id: 'practice-demo' }) + stream({ display: reply }) + stream({ done: true, response: reply, conversation_id: 'practice-demo' }) });
        }
        if (url.pathname === '/api/admin/groups') return json([
            { id: 31, name: '3B', code: 'GR-FIX31', school: 'Liceo Demo', context_visible_to_students: true, is_active: true, members_count: 0 },
            { id: 32, name: '4A', code: 'GR-FIX32', school: null, context_visible_to_students: false, is_active: true, members_count: 1 },
        ]);
        if (url.pathname === '/api/teacher/groups/32/settings') return json({ group_id: 32, revision: 1, disabled_tool_keys: [], tools: [] });
        if (url.pathname === '/api/teacher/groups/32/practice-notebooks') {
            if (store.listFailure) return json({ detail: 'fixture error' }, store.listFailure);
            return json(store.rows.filter(row => !row.archived_at && row.group_ids.includes(32))
                .map(({ id, title, data }) => ({ id, title, data })));
        }
        if (url.pathname === '/api/admin/groups/32/students') return json({
            students: [{ username: 'iscritto.fixture', telegram_linked: false, learner_profile: null, results: [] }],
        });
        if (url.pathname === '/api/admin/groups/32/invitations') return json([{ id: 1, email: 'attesa@example.org', invited_by: 'fixture', created_at: null, sent_at: null }]);
        if (url.pathname === '/api/user/account-preferences') return json({ counselor_ready: true, notebook_ready: true, counselor_id: 1 });
        if (url.pathname === '/api/orientation/status') return json(compass
            ? { required: true, completed: false, in_progress_session_id: 'b1', latest_session_id: 'b1' }
            : { required: false, completed: true });
        const session = { session_id: 'b1', language: lang, counselor_id: 1, status: 'in_progress', messages: [{ role: 'assistant', content: 'Benvenuto.' }], recommendations: [], created_at: '2026-10-05T10:00:00Z' };
        if (url.pathname === '/api/orientation/sessions/b1') return json(session);
        if (url.pathname === '/api/orientation/sessions/b1/message') return json({ ...session, messages: [...session.messages, { role: 'user', content: body.message }, { role: 'assistant', content: 'Partiamo.' }] });
        if (url.pathname === '/api/teacher/practice-notebooks') {
            if (!teacher) return json({ detail: 'forbidden' }, 403);
            if (method === 'POST') {
                const row = { id: store.nextId++, title: body.title, data: body.data, group_ids: body.group_ids ?? [], archived_at: null };
                store.rows.unshift(row);
                return json(row, 201);
            }
            const all = url.searchParams.get('include_archived') === 'true';
            return json(store.rows.filter(row => all || !row.archived_at));
        }
        const classMatch = url.pathname.match(/^\/api\/teacher\/practice-notebooks\/(\d+)\/classes\/(\d+)$/);
        if (classMatch) {
            if (store.classSaveFailure) return json({ detail: 'fixture error' }, store.classSaveFailure);
            const row = store.rows.find(item => item.id === Number(classMatch[1]));
            const groupId = Number(classMatch[2]);
            if (!row) return json({ detail: 'not found' }, 404);
            row.group_ids = body.linked ? [...new Set([...row.group_ids, groupId])] : row.group_ids.filter(id => id !== groupId);
            return json(row);
        }
        const resultsMatch = url.pathname.match(/^\/api\/teacher\/practice-notebooks\/(\d+)\/results(?:\/(\d+))?$/);
        if (resultsMatch) {
            const notebookId = Number(resultsMatch[1]);
            if (method === 'PUT') {
                const row = store.results.find(row => row.notebook_id === notebookId && row.id === Number(resultsMatch[2]));
                if (!row) return json({ detail: 'not found' }, 404);
                row.scores = body.scores;
                return json(row);
            }
            if (method === 'POST') {
                const row = { id: store.nextResultId++, notebook_id: notebookId, session_id: body.session_id || `s-${store.nextResultId}`, created_at: '2026-10-06T09:00:00Z', ...body };
                store.results.unshift(row);
                return json(row, 201);
            }
            if (method === 'DELETE') {
                store.results = store.results.filter(row => row.id !== Number(resultsMatch[2]));
                return json({ deleted: Number(resultsMatch[2]) });
            }
            const type = url.searchParams.get('questionnaire_type');
            return json(store.results.filter(row => row.notebook_id === notebookId && (!type || row.questionnaire_type === type)));
        }
        const match = url.pathname.match(/^\/api\/teacher\/practice-notebooks\/(\d+)$/);
        if (match) {
            const row = store.rows.find(item => item.id === Number(match[1]));
            if (!row) return json({ detail: 'not found' }, 404);
            if (method === 'DELETE') {
                store.rows = store.rows.filter(item => item !== row);
                return json({ deleted: row.id });
            }
            if (body.title !== undefined) row.title = body.title;
            if (body.data !== undefined) row.data = body.data;
            if (body.group_ids !== undefined) row.group_ids = body.group_ids;
            if (body.archived !== undefined) row.archived_at = body.archived ? '2026-10-05T10:00:00Z' : null;
            return json(row);
        }
        return json([]);
    });
    return { errors, requests, store, snapshots };
}

test('il docente crea, modifica, archivia, ripristina ed elimina i taccuini di prova', async () => {
    const page = await browser.newPage({ viewport: { width: 1440, height: 950 } });
    const { errors, requests, store } = await prepare(page);
    page.on('dialog', dialog => dialog.accept());
    await page.goto(`${origin}/docente/taccuini-prova`, { waitUntil: 'networkidle' });
    await page.getByRole('heading', { level: 1, name: 'Profili studenti di prova' }).waitFor();
    const giulia = page.getByRole('link', { name: 'Giulia, 3ª liceo' });
    assert.equal(await giulia.getAttribute('href'), '/docente/taccuini-prova/1');
    assert.ok(await page.getByText('Ansia da verifica').isVisible());
    await giulia.getByText('Nessun profilo', { exact: true }).waitFor();

    await page.getByRole('button', { name: 'Nuovo profilo studente di prova' }).click();
    await page.getByLabel('Nome dello studente immaginario').fill('  Marco, adulto in formazione ');
    await page.locator('#practice-notebook-strengths').fill('Curioso');
    await page.getByRole('button', { name: 'Salva', exact: true }).click();
    await page.getByRole('link', { name: 'Marco, adulto in formazione' }).click();
    const created = requests.find(r => r.method === 'POST');
    assert.deepEqual(created.body, { title: 'Marco, adulto in formazione', data: { strengths: 'Curioso' }, group_ids: [] });

    await page.waitForURL('**/docente/taccuini-prova/2');
    const marco = page.locator('[data-practice-notebook="2"]');
    await marco.getByRole('heading', { name: 'Marco, adulto in formazione' }).waitFor();
    await marco.locator('[data-practice-chats]').getByText('Nessuna chat con questo studente.', { exact: false }).waitFor();
    await marco.locator('[aria-labelledby="practice-who-heading"]').getByRole('button', { name: 'Modifica' }).click();
    await page.getByLabel('Nome dello studente immaginario').fill('Marco B.');
    await page.getByRole('button', { name: 'Salva', exact: true }).click();
    await marco.getByRole('heading', { name: 'Marco B.' }).waitFor();

    await marco.getByRole('button', { name: 'Archivia questo profilo studente di prova' }).click();
    await page.waitForURL('**/docente/taccuini-prova');
    await page.getByRole('heading', { name: 'Archiviati (1)' }).waitFor();
    await page.getByRole('link', { name: 'Marco B.' }).click();
    await marco.getByRole('button', { name: 'Ripristina' }).click();
    await marco.getByRole('button', { name: 'Archivia questo profilo studente di prova' }).click();
    await page.waitForURL('**/docente/taccuini-prova');
    await page.getByRole('link', { name: 'Marco B.' }).click();
    await marco.getByRole('button', { name: 'Elimina' }).click();
    await marco.getByRole('group', { name: 'Eliminare definitivamente questo taccuino di prova?' }).getByRole('button').first().click();
    await page.waitForURL('**/docente/taccuini-prova');
    await page.getByRole('link', { name: 'Giulia, 3ª liceo' }).waitFor();
    assert.equal(await page.getByRole('link', { name: 'Marco B.' }).count(), 0);
    assert.deepEqual(store.rows.map(row => row.id), [1]);
    assert.deepEqual(errors, []);
    await page.close();
});

test('la pagina dello studente elenca tutti gli strumenti e i vecchi link all\'ancora ci arrivano', async () => {
    const page = await browser.newPage({ viewport: { width: 1440, height: 950 } });
    const { errors, store } = await prepare(page);
    store.results.push({ id: 91, notebook_id: 1, questionnaire_type: 'QAP', scores: { AD1: 8 }, session_id: 'profile-91', source: 'manual' });
    await page.goto(`${origin}/docente/taccuini-prova#practice-notebook-1`, { waitUntil: 'networkidle' });
    await page.waitForURL('**/docente/taccuini-prova/1');
    const start = page.getByTestId('practice-start-section');
    await start.locator('a[href="/?start=SAVICKAS&practice_notebook_id=1"]').waitFor();
    await start.locator('a[href="/?start=QAP&practice_notebook_id=1&practice_result_id=91"]').waitFor();
    await start.locator('a[href="/docente/taccuini-prova/1?profilo=QSA#practice-profiles"]').click();
    await page.locator('[data-practice-result-editor]').waitFor();
    assert.equal(await page.locator('[data-practice-result-editor]').getByLabel('Strumento').inputValue(), 'QSA');
    assert.deepEqual(errors, []);
    await page.close();
});

test('la home docente porta alla pagina e la pagina regge 390 px in inglese', async () => {
    const page = await browser.newPage({ viewport: { width: 390, height: 844 } });
    const { errors } = await prepare(page, { lang: 'en' });
    await page.goto(`${origin}/docente`, { waitUntil: 'networkidle' });
    assert.equal(await page.getByRole('link', { name: 'Practice gym: imaginary students' }).getAttribute('href'), '/docente/taccuini-prova');
    await page.goto(`${origin}/docente/taccuini-prova`, { waitUntil: 'networkidle' });
    await page.getByRole('heading', { level: 1, name: 'Practice notebooks' }).waitFor();
    await page.getByRole('button', { name: 'New test student' }).waitFor();
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    assert.deepEqual(errors, []);
    await page.close();
});

test('uno studente non vede la pagina dei taccuini di prova', async () => {
    const page = await browser.newPage({ viewport: { width: 1440, height: 950 } });
    const { requests } = await prepare(page, { teacher: false });
    await page.goto(`${origin}/docente/taccuini-prova`, { waitUntil: 'networkidle' });
    await page.getByText('Pagina riservata a docenti, ricercatori e amministratori.', { exact: true }).waitFor();
    assert.equal(requests.filter(r => r.path.startsWith('/api/teacher/practice-notebooks')).length, 0);
    await page.close();
});

test('nella Bussola il docente sceglie «Prova» e il turno porta il taccuino scelto', async () => {
    const page = await browser.newPage({ viewport: { width: 1440, height: 950 } });
    const { errors, requests } = await prepare(page, { compass: true });
    await page.goto(`${origin}/bussola`, { waitUntil: 'networkidle' });
    await page.locator('#bussola-composer').waitFor();
    await page.getByRole('button', { name: 'Opzioni' }).click();
    await page.getByRole('button', { name: /^Taccuino nel contesto: / }).click();
    const selector = page.getByRole('radiogroup', { name: 'Taccuino nel contesto' });
    assert.deepEqual(await selector.getByRole('radio').allTextContents(), ['Predefinito', 'Prova']);
    await selector.getByRole('radio', { name: /Prova/ }).click();
    const picker = page.locator('[data-practice-notebook-picker]');
    await picker.getByRole('combobox').waitFor();
    assert.equal(await picker.getByRole('combobox').inputValue(), '1');
    assert.ok(await picker.getByText('Simulazione: il modello sa che lo studente è immaginario.').isVisible());
    assert.equal(await picker.getByRole('link', { name: 'Gestisci i taccuini di prova' }).getAttribute('href'), '/docente/taccuini-prova');
    await page.keyboard.press('Escape');
    await page.keyboard.press('Escape');
    await page.locator('#bussola-composer').fill('Da dove parto?');
    await page.locator('#bussola-composer').press('Enter');
    await page.getByLabel('Bussola CounselorBot').getByText('Partiamo.').waitFor();
    const sent = requests.find(r => r.path === '/api/orientation/sessions/b1/message');
    assert.equal(sent.body.notebook_context, 'practice');
    assert.equal(sent.body.practice_notebook_id, 1);
    assert.deepEqual(errors, []);
    await page.close();
});

test('nella Bussola uno studente non vede la scelta e non la invia', async () => {
    const page = await browser.newPage({ viewport: { width: 1440, height: 950 } });
    const { requests } = await prepare(page, {
        teacher: false,
        compass: true,
        initStorage: { 'cb-notebook-context': 'practice', 'cb-practice-notebook-id': '1' },
    });
    await page.goto(`${origin}/bussola`, { waitUntil: 'networkidle' });
    await page.locator('#bussola-composer').waitFor();
    await page.getByRole('button', { name: 'Opzioni' }).click();
    assert.equal(await page.getByRole('radiogroup', { name: 'Taccuino nel contesto' }).count(), 0);
    await page.keyboard.press('Escape');
    await page.locator('#bussola-composer').fill('Da dove parto?');
    await page.locator('#bussola-composer').press('Enter');
    await page.getByLabel('Bussola CounselorBot').getByText('Partiamo.').waitFor();
    const sent = requests.find(r => r.path === '/api/orientation/sessions/b1/message');
    assert.equal(sent.body.notebook_context, undefined);
    assert.equal(sent.body.practice_notebook_id, undefined);
    await page.close();
});

// Chat guidata ripresa: stessa scelta nel popover Opzioni (la docenza non la offre, #903).
const stream = data => `data: ${JSON.stringify(data)}\n\n`;
async function guidedChat(page) {
    page.setDefaultTimeout(20000);
    const state = { errors: [], writes: [] };
    page.on('pageerror', error => state.errors.push(error.message));
    await page.addInitScript(() => {
        localStorage.setItem('cb_lang', 'it');
        localStorage.setItem('cb_theme', 'light');
        localStorage.setItem('counselorbot_selected_counselor', '1');
        localStorage.setItem('counselorbot_resume', JSON.stringify({ instrument: 'OBIETTIVO_STUDIO', experience: 'standard', sessionId: 'practice-chat', counselorId: 1 }));
    });
    await page.route('**/*', async route => {
        const request = route.request(); const url = new URL(request.url());
        if (url.origin !== origin) return route.abort();
        if (!url.pathname.startsWith('/api/')) return request.method() === 'GET' ? route.continue() : route.abort();
        const path = url.pathname.slice(4); let data = [];
        if (request.method() !== 'GET') {
            state.writes.push({ path, body: request.postDataJSON() });
            if (path === '/chat/stream') {
                const reply = `Risposta: ${request.postDataJSON().message}`;
                return route.fulfill({ contentType: 'text/event-stream', body: stream({ conversation_id: 'practice-demo' }) + stream({ display: reply }) + stream({ done: true, response: reply, conversation_id: 'practice-demo' }) });
            }
            return route.fulfill({ json: request.postDataJSON() ?? {} });
        }
        if (path === '/auth/me') data = { authenticated: true, username: 'teacher.fixture', name: 'Teacher Demo', is_admin: false, groups: ['docenti'] };
        else if (path === '/user/account-preferences') data = { counselor_id: 1, counselor_ready: true, notebook_ready: true, setup_completed: true };
        else if (path === '/orientation/status') data = { required: false, completed: true };
        else if (path === '/counselors') data = [{ id: 1, name: 'Demo', slug: 'fixture', language: ['*'], suitable: true, is_active: true }];
        else if (path === '/user/teacher-notebook') data = null;
        else if (path === '/session/frozen/practice-chat') data = null;
        else if (path === '/teacher/practice-notebooks') data = [{ id: 5, title: 'Sara, prima superiore', data: {}, archived_at: null }, { id: 6, title: 'Luca, adulto', data: {}, archived_at: null }];
        else if (path === '/qsa/guided-ui-texts') data = { guided_steps: [{ id: 'intro', label: 'Introduzione', sort_order: 0, system_prompt_mode: 'generic' }] };
        else if (path.startsWith('/memory/') || path === '/telegram/bot-info') data = {};
        else if (path.endsWith('/recommendations')) data = { reading: [], strategy: [] };
        else if (path === '/tavolo/enabled') data = { enabled: false };
        return route.fulfill({ json: data });
    });
    return state;
}

test('nella chat guidata il docente sceglie «Prova» e un taccuino: turno e snapshot lo portano', async () => {
    const page = await browser.newPage({ viewport: { width: 1440, height: 1050 } });
    const state = await guidedChat(page);
    await page.goto(`${origin}/?resume=1`, { waitUntil: 'domcontentloaded' });
    await page.getByRole('button', { name: 'Inizia', exact: true }).click();
    await page.locator('#guided-composer').waitFor();
    await page.getByRole('button', { name: 'Opzioni' }).click();
    await page.getByRole('button', { name: /^Taccuino nel contesto: / }).click();
    const selector = page.getByRole('radiogroup', { name: 'Taccuino nel contesto' });
    assert.deepEqual(await selector.getByRole('radio').allTextContents(), ['Predefinito', 'Studente', 'Docente', 'Prova', 'Nessuno']);
    await selector.getByRole('radio', { name: /Prova/ }).click();
    const picker = page.locator('[data-practice-notebook-picker]').getByRole('combobox');
    await picker.waitFor();
    await picker.selectOption('6');
    assert.equal(await page.evaluate(() => localStorage.getItem('cb-practice-notebook-id')), '6');
    assert.equal(await page.evaluate(() => localStorage.getItem('cb-notebook-context')), 'practice');
    await page.keyboard.press('Escape');
    await page.keyboard.press('Escape');
    await page.locator('#guided-composer').fill('Proviamo');
    await page.locator('#guided-composer').press('Enter');
    await page.getByRole('log').getByText('Risposta: Proviamo', { exact: true }).waitFor();
    const turn = state.writes.filter(w => w.path === '/chat/stream').at(-1).body;
    assert.equal(turn.notebook_context, 'practice');
    assert.equal(turn.practice_notebook_id, 6);
    // Autosalvataggio della sessione ~1,5 s dopo il turno.
    await page.waitForTimeout(2500);
    const frozen = state.writes.filter(w => w.path === '/session/freeze').at(-1)?.body;
    assert.equal(frozen?.notebook_context, 'practice');
    assert.equal(frozen?.practice_notebook_id, 6);
    assert.deepEqual(state.errors, []);
    await page.close();
});

test('le spunte della Palestra salvano subito il taccuino che si legge nella classe', async () => {
    const page = await browser.newPage({ viewport: { width: 390, height: 900 } });
    const { errors, requests, store } = await prepare(page);
    await page.goto(`${origin}/docente/taccuini-prova/1`, { waitUntil: 'networkidle' });
    const card = page.locator('[data-practice-notebook="1"]');
    const classes = card.getByRole('group', { name: 'Classi per la simulazione' });
    assert.ok(requests.some(r => r.path === '/api/admin/groups' && r.search === '?own=true'));
    await classes.getByRole('checkbox', { name: /3B — Liceo Demo/ }).click();
    await classes.locator('label').filter({ hasText: '3B — Liceo Demo' }).locator('input:checked:enabled').waitFor();
    const checkbox = classes.getByRole('checkbox', { name: /4A/ });
    store.classSaveFailure = 404;
    await checkbox.click();
    await classes.getByRole('alert').filter({ hasText: /Impossibile salvare la condivisione/ }).waitFor();
    assert.equal(await checkbox.isChecked(), false);

    store.classSaveFailure = null;
    await checkbox.click();
    await classes.locator('label').filter({ hasText: '4A' }).locator('input:checked:enabled').waitFor();
    assert.equal(await checkbox.isChecked(), true);
    assert.ok(await classes.getByText('contesto non condiviso con gli studenti: non entra nella chat').isVisible());
    assert.deepEqual(requests.filter(r => r.method === 'PUT').at(-1).body, { linked: true });
    assert.deepEqual(store.rows[0].group_ids, [31, 32]);
    await card.getByRole('button', { name: 'Modifica' }).click();
    assert.ok(await checkbox.isVisible());
    await card.getByRole('button', { name: 'Annulla', exact: true }).click();
    await page.reload({ waitUntil: 'networkidle' });
    assert.ok(await checkbox.isChecked());

    store.rows.unshift(
        { id: 2, title: 'Simulato in un’altra classe', data: {}, group_ids: [31], archived_at: null },
        { id: 3, title: 'Simulato archiviato', data: {}, group_ids: [32], archived_at: '2026-10-06T09:00:00Z' },
    );
    await page.goto(`${origin}/docente/classi/32?tab=students`, { waitUntil: 'networkidle' });
    const practiceStudents = page.getByRole('region', { name: 'Studenti di prova' });
    // #838: real students (with the add-by-email field), pending invitations, test students.
    const blocks = page.locator('section[aria-labelledby^="class-"]');
    assert.deepEqual(await blocks.evaluateAll(nodes => nodes.map(node => node.getAttribute('aria-labelledby'))),
        ['class-real-students-heading', 'class-pending-invitations-heading', 'class-practice-students-heading']);
    assert.equal(await blocks.first().getByLabel('Email dello studente').count(), 1);
    const pending = page.getByRole('region', { name: 'Inviti in attesa' });
    assert.ok(await pending.getByText('attesa@example.org', { exact: true }).isVisible());
    // Flat layout (#962): the two sections are marked by distinct role badges, not a tint.
    assert.ok(await practiceStudents.locator('[data-role-badge="test"]').count() >= 1);
    assert.ok(await pending.locator('[data-role-badge="teacher"]').count() >= 1);
    const notebook = practiceStudents.locator('summary').filter({ hasText: 'Giulia, 3ª liceo' });
    await notebook.click();
    assert.equal(await practiceStudents.getByRole('listitem').count(), 1);
    assert.ok(await practiceStudents.getByText('Ansia da verifica', { exact: true }).isVisible());
    assert.equal(await practiceStudents.getByRole('link').count(), 0);
    const participants = page.locator('[data-class-results-panel]');
    await participants.getByRole('button', { name: 'Elenco partecipanti', exact: true }).click();
    assert.ok(await participants.getByText('iscritto.fixture', { exact: true }).isVisible());
    assert.equal(await participants.getByText('Giulia, 3ª liceo').count(), 0);
    assert.equal(await participants.getByRole('heading', { name: 'Partecipanti', exact: true })
        .locator('xpath=following-sibling::span').textContent(), '1');
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));

    assert.ok(requests.some(r => r.path === '/api/teacher/groups/32/practice-notebooks'));
    assert.equal(new URL(page.url()).pathname, '/docente/classi/32');
    assert.deepEqual(errors, []);
    await page.close();
});

test('la classe distingue un errore di caricamento dei taccuini da un elenco vuoto', async () => {
    const page = await browser.newPage();
    try {
        const { store } = await prepare(page);
        store.listFailure = 500;
        await page.goto(`${origin}/docente/classi/32?tab=students`, { waitUntil: 'networkidle' });
        const practiceStudents = page.getByRole('region', { name: 'Studenti di prova' });
        await practiceStudents.getByRole('alert').getByText('Impossibile caricare i taccuini di prova.').waitFor();
        await page.locator('[data-class-results-panel]').getByRole('heading', { name: 'Partecipanti', exact: true }).waitFor();

        store.listFailure = null;
        await practiceStudents.getByRole('button', { name: 'Riprova' }).click();
        await practiceStudents.getByText(/Per collegare un profilo/).waitFor();
        assert.equal(await practiceStudents.getByRole('link').count(), 0);
    } finally {
        await page.close();
    }
});

test('il repertorio: profilo generato e ritoccato, poi eliminato', async () => {
    const page = await browser.newPage({ viewport: { width: 1440, height: 1100 } });
    const { errors, requests, store } = await prepare(page);
    page.on('dialog', dialog => dialog.accept());
    await page.goto(`${origin}/docente/taccuini-prova/1`, { waitUntil: 'networkidle' });
    const repertoire = page.locator('[data-practice-notebook="1"] [data-practice-repertoire]');
    await repertoire.getByText('Nessun profilo ancora.').waitFor();
    await repertoire.getByRole('button', { name: 'Aggiungi profilo' }).click();
    const saveButtons = repertoire.getByRole('button', { name: 'Salva', exact: true });
    await saveButtons.first().waitFor();
    assert.equal(await saveButtons.first().locator('svg.lucide-save').count(), 1);
    assert.equal(await saveButtons.first().locator('svg.lucide-arrow-right').count(), 0);
    await repertoire.getByLabel('Strumento').selectOption('ZTPI');
    await repertoire.getByRole('button', { name: 'Genera un profilo plausibile' }).click();
    const first = repertoire.locator('input[type="text"], input[inputmode], input').first();
    await first.fill('9');
    await saveButtons.first().click();
    await repertoire.locator('[data-practice-result]').first().waitFor();
    await repertoire.getByRole('status').getByText('Salvato', { exact: true }).waitFor();
    assert.equal(new URL(page.url()).pathname, '/docente/taccuini-prova/1');
    await repertoire.getByRole('link', { name: 'Avvia chat guidata', exact: true }).waitFor();
    const generated = requests.filter(r => r.method === 'POST' && r.path.endsWith('/results')).at(-1).body;
    assert.equal(generated.questionnaire_type, 'ZTPI');
    assert.equal(generated.source, 'generated');
    assert.equal(Object.values(generated.scores)[0], 9);
    assert.ok(Object.values(generated.scores).every(v => v >= 1 && v <= 9));
    assert.ok(await repertoire.getByText('generato').first().isVisible());
    await page.reload({ waitUntil: 'networkidle' });
    const row = page.locator('[data-practice-result]').first();
    await row.getByRole('button', { name: 'Modifica' }).click();
    const editor = page.locator('[data-practice-result-editor]');
    assert.equal(await editor.locator('form input').first().inputValue(), '9');
    await editor.locator('form input').first().fill('4');
    assert.equal(store.results[0].scores.T1, 9);
    await editor.getByRole('button', { name: 'Salva' }).first().click();
    await editor.waitFor({ state: 'detached' });
    assert.equal(store.results[0].scores.T1, 4);
    await page.reload({ waitUntil: 'networkidle' });
    await page.locator('[data-practice-result]').first().getByText('T1 4', { exact: false }).waitFor();
    assert.equal(new URL(page.url()).pathname, '/docente/taccuini-prova/1');
    assert.equal(await page.locator('#guided-composer, #score-form, [data-testid="chat-settings"]').count(), 0);
    // Il layout aggiorna le preferenze dell'account anche dopo la ricarica.
    assert.deepEqual(requests.filter(r => r.method !== 'GET'
        && !(r.method === 'PUT' && r.path === '/api/user/account-preferences')
        && !r.path.startsWith('/api/teacher/practice-notebooks/'))
        .map(({ method, path }) => ({ method, path })), []);
    // La bozza personale della compilazione non viene toccata.
    assert.equal(await page.evaluate(() => Object.keys(localStorage).filter(k => k.includes('score')).length), 0);
    await repertoire.locator('[data-practice-result]').first().getByRole('button', { name: 'Elimina' }).click();
    await repertoire.getByRole('group', { name: 'Eliminare questo profilo dal repertorio?' }).getByRole('button').first().click();
    await repertoire.getByText('Nessun profilo ancora.').waitFor();
    assert.equal(store.results.length, 0);
    assert.deepEqual(errors, []);
    await page.close();
});

test('avvio in prova: scelta dello studente simulato, profilo del repertorio accanto ai propri, nessuna compilazione salvata', async () => {
    const page = await browser.newPage({ viewport: { width: 1440, height: 1050 } });
    const state = await guidedChat(page);
    await page.route('**/api/user/questionnaire-results', route => route.fulfill({ json: [
        { id: 70, session_id: 'own-1', questionnaire_type: 'QSA', scores: { C1: 3 }, submitted_at: '2026-09-01T10:00:00Z' },
    ] }));
    await page.route('**/api/teacher/practice-notebooks/6/results*', route => route.fulfill({ json: [
        { id: 91, notebook_id: 6, questionnaire_type: 'QSA', scores: { C1: 8, C2: 2 }, session_id: 'p-91', source: 'generated', created_at: '2026-10-05T10:00:00Z' },
    ] }));
    await page.goto(`${origin}/?start=QSA`, { waitUntil: 'domcontentloaded' });
    const student = page.locator('[data-practice-student]');
    await student.waitFor();
    await student.getByRole('combobox').selectOption('6');
    assert.equal(await page.evaluate(() => localStorage.getItem('cb-notebook-context')), 'practice');
    assert.ok(await student.getByText('In prova: i punteggi che inserisci o carichi ora vanno nel repertorio di «Luca, adulto»', { exact: false }).isVisible());
    // Entrambi gli elenchi: profili del taccuino e risultati personali.
    await page.getByRole('button', { name: /Profili di «Luca, adulto»/ }).waitFor();
    assert.equal(await page.locator('[data-method-practice]').count(), 1);
    assert.equal(await page.getByRole('button', { name: /Riprendi dai dati precedenti/ }).count(), 1);
    await page.locator('[data-method-practice]').click();
    await page.locator('[data-method-practice] select').selectOption('91');
    await page.getByRole('button', { name: /Continua|Avanti/ }).first().click();
    await page.getByText('C1').first().waitFor();
    const saves = state.writes.filter(w => w.path === '/questionnaire-result' || w.path.endsWith('/results'));
    assert.deepEqual(saves, []);
    assert.deepEqual(state.errors, []);
    await page.close();
});

test('avvio in prova con punteggi nuovi: vanno nel repertorio, non tra le compilazioni', async () => {
    const page = await browser.newPage({ viewport: { width: 1440, height: 1050 } });
    const state = await guidedChat(page);
    await page.addInitScript(() => {
        localStorage.setItem('cb-notebook-context', 'practice');
        localStorage.setItem('cb-practice-notebook-id', '6');
    });
    await page.route('**/api/teacher/practice-notebooks/6/results*', route => route.request().method() === 'POST'
        ? route.fulfill({ status: 201, json: { id: 99, notebook_id: 6, ...route.request().postDataJSON() } })
        : route.fulfill({ json: [] }));
    await page.goto(`${origin}/?start=QSA`, { waitUntil: 'domcontentloaded' });
    await page.locator('[data-practice-student] select').waitFor();
    assert.equal(await page.locator('[data-practice-student] select').inputValue(), '6');
    await page.getByRole('button', { name: /Inserimento Manuale/ }).click();
    await page.getByRole('button', { name: 'Continua' }).first().click();
    const inputs = page.locator('#score-form input');
    await inputs.first().waitFor();
    for (let i = 0; i < await inputs.count(); i++) await inputs.nth(i).fill(String((i % 9) + 1));
    await page.getByRole('button', { name: 'Continua' }).first().click();
    await page.getByRole('button', { name: 'Continua' }).first().click();
    const settings = page.getByTestId('chat-settings');
    await settings.waitFor();
    const guided = settings.locator('button[aria-pressed]').first();
    if (await guided.count()) await guided.click();
    const saved = page.waitForRequest(r => r.method() === 'POST' && r.url().endsWith('/api/teacher/practice-notebooks/6/results'));
    await page.getByRole('button', { name: 'Inizia la conversa', exact: false }).click();
    const body = (await saved).postDataJSON();
    // La chat si apre (QSA chiede prima il percorso): nessun salvataggio personale nel frattempo.
    await page.waitForLoadState('networkidle');
    assert.equal(body.source, 'chat');
    assert.equal(body.questionnaire_type, 'QSA');
    assert.ok(body.session_id);
    assert.ok(Object.keys(body.scores).length > 10);
    assert.equal(state.writes.filter(w => w.path === '/questionnaire-result').length, 0);
    assert.deepEqual(state.errors, []);
    await page.close();
});

// Strumenti senza punteggi (#837): stessa schermata del metodo, con lo studente di prova.
async function openUnscoredChat(page, message) {
    await page.getByRole('button', { name: 'Chat Guidata', exact: true }).click();
    const start = page.getByRole('button', { name: 'Inizia', exact: true });
    await Promise.race([start.waitFor(), page.locator('#guided-composer').waitFor()]);
    if (await start.isVisible()) await start.click();
    await page.locator('#guided-composer').fill(message);
    await page.locator('#guided-composer').press('Enter');
    // SAVICKAS avvolge la risposta dello studente nelle istruzioni del passo.
    await page.getByRole('log').getByText(message).last().waitFor();
}

test('strumento senza punteggi: il docente crea uno studente di prova e la chat gira sul suo taccuino', async () => {
    const page = await browser.newPage({ viewport: { width: 390, height: 900 } });
    const { errors, requests } = await prepare(page, { initStorage: { counselorbot_selected_counselor: '1' } });
    await page.goto(`${origin}/?start=SAVICKAS`, { waitUntil: 'domcontentloaded' });
    const student = page.locator('[data-practice-student]');
    await student.getByRole('combobox').selectOption('new');
    await student.getByRole('textbox', { name: 'Nome del profilo studente di prova' }).fill('Marta, quarta');
    await student.getByRole('button', { name: 'Crea' }).click();
    await page.getByRole('button', { name: /Inizia come «Marta, quarta»/ }).waitFor();
    const created = requests.find(r => r.method === 'POST' && r.path === '/api/teacher/practice-notebooks');
    assert.equal(created.body.title, 'Marta, quarta');
    assert.equal(await student.getByRole('combobox').inputValue(), '2');
    assert.equal(await page.evaluate(() => localStorage.getItem('cb-notebook-context')), 'practice');
    assert.equal(await page.evaluate(() => localStorage.getItem('cb-practice-notebook-id')), '2');
    assert.equal(await page.locator('[data-role-badge="test"]').count(), 1);
    await page.getByRole('button', { name: 'Continua', exact: true }).click();
    await openUnscoredChat(page, 'Provo come Marta');
    const turn = requests.filter(r => r.path === '/api/chat/stream').at(-1).body;
    assert.equal(turn.questionnaire_type, 'SAVICKAS');
    assert.equal(turn.notebook_context, 'practice');
    assert.equal(turn.practice_notebook_id, 2);
    // Nulla sull'account del docente.
    assert.equal(requests.filter(r => r.method === 'POST' && r.path === '/api/questionnaire-result').length, 0);
    assert.deepEqual(errors, []);
    await page.close();
});

test('strumento senza punteggi: «Nessuno» avvia la chat sul proprio account anche con un taccuino ricordato', async () => {
    const page = await browser.newPage({ viewport: { width: 1440, height: 1050 } });
    const { errors, requests } = await prepare(page, { initStorage: {
        counselorbot_selected_counselor: '1', 'cb-notebook-context': 'practice', 'cb-practice-notebook-id': '1',
    } });
    await page.goto(`${origin}/?start=SAVICKAS`, { waitUntil: 'domcontentloaded' });
    const student = page.locator('[data-practice-student]');
    await page.getByRole('button', { name: /Inizia come «Giulia, 3ª liceo»/ }).waitFor();
    assert.equal(await student.getByRole('combobox').inputValue(), '1');
    await student.getByRole('combobox').selectOption('');
    assert.equal(await page.getByRole('button', { name: /Inizia come/ }).count(), 0);
    assert.equal(await page.getByRole('button', { name: /Inizia con i miei dati/ }).getAttribute('aria-pressed'), 'true');
    await page.getByRole('button', { name: 'Continua', exact: true }).click();
    await openUnscoredChat(page, 'Provo con i miei dati');
    const turn = requests.filter(r => r.path === '/api/chat/stream').at(-1).body;
    assert.equal(turn.questionnaire_type, 'SAVICKAS');
    assert.notEqual(turn.notebook_context, 'practice');
    assert.equal(turn.practice_notebook_id, undefined);
    assert.equal(requests.filter(r => r.method === 'POST' && r.path === '/api/questionnaire-result').length, 1);
    assert.deepEqual(errors, []);
    await page.close();
});

const qapProfile = { id: 91, notebook_id: 1, questionnaire_type: 'QAP', scores: { AD1: 8, AD2: 3, AD3: 6, AD4: 4 }, session_id: 'profile-91', source: 'generated', created_at: '2026-10-13T08:00:00Z' };

test('dal profilo: nuova chat guidata, turni e ripresa usano il taccuino e i punteggi corretti', async () => {
    const page = await browser.newPage({ viewport: { width: 390, height: 900 } });
    const { errors, requests, store, snapshots } = await prepare(page, { initStorage: {
        'cb-notebook-context': 'teacher', 'cb-practice-notebook-id': '2',
        'counselorbot_selected_counselor': '1',
    } });
    store.results.push({ ...qapProfile });
    await page.goto(`${origin}/docente/taccuini-prova/1`, { waitUntil: 'networkidle' });
    const profile = page.locator('[data-practice-result="91"]');
    await profile.getByRole('link', { name: 'Avvia chat guidata' }).click();
    await page.getByText('AD1', { exact: true }).first().waitFor();
    assert.equal(await page.locator('[data-practice-student]').count(), 0);
    await page.getByRole('button', { name: 'Continua', exact: true }).click();
    await page.getByTestId('chat-settings').waitFor();
    await page.getByRole('button', { name: 'Inizia la conversa', exact: false }).click();
    const start = page.getByRole('button', { name: 'Inizia', exact: true });
    if (await start.isVisible()) await start.click();
    await page.locator('#guided-composer').waitFor();
    await page.locator('#guided-composer').fill('Provo questo profilo');
    await page.locator('#guided-composer').press('Enter');
    await page.getByRole('log').getByText('Risposta: Provo questo profilo', { exact: true }).waitFor();
    const turn = requests.filter(r => r.path === '/api/chat/stream').at(-1).body;
    assert.equal(turn.notebook_context, 'practice');
    assert.equal(turn.practice_notebook_id, 1);
    assert.equal(turn.questionnaire_type, 'QAP');
    assert.notEqual(turn.session_id, qapProfile.session_id);
    await page.waitForTimeout(2500);
    const snapshot = snapshots.get(turn.session_id);
    assert.equal(snapshot.notebook_context, 'practice');
    assert.equal(snapshot.practice_notebook_id, 1);
    assert.deepEqual(snapshot.scores, qapProfile.scores);
    assert.equal(snapshot.experience, 'standard');
    // Un'altra scelta del browser non deve sovrascrivere il contesto congelato.
    await page.evaluate(() => { localStorage.setItem('cb-notebook-context', 'teacher'); localStorage.setItem('cb-practice-notebook-id', '2'); });
    // La chat si ritrova sotto lo studente simulato, nell'area docente.
    await page.goto(`${origin}/docente/taccuini-prova/1`, { waitUntil: 'networkidle' });
    const chats = page.locator('[data-practice-notebook="1"] [data-practice-chats]');
    await chats.getByRole('heading', { name: 'Chat guidate di prova' }).waitFor();
    const reopen = chats.locator(`[data-practice-chat="${turn.session_id}"]`).getByRole('link', { name: 'Riapri la conversazione' });
    assert.equal(await reopen.getAttribute('href'), `/?frozen=${turn.session_id}`);
    await reopen.click();
    await page.getByRole('log').getByText('Risposta: Provo questo profilo', { exact: true }).waitFor();
    await page.locator('#guided-composer').waitFor();
    await page.locator('#guided-composer').fill('Continuo la prova');
    await page.locator('#guided-composer').press('Enter');
    await page.getByRole('log').getByText('Risposta: Continuo la prova', { exact: true }).waitFor();
    const continued = requests.filter(r => r.path === '/api/chat/stream').at(-1).body;
    assert.equal(continued.notebook_context, 'practice');
    assert.equal(continued.practice_notebook_id, 1);
    assert.equal(continued.session_id, turn.session_id);
    assert.equal(store.results.length, 1);
    assert.equal(requests.filter(r => r.method === 'POST' && (r.path.endsWith('/results') || r.path === '/api/questionnaire-result')).length, 0);
    assert.deepEqual(errors, []);
    await page.close();
});

for (const [lang, save, cancel, saved, start] of [
    ['it', 'Salva', 'Annulla', 'Salvato', 'Avvia chat guidata'], ['en', 'Save', 'Cancel', 'Saved', 'Start guided chat'],
    ['es', 'Guardar', 'Cancelar', 'Guardado', 'Iniciar chat guiado'], ['fr', 'Enregistrer', 'Annuler', 'Enregistré', 'Démarrer le chat guidé'],
    ['de', 'Speichern', 'Abbrechen', 'Gespeichert', 'Begleiteten Chat starten'], ['sv', 'Spara', 'Avbryt', 'Sparat', 'Starta vägledd chatt'],
]) {
    test(`profilo: salvataggio e avvio localizzati a 390 px (${lang})`, async () => {
        const page = await browser.newPage({ viewport: { width: 390, height: 900 } });
        const { errors, store, requests } = await prepare(page, { lang });
        store.results.push({ ...qapProfile });
        await page.goto(`${origin}/docente/taccuini-prova/1`, { waitUntil: 'networkidle' });
        const profile = page.locator('[data-practice-result="91"]');
        await profile.getByRole('link', { name: start, exact: true }).waitFor();
        await profile.getByRole('button').first().click();
        const editor = page.locator('[data-practice-result-editor]');
        const saveButtons = editor.getByRole('button', { name: save, exact: true });
        const cancelButtons = editor.getByRole('button', { name: cancel, exact: true });
        await saveButtons.first().waitFor();
        assert.equal(await saveButtons.count(), 2);
        assert.equal(await cancelButtons.count(), 2);
        assert.equal(await saveButtons.first().locator('svg.lucide-save').count(), 1);
        assert.equal(await saveButtons.first().locator('svg.lucide-arrow-right').count(), 0);
        await editor.locator('form input').first().fill('7');
        await saveButtons.first().click();
        await editor.waitFor({ state: 'detached' });
        await page.locator('[data-practice-repertoire]').getByRole('status').getByText(saved, { exact: true }).waitFor();
        assert.equal(store.results[0].scores.AD1, 7);
        await page.reload({ waitUntil: 'networkidle' });
        await profile.getByText('AD1 7', { exact: false }).waitFor();
        await profile.getByRole('link', { name: start, exact: true }).waitFor();
        const repertoire = page.locator('[data-practice-repertoire]');
        await repertoire.getByRole('button').last().click();
        const fields = editor.locator('form input');
        await fields.first().waitFor();
        for (let i = 0; i < await fields.count(); i++) await fields.nth(i).fill('5');
        await saveButtons.last().click();
        await editor.waitFor({ state: 'detached' });
        await repertoire.getByRole('status').getByText(saved, { exact: true }).waitFor();
        await page.reload({ waitUntil: 'networkidle' });
        await page.locator('[data-practice-result="2"]').getByText('C1 5', { exact: false }).waitFor();
        assert.equal(new URL(page.url()).pathname, '/docente/taccuini-prova/1');
        assert.equal(await page.locator('#guided-composer, #score-form').count(), 0);
        assert.deepEqual(requests.filter(r => r.method !== 'GET'
            && !(r.method === 'PUT' && r.path === '/api/user/account-preferences')
            && !r.path.startsWith('/api/teacher/practice-notebooks/'))
            .map(({ method, path }) => ({ method, path })), []);
        assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
        assert.deepEqual(errors, []);
        await page.close();
    });
}

test('il modulo ordinario dei punteggi offre Continua in testa e in coda', async () => {
    const page = await browser.newPage();
    const state = await guidedChat(page);
    await page.goto(`${origin}/?start=QAP`, { waitUntil: 'domcontentloaded' });
    await page.getByRole('button', { name: /Inserimento Manuale/ }).click();
    await page.getByRole('button', { name: 'Continua', exact: true }).click();
    await page.locator('#score-form input').first().waitFor();
    const submit = page.locator('button[form="score-form"]');
    assert.equal(await submit.count(), 2);
    for (const button of [submit.first(), submit.last()]) {
        assert.equal(await button.innerText(), 'Continua');
        assert.equal(await button.locator('svg.lucide-arrow-right').count(), 1);
        assert.equal(await button.locator('svg.lucide-save').count(), 0);
    }
    await submit.last().scrollIntoViewIfNeeded();
    assert.equal(await submit.last().isVisible(), true);
    assert.deepEqual(state.writes, []);
    assert.deepEqual(state.errors, []);
    await page.close();
});

test('errore di salvataggio: bozza conservata, retry esplicito e nessun doppio submit', async () => {
    const page = await browser.newPage();
    const { errors, store } = await prepare(page);
    store.results.push({ ...qapProfile });
    let attempts = 0;
    await page.route('**/api/teacher/practice-notebooks/1/results/91', async route => {
        if (route.request().method() !== 'PUT') return route.fallback();
        attempts++;
        await new Promise(resolve => setTimeout(resolve, 400));
        if (attempts === 1) return route.fulfill({ status: 500, json: { detail: 'fixture failure' } });
        store.results[0].scores = route.request().postDataJSON().scores;
        return route.fulfill({ json: store.results[0] });
    });
    await page.goto(`${origin}/docente/taccuini-prova/1`, { waitUntil: 'networkidle' });
    await page.locator('[data-practice-result="91"]').getByRole('button', { name: 'Modifica' }).click();
    const editor = page.locator('[data-practice-result-editor]');
    await editor.locator('input').first().fill('7');
    const save = editor.getByRole('button', { name: 'Salva' }).first();
    await save.dblclick();
    await page.getByRole('alert').getByText('Operazione non riuscita. Riprova.').waitFor();
    assert.equal(attempts, 1);
    assert.equal(await editor.locator('input').first().inputValue(), '7');
    assert.equal(store.results[0].scores.AD1, 8);
    await save.click();
    await editor.waitFor({ state: 'detached' });
    assert.equal(store.results[0].scores.AD1, 7);
    assert.deepEqual(errors, []);
    await page.close();
});

for (const scenario of ['student', 'archived', 'missing', 'wrong-notebook', 'wrong-instrument']) {
    test(`il link al profilo rifiuta ${scenario} senza avviare né salvare una chat`, async () => {
        const page = await browser.newPage();
        const { requests, store, errors } = await prepare(page, { teacher: scenario !== 'student' });
        if (scenario === 'archived') store.rows[0].archived_at = '2026-10-13T08:00:00Z';
        if (scenario !== 'missing') store.results.push({ ...qapProfile, notebook_id: scenario === 'wrong-notebook' ? 2 : 1 });
        const type = scenario === 'wrong-instrument' ? 'QSA' : 'QAP';
        // Il toast dura quattro secondi: attendilo mentre la pagina carica,
        // senza far dipendere la verifica dall'inattività della rete.
        await Promise.all([
            page.getByText('Operazione non riuscita. Riprova.', { exact: false }).first().waitFor(),
            page.goto(`${origin}/?start=${type}&practice_notebook_id=1&practice_result_id=91`, { waitUntil: 'domcontentloaded' }),
        ]);
        assert.equal(await page.locator('#guided-composer').count(), 0);
        assert.equal(requests.filter(r => r.method === 'POST').length, 0);
        assert.deepEqual(errors, []);
        await page.close();
    });
}

test('flusso di annullamento e conferma modifiche non salvate in profilo e taccuino', async () => {
    const page = await browser.newPage({ viewport: { width: 1440, height: 950 } });
    const { errors } = await prepare(page);
    let dialogAction = 'accept';
    let dialogMessage = '';
    page.on('dialog', dialog => {
        dialogMessage = dialog.message();
        if (dialogAction === 'accept') dialog.accept();
        else dialog.dismiss();
    });

    await page.goto(`${origin}/docente/taccuini-prova/1`, { waitUntil: 'networkidle' });
    const repertoire = page.locator('[data-practice-notebook="1"] [data-practice-repertoire]');
    await repertoire.getByRole('button', { name: 'Aggiungi profilo' }).click();
    const editor = page.locator('[data-practice-result-editor]');
    await editor.waitFor();

    // 1. Annulla senza modifiche: chiude subito senza dialogo
    dialogMessage = '';
    await editor.getByRole('button', { name: 'Annulla' }).first().click();
    await editor.waitFor({ state: 'detached' });
    assert.equal(dialogMessage, '');

    // 2. Annulla con modifiche: chiede conferma
    await repertoire.getByRole('button', { name: 'Aggiungi profilo' }).click();
    await editor.waitFor();
    await editor.locator('input').first().fill('8');
    dialogAction = 'dismiss';
    await editor.getByRole('button', { name: 'Annulla' }).first().click();
    // Resta aperto perché l'utente ha annullato il dialogo
    assert.ok(dialogMessage.includes('modifiche non salvate'));
    assert.ok(await editor.isVisible());

    // Se l'utente accetta il dialogo, l'editor si chiude
    dialogAction = 'accept';
    await editor.getByRole('button', { name: 'Annulla' }).last().click();
    await editor.waitFor({ state: 'detached' });

    // 3. Cambio questionario con modifiche: chiede conferma
    await repertoire.getByRole('button', { name: 'Aggiungi profilo' }).click();
    await editor.waitFor();
    await editor.locator('input').first().fill('8');
    dialogAction = 'dismiss';
    await editor.getByLabel('Strumento').selectOption('ZTPI');
    assert.ok(dialogMessage.includes('modifiche non salvate'));
    assert.equal(await editor.getByLabel('Strumento').inputValue(), 'QSA');

    dialogAction = 'accept';
    await editor.getByLabel('Strumento').selectOption('ZTPI');
    assert.equal(await editor.getByLabel('Strumento').inputValue(), 'ZTPI');

    // 4. Annulla nel taccuino con modifiche: chiede conferma
    dialogAction = 'dismiss';
    const notebookCard = page.locator('[data-practice-notebook="1"]');
    await notebookCard.getByRole('button', { name: 'Modifica' }).click();
    const nbEditor = page.locator('[data-practice-notebook-editor]');
    await nbEditor.locator('#practice-notebook-title').fill('Titolo modificato');
    dialogMessage = '';
    await nbEditor.getByRole('button', { name: 'Annulla' }).click();
    assert.ok(dialogMessage.includes('modifiche non salvate'));
    assert.ok(await nbEditor.isVisible());

    dialogAction = 'accept';
    await nbEditor.getByRole('button', { name: 'Annulla' }).click();
    await nbEditor.waitFor({ state: 'detached' });

    assert.deepEqual(errors, []);
    await page.close();
});
