import assert from 'node:assert/strict';
import test from 'node:test';

// @ts-expect-error -- Node's direct TypeScript runner requires the extension.
import { createLiveRefresh, LIVE_REFRESH_INTERVAL_MS } from './use-live-refresh.ts';

// flush delle promise interne: `run` è async e viene lanciato con void.
const flush = () => new Promise<void>((resolve) => setImmediate(resolve));

function fakeInterval() {
    let handler: (() => void) | null = null;
    let delay: number | null = null;
    let cleared = 0;
    return {
        setIntervalFn: (fn: () => void, ms: number) => {
            handler = fn;
            delay = ms;
            return 1;
        },
        clearIntervalFn: () => {
            cleared += 1;
            handler = null;
        },
        tick: () => handler?.(),
        get delay() {
            return delay;
        },
        get cleared() {
            return cleared;
        },
        get armed() {
            return handler !== null;
        },
    };
}

test('il primo caricamento non è silenzioso e arma i 60 secondi', async () => {
    const clock = fakeInterval();
    const calls: boolean[] = [];
    const visible = true;
    const refreshed: number[] = [];
    const controller = createLiveRefresh({
        isVisible: () => visible,
        refresh: (silent) => {
            calls.push(silent);
            return true;
        },
        onRefreshed: (at) => refreshed.push(at),
        now: () => 1000,
        setIntervalFn: clock.setIntervalFn,
        clearIntervalFn: clock.clearIntervalFn,
    });

    controller.start();
    await flush();

    assert.deepEqual(calls, [false]);
    assert.equal(clock.delay, LIVE_REFRESH_INTERVAL_MS);
    assert.deepEqual(refreshed, [1000]);
});

test('ogni tick aggiorna in silenzio, senza toccare la pagina', async () => {
    const clock = fakeInterval();
    const calls: boolean[] = [];
    const controller = createLiveRefresh({
        isVisible: () => true,
        refresh: (silent) => {
            calls.push(silent);
            return true;
        },
        setIntervalFn: clock.setIntervalFn,
        clearIntervalFn: clock.clearIntervalFn,
    });

    controller.start();
    await flush();
    clock.tick();
    await flush();
    clock.tick();
    await flush();

    assert.deepEqual(calls, [false, true, true]);
});

test('a scheda nascosta non parte nulla e non si arma il timer', async () => {
    const clock = fakeInterval();
    const calls: boolean[] = [];
    let visible = false;
    const controller = createLiveRefresh({
        isVisible: () => visible,
        refresh: (silent) => {
            calls.push(silent);
            return true;
        },
        setIntervalFn: clock.setIntervalFn,
        clearIntervalFn: clock.clearIntervalFn,
    });

    controller.start();
    await flush();
    assert.deepEqual(calls, []);
    assert.equal(clock.armed, false);

    // Tornando visibili si carica subito (primo caricamento) e si riarma.
    visible = true;
    controller.handleVisibility();
    await flush();
    assert.deepEqual(calls, [false]);
    assert.equal(clock.armed, true);
});

test('mentre la scheda è nascosta scatta il disarmo e non si chiama la rete', async () => {
    const clock = fakeInterval();
    let calls = 0;
    let visible = true;
    const controller = createLiveRefresh({
        isVisible: () => visible,
        refresh: () => {
            calls += 1;
            return true;
        },
        setIntervalFn: clock.setIntervalFn,
        clearIntervalFn: clock.clearIntervalFn,
    });

    controller.start();
    await flush();
    assert.equal(calls, 1);

    visible = false;
    controller.handleVisibility();
    assert.equal(clock.armed, false);
    clock.tick();
    await flush();
    assert.equal(calls, 1);
});

test('tornando sulla scheda aggiorna subito e riarma il timer', async () => {
    const clock = fakeInterval();
    const calls: boolean[] = [];
    let visible = true;
    const controller = createLiveRefresh({
        isVisible: () => visible,
        refresh: (silent) => {
            calls.push(silent);
            return true;
        },
        setIntervalFn: clock.setIntervalFn,
        clearIntervalFn: clock.clearIntervalFn,
    });

    controller.start();
    await flush();
    visible = false;
    controller.handleVisibility();
    visible = true;
    controller.handleVisibility();
    await flush();

    assert.deepEqual(calls, [false, true]);
    assert.equal(clock.armed, true);
});

test('un errore di rete tiene i dati vecchi e il timer continua', async () => {
    const clock = fakeInterval();
    let fail = true;
    const visible = true;
    const refreshed: number[] = [];
    const controller = createLiveRefresh({
        isVisible: () => visible,
        refresh: () => {
            if (fail) throw new Error('offline');
            return true;
        },
        onRefreshed: (at) => refreshed.push(at),
        setIntervalFn: clock.setIntervalFn,
        clearIntervalFn: clock.clearIntervalFn,
    });

    controller.start();
    await flush();
    assert.deepEqual(refreshed, []);

    fail = false;
    clock.tick();
    await flush();
    assert.equal(refreshed.length, 1);
});
