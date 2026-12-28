/**
 * ppxai Web UI Application
 *
 * v1.14.2 - Standalone web-based chat interface
 *
 * Uses shared modules for command definitions and formatters to maintain
 * parity with VSCode extension.
 *
 * v1.14.2 Changes:
 * - Added session ID support for server session isolation
 * - Each browser tab gets unique session ID via sessionStorage
 * - All API requests now include X-Session-Id header
 *
 * v1.14.1 Changes:
 * - Added /edit command with CodeMirror 6 editor (lazy-loaded by extension)
 * - Added /context reload command to reload AGENTS.md from disk
 * - CodeMirror bundles: markdown, yaml, json, python, javascript
 * - Editor panel with save/discard toolbar, Ctrl+S support
 * - File position support: /edit filepath:line:col
 * - Path validation via POST /files/write endpoint
 *
 * v1.14.0 Changes:
 * - Fixed markdown rendering with proper list syntax (- instead of •)
 * - Added table format for /usage command (matching VSCode extension)
 * - Updated marked.js to v11.1.1
 */

// Import shared modules (loaded via script tags in index.html)
// These are available as globals: CommandRoster, ApiClient, formatters
// Or when using ES modules: import from './shared/index.js'

// Cross-language state translation lives on the AppState class itself
// (see ppxai/web/shared/app-state.js :: AppState.PYTHON_TO_JS +
// updateFromPython). This file only consumes AppState via
// `this.state.updateFromPython(pythonPayload)` — no keyMaps here.

/**
 * Stack path of an HTML preview pane: `preview://<mode>/<file>`.
 *
 * It must differ from the file's own path. RightPanelFrame keeps one view
 * per path, so a preview pushed under the plain path re-focused a code view
 * of the same file instead (coder 2026-12-28: the model opened weather.html
 * with display_file, and /preview then showed its code, never the page).
 * The mode is part of it so a static preview and a --serve one of the same
 * file stay apart.
 */
const HTML_PREVIEW_PATH_PREFIX = 'preview://';
function htmlPreviewPath(filepath, mode) {
    return `${HTML_PREVIEW_PATH_PREFIX}${mode}/${String(filepath).replace(/\\/g, '/').replace(/^\/+/, '')}`;
}

/** Views that are not files (preview://, agent://, ssh://, attachment:). */
function isSyntheticViewPath(path) {
    return /^[a-z][a-z0-9+.-]+:/i.test(String(path));
}

/**
 * Inline attachment view extending BaseView. Module-level so each
 * renderer (image / pdf / spreadsheet / presentation / word / generic)
 * builds the same shape — RightPanelFrame's promote / dedup / stack-info
 * machinery requires a real BaseView subclass.
 *
 * Hoisted out of PpxaiApp._previewAttachment in v1.18.7 so the
 * previewer dispatcher could be split into per-format renderers
 * without re-declaring this class six times. Behavior preserved.
 */
class AttachmentView extends BaseView {
    constructor(title, path, icon, mountFn) {
        super();
        this._title = title;
        this._path = path;
        this._icon = icon;
        this._mountFn = mountFn;
    }
    getTitle() { return this._title; }
    getPath() { return this._path; }
    getIcon() { return this._icon; }
    mount(container) { this._mountFn(container); }
    unmount() {}
    focus() {}
    onKeyDown() { return false; }
}

/**
 * Path prefixes under which this UI is served by a proxy, not at the root of
 * the server that answers its API calls. Both proxies strip the prefix before
 * the request reaches ppxai, so every API/websocket URL must carry it:
 *   /s/<slug>         -- the k8s coder ingress (per-user pod)
 *   /h/<host>/<id>    -- ADR 0013's local hub, proxying a remote ppxai-server
 * Without the hub case a page loaded at /h/<host>/<id>/ would silently talk
 * to the LOCAL hub server instead of the remote one (win32 live run,
 * 2026-09-28). The id patterns match ppxai/remote/{inventory,contract}.py.
 */
const CODER_PREFIX_RE = /^(\/s\/[^/]+)/;
const HUB_PREFIX_RE = /^\/h\/([a-z0-9-]{1,32})\/([A-Za-z0-9_-]{1,64})(?=\/|$)/;

function hubLocation(pathname) {
    const m = pathname.match(HUB_PREFIX_RE);
    return m ? { host: m[1], serverId: m[2], prefix: m[0] } : null;
}

function servedPathPrefix(pathname) {
    const hub = hubLocation(pathname);
    if (hub) return hub.prefix;
    return pathname.match(CODER_PREFIX_RE)?.[1] || '';
}

class PpxaiApp {
    constructor() {
        // Configuration
        // Use current page origin as server URL (since server serves the web UI).
        // When deployed under a path prefix (e.g. /s/alice/), include the prefix
        // so API calls route through the ingress to the correct per-user backend.
        // Fall back to localStorage or default only if origin is file:// or about:
        const pageOrigin = window.location.origin;
        const usePageOrigin = pageOrigin && !pageOrigin.startsWith('file:') && pageOrigin !== 'null';
        const pathPrefix = servedPathPrefix(window.location.pathname);
        this.serverUrl = usePageOrigin ? (pageOrigin + pathPrefix) : (localStorage.getItem('ppxai-server-url') || 'http://127.0.0.1:54320');

        // Session ID for server session isolation (v1.14.0)
        // Each browser tab/window gets its own session ID
        this.sessionId = sessionStorage.getItem('ppxai-session-id');
        if (!this.sessionId) {
            this.sessionId = `webapp-${generateUUID()}`;
            sessionStorage.setItem('ppxai-session-id', this.sessionId);
        }
        console.log(`[PpxaiApp] Session ID: ${this.sessionId}`);

        // Shared API client — wraps all HTTP calls to the server (v1.16.2)
        this.apiClient = new ApiClient(this.serverUrl, this.sessionId);
        // Item 40: restore the /v1 bearer token, if one was stored via
        // /token set|mint. Scoped to /v1/* inside the client (see
        // ApiClient.setApiToken for why it must not ride on UI routes).
        try {
            const storedToken = localStorage.getItem('ppxai-api-token');
            if (storedToken) this.apiClient.setApiToken(storedToken);
        } catch (_e) { /* storage unavailable (private mode) — token-less */ }

        // Stream handler — SSE client for /chat (v1.16.2)
        this.streamHandler = new StreamHandler({
            serverUrl:  this.serverUrl,
            getHeaders: (ct) => this.getSessionHeaders(ct)
        });

        // Command dispatcher — handles all slash commands (v1.16.2)
        this.commandDispatcher = new CommandDispatcher(this);

        // State — all mutable state is managed via AppState (observable Proxy)
        // Canonical fields match Python AppState (snake_case → camelCase).
        this.state = new AppState({
            // --- Canonical fields (match ppxai/engine/app_state.py) ---
            // Core identity
            currentProvider: '',
            currentModel:    '',
            workingDir:      '',
            sessionId:       this.sessionId,
            sessionName:     '',

            // Feature toggles
            toolsEnabled:  false,
            toolsVerbose:  false,
            agentMode:     false,
            autoRoute:     false,

            // Streaming / flow control
            isStreaming:      false,
            cancelRequested: false,

            // Usage statistics (flattened from previous {prompt, completion, cost} object)
            totalTokens:       0,
            promptTokens:      0,
            completionTokens:  0,
            estimatedCost:     0.0,
            contextPercentage: 0.0,

            // Debug
            debugLog: false,

            // Multimodal context (v1.17.4 Phase 5.4)
            // List of attachment dicts currently in session.messages.
            // Pushed from server via state_sync SSE. Entry schema
            // matches Python AppState.context_attachments:
            //   { name, kind, mediaType, turnIndex, fileId }
            contextAttachments: [],

            // --- Web-app-specific fields (not in canonical set) ---
            // UI theme
            theme: localStorage.getItem('ppxai-theme') || 'dark',

            // Flow control (web-specific)
            isSending:               false,
            isHandlingCommand:       false,
            currentAbortController:  null,
            currentAssistantMessage: null,

            // Command history (restored from localStorage)
            commandHistory: JSON.parse(localStorage.getItem('ppxai-history') || '[]'),
            historyIndex:   -1,

            // Checkpoints
            lastCheckpoint:  null,
            checkpointCount: 0,

            // Preview panel
            previewViewMode:   'rendered',
            previewContent:    null,
            previewFilename:   null,
            previewDataFormat: null,

            // Autocomplete
            autocompleteVisible: false,
            autocompleteItems:   [],
            autocompleteIndex:   0,
            autocompleteType:    null,

            // HTML preview
            htmlPreviewActive:   false,
            htmlPreviewFilepath: null,

            // RightPanelFrame config (overridden from GET /config web_ui section)
            rpfStackSize: 10,
            rpfDedup:     true,
            rpfPersist:   false,

            // RightPanelFrame runtime state (written by RightPanelFrame._notifyChange)
            rpfStackDepth:  0,
            rpfActiveTitle: null,
            rpfActiveDirty: false,
        });

        // Non-state instance data
        this.currentDataViewer = null;      // Current viewer instance (not reactive state)
        this._domMessageCount = 0;          // DOM message count for virtual scroll (item 10)

        // DOM elements
        this.elements = {};

        // Command roster — the server-declared catalog (ADR 0007 step 3a).
        // Replaces the old per-app command table: a hand-written shared
        // catalog plus an inline fallback copy of the same 30 commands,
        // both of which had drifted from Python. Fetched in init()
        // from GET /commands?client=web and refetched on the
        // `refresh_command_roster` side effect that /reload emits.
        // CommandDispatcher routes from it and FAILS CLOSED without it.
        this.commandRoster = new CommandRoster(this.apiClient, 'web');

        // Initialize
        this.init();
    }

    async init() {
        this.cacheElements();

        // v1.16.2: Virtual scroll sentinel — grows to replace trimmed messages
        this._scrollSpacer = document.createElement('div');
        this._scrollSpacer.className = 'message-spacer';
        this.elements.messagesContainer.prepend(this._scrollSpacer);

        this._initRightPanelFrame();
        this._restoreRpfStack();    // Phase 4: re-open files from previous session
        this.setupEventListeners();
        this.applyTheme();
        this.setupMarkdown();
        this.setupImageConsent();

        // v1.18.1 (state-sync Phase C): subscribe DOM-side effects
        // for AppState changes once, here. Previously the same
        // updates were sprinkled across the SSE handler, the
        // working_dir_changed event, the cd REST optimistic update,
        // etc. — drift between paths produced the "rare working-dir
        // misalignment" that motivated the determinism plan.
        // AppState's set() is equality-deduplicated, so session
        // restore replaying the same cwd three times in 50ms only
        // fires this listener once — no debounce needed at this
        // layer. Subscribers are added BEFORE connectToServer() so
        // the first AppState write from the connection sequence
        // already fires them.
        this.state.on('workingDir', (cwd) => this._onWorkingDirChanged(cwd));
        // A different conversation is now the engine's (startup restore,
        // /load, a page reload onto a running server): show its turns.
        this.state.on('sessionName', (name) => { if (name) this.showConversation(); });

        await this.connectToServer();
        await this._initRemoteHub();

        // ADR 0007 step 3a: fetch the command roster once, now that the
        // server URL is settled. Slash-command ROUTING reads it, so this
        // is not a cosmetic catalog — a failure here leaves the dispatcher
        // fail-closed (it refuses slash commands and says why, rather than
        // forwarding `/token set <secret>` to POST /command/token). It
        // never throws: `load()` swallows and reports, and the dispatcher
        // retries on the next command.
        await this.commandRoster.load();
        this._purgeSensitiveHistory();

        // v1.17.0: Start heartbeat watchdog
        this._heartbeatFailCount = 0;
        this._heartbeatTimer = setInterval(() => this._heartbeat(), 15000);

        // v1.18.1 (state-sync Phase A): re-anchor AppState from
        // GET /state whenever the tab becomes visible again. Tab
        // sleep, focus restore, browser back/forward navigation —
        // none of these trigger heartbeat reconnect, so without
        // this hook the local mirror silently drifts when SSE
        // events fire during a backgrounded tab. The cost is one
        // cheap GET per visibility transition; the snapshot is
        // small (whitelisted SSE_SYNC_FIELDS only).
        //
        // v1.19.3 (Task 2): this is also a RECONNECT-shaped boundary
        // (tab restored, possibly after the server was upgraded while
        // it was backgrounded) — pass `true` so the AppState schema
        // itself is re-verified, not just its values. See
        // `_reanchorFromServer` / `_checkSchemaDrift` below.
        document.addEventListener('visibilitychange', () => {
            if (document.visibilityState === 'visible') {
                this._reanchorFromServer(true);
            }
        });
    }

    /**
     * Pull the current AppState snapshot from the server and feed
     * it through the schema-driven facade.
     *
     * Called from several places:
     *   - Heartbeat reconnect after the watchdog sees the server
     *     come back (`_heartbeat` below) — a RECONNECT boundary.
     *   - `visibilitychange` → visible (state-sync Phase A) above —
     *     also a RECONNECT boundary (tab restored, possibly across a
     *     server restart/upgrade while backgrounded).
     *   - `handleProviderChange` / `handleModelChange` — NOT a
     *     reconnect, just a same-connection value refresh (vision
     *     badge). These call it with no argument.
     *
     * The state re-anchor itself (`apiClient.getState()` +
     * `updateFromPython`) always runs and is unconditional. Errors are
     * swallowed because a temporary `/state` failure shouldn't break
     * the UI; the next visibility change or chat send will re-anchor.
     *
     * @param {boolean} checkSchema - v1.19.3 (Task 2, item 9,
     *   docs/plan-adr-0007-completion-service.md): when true, ALSO
     *   re-verify the AppState schema itself against the server's —
     *   see `_checkSchemaDrift`. Deliberately opt-in rather than
     *   unconditional: it is only meaningful at a reconnect boundary,
     *   not on every value refresh a normal session already triggers
     *   several times a minute (provider/model switches).
     */
    async _reanchorFromServer(checkSchema = false) {
        try {
            const state = await this.apiClient.getState();
            this.state.updateFromPython(state);
        } catch (e) {
            console.warn('[PpxaiApp] state re-anchor failed:', e);
        }
        if (checkSchema) {
            await this._checkSchemaDrift();
        }
    }

    /**
     * Task 2 (plan-adr-0007-completion-service.md open owner decision
     * item 9, closed 2026-09-21 — "re-fetch if difference is spot").
     *
     * Re-fetch `GET /schema/app-state` and compare it with the schema
     * this tab is currently running against (injected once at page
     * load, `server/routes/static.py::serve_index`, and never
     * re-verified before this). A tab left open across a server
     * upgrade otherwise keeps the OLD schema against the NEW server's
     * `state_sync` pushes — see `app-state-schema-diff.js`'s header
     * for the full defect description.
     *
     * Mirrors `vscode-extension/src/schemaGuard.ts::SchemaGuard.check()`
     * one stage further along the same idea, adapted for a client with
     * no compile-time field types to protect: `AppState.adoptSchema`
     * fully re-derives the field map from whatever the server
     * declares, rather than only adding extras.
     *
     * Re-entrancy: `_reanchorFromServer(true)` is called from both the
     * heartbeat-recovery path and the visibilitychange listener,
     * either of which could overlap a slow request (e.g. the tab
     * regains visibility right as a heartbeat recovery fires).
     * `_schemaCheckInFlight` coalesces concurrent calls into the one
     * already running, so a flaky connection cannot fire the
     * incompatible-schema notice twice for the same drift.
     */
    async _checkSchemaDrift() {
        if (this._schemaCheckInFlight) return this._schemaCheckInFlight;
        this._schemaCheckInFlight = this._runSchemaDriftCheck();
        try {
            await this._schemaCheckInFlight;
        } finally {
            this._schemaCheckInFlight = null;
        }
    }

    async _runSchemaDriftCheck() {
        let served;
        try {
            served = await this.apiClient.getAppStateSchema();
        } catch (e) {
            // unverified — says nothing about compatibility either way.
            // Never blocks: the tab keeps running on the schema it has.
            console.warn(
                '[PpxaiApp] could not verify the server AppState schema:',
                e?.message || e,
            );
            return;
        }

        const diff = compareAppStateSchemas(this.state._schema, served);
        if (diff.verdict === 'identical') return; // silent, no churn

        // extra-only and incompatible both adopt — web has no
        // compile-time types to lose by doing so (see adoptSchema's
        // doc comment), and adopting is what lets the NEXT state_sync
        // push land correctly even in the incompatible case, for
        // whichever fields still line up.
        this.state.adoptSchema(served);

        if (diff.verdict === 'extra-only') {
            console.info(
                `[PpxaiApp] server declares ${diff.extra.length} AppState ` +
                `field(s) this tab did not know: ${diff.extra.join(', ')}. Adopted.`
            );
            return;
        }

        // incompatible — one visible, non-blocking notice per
        // reconnect, using the page's existing system-message idiom.
        this.showSystemMessage(
            'The server changed while this tab was open (its AppState shape ' +
            'no longer matches what this page loaded). State was refreshed — ' +
            'reload the page to get the matching UI.',
            'warning',
        );
    }

    /**
     * Single subscriber for `state.workingDir` changes (state-sync
     * Phase C, v1.18.1). All paths that mutate cwd — REST
     * piggyback events, /chat SSE state_sync, the cd command's
     * optimistic update, /sessions/load, /sessions/restore — write
     * through AppState. This subscriber consolidates the DOM
     * side-effects (badge update, file-tree refresh) so the four
     * write paths can't drift in what they trigger.
     *
     * No debounce needed here: AppState.set() is equality-
     * deduplicated. Session restore that replays the same cwd
     * three times in 50ms only fires this listener once.
     */
    _onWorkingDirChanged(cwd) {
        if (!cwd) return;
        this.updateFolderBadge(cwd);
        // The file tree is lazy-init'd when the sidebar is opened;
        // refresh only when it exists.
        if (this._fileTree) {
            this._fileTree.refresh(true);
        }
    }

    /**
     * Recover from a v1.18.1 Phase D cwd-anchor mismatch (HTTP 409
     * from /files/read|write|image).
     *
     * The error carries `expected`, `actual` (the engine's current
     * cwd), and `events[]` (drained side-channel events the engine
     * may have queued since the last sync). Returns true when the
     * caller should consider the situation handled, false when the
     * error wasn't a 409 and the caller should re-raise.
     *
     * Steps:
     *   1. Apply the drained events through handleStateSync /
     *      processSseEvent so AppState catches up to engine.
     *      `state.workingDir` change fires _onWorkingDirChanged
     *      which refreshes the file tree against the new cwd.
     *   2. Surface a user-facing notice. The user can then click
     *      again from the refreshed tree to retry the action.
     */
    handleCwdAnchorMismatch(err) {
        if (!err || err.status !== 409) return false;
        const events = err.events || [];
        for (const ev of events) {
            if (ev?.type === 'state_sync' && ev.data && this.handleStateSync) {
                this.handleStateSync(ev.data);
            } else if (typeof this.processSseEvent === 'function') {
                this.processSseEvent(ev);
            }
        }
        // Defense in depth: if events[] was empty for some reason
        // but we still got a 409, write the actual cwd directly.
        if (err.actual && this.state.workingDir !== err.actual) {
            this.state.workingDir = err.actual;
        }
        const oldCwd = err.expected || '?';
        const newCwd = err.actual || '?';
        this.showSystemMessage(
            `Working directory changed (was ${oldCwd}, now ${newCwd}). ` +
            `File tree refreshed — click again to retry.`,
            'warning',
        );
        return true;
    }

    /**
     * Periodic health check. Detects stuck connections and server unavailability.
     * After consecutive failures: marks disconnected, aborts stuck streams.
     * On recovery: reconnects and re-enables UI.
     *
     * IMPORTANT: During active streaming, the single-worker server cannot
     * serve /health — so health failures while streaming are EXPECTED and
     * must NOT abort the stream. Only abort if failures persist AFTER
     * streaming stops, indicating a real server issue.
     */
    async _heartbeat() {
        try {
            const resp = await fetch(`${this.serverUrl}/health`, {
                signal: AbortSignal.timeout(5000)
            });
            if (resp.ok) {
                if (this._heartbeatFailCount >= 2) {
                    // Recovered — reconnect. Refresh AppState snapshot
                    // from the server (v1.18.0 Phase 2): any state_sync
                    // events that fired during the outage are lost,
                    // so the local mirror may be stale. GET /state
                    // returns the current values of every SSE-synced
                    // field in one shot — feed straight through the
                    // schema-driven facade. Shared with the
                    // visibilitychange path (state-sync Phase A).
                    //
                    // v1.19.3 (Task 2): a server that just went away and
                    // came back is exactly the "server restarted/upgraded
                    // under this tab" scenario — check the schema too.
                    this.updateServerStatus('connected');
                    this.showSystemMessage('Server connection restored.');
                    await this._reanchorFromServer(true);
                }
                this._heartbeatFailCount = 0;
                return;
            }
        } catch {}

        // During streaming, health failures are expected (single-worker busy
        // with LLM tokens). Don't count these toward disconnect threshold.
        if (this.state.isStreaming) {
            return;
        }

        this._heartbeatFailCount++;

        if (this._heartbeatFailCount === 2) {
            this.updateServerStatus('disconnected');

            // Abort any stuck streaming request
            if (this.state.isStreaming && this.state.currentAbortController) {
                this.state.currentAbortController.abort();
                this.showSystemMessage('Connection lost - stream interrupted. Retrying...', 'warning');
            }
        }

        // After 4 consecutive failures (1 min), attempt full reconnect
        if (this._heartbeatFailCount === 4) {
            this._heartbeatFailCount = 0;
            this.connectToServer(true);
        }
    }

    _initRightPanelFrame() {
        const el = this.elements;
        if (!el.rpfFrame) return;

        // Phase 4: Read RPF config from localStorage (user preferences)
        const savedSize = parseInt(localStorage.getItem('ppxai-rpf-stack-size'), 10);
        if (savedSize > 0 && savedSize <= 50) this.state.rpfStackSize = savedSize;
        const savedPersist = localStorage.getItem('ppxai-rpf-persist');
        if (savedPersist !== null) this.state.rpfPersist = savedPersist === 'true';

        // Expose apiClient on state so view types can access it without extra args
        this.state.apiClient = this.apiClient;

        // Frame uses #rpfViewport as its content area
        this.rightPanelFrame = new RightPanelFrame(el.rpfFrame, this.state);
        this.rightPanelFrame._viewportEl = el.rpfViewport;

        // Sync resize handle visibility with panel show/hide
        const rpf = this.rightPanelFrame;
        const origShow = rpf.showFrame.bind(rpf);
        const origHide = rpf.hideFrame.bind(rpf);
        rpf.showFrame = () => { origShow(); el.resizeHandle.classList.remove('hidden'); };
        rpf.hideFrame = () => { origHide(); el.resizeHandle.classList.add('hidden'); };

        // AppState observers → update chrome and persist stack on change
        this.state.on('rpfActiveTitle', () => this._updateFrameChrome());
        this.state.on('rpfActiveDirty', () => this._updateFrameChrome());
        this.state.on('rpfStackDepth',  () => { this._updateFrameChrome(); this._saveRpfStack(); });

        // Chrome button wiring
        el.rpfClose.addEventListener('click', () => this.rightPanelFrame.hideFrame());
        el.rpfBack.addEventListener('click',  () => this.rightPanelFrame.back());
        el.rpfFwd.addEventListener('click',   () => this.rightPanelFrame.forward());

        // Stack dropdown toggle
        el.rpfStackMenuBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            this._toggleRpfDropdown();
        });

        // Close dropdown on outside click
        document.addEventListener('click', () => {
            el.rpfStackDropdown?.classList.add('hidden');
        });

        // Keyboard routing — capture phase so view keydown fires before bubbling
        el.rpfFrame.addEventListener('keydown', (e) => {
            this.rightPanelFrame.handleKeyDown(e);
        }, true);
    }

    /** Update frame chrome elements from current AppState values. */
    _updateFrameChrome() {
        const el    = this.elements;
        const frame = this.rightPanelFrame;
        if (!frame || !el.rpfTitle) return;

        el.rpfTitle.textContent = this.state.rpfActiveTitle ?? '—';
        el.rpfDirty?.classList.toggle('hidden', !this.state.rpfActiveDirty);

        const depth = this.state.rpfStackDepth ?? 0;
        el.rpfPosition.textContent = depth > 1 ? `${depth}` : '';
        el.rpfBack.disabled = depth < 2;
        el.rpfFwd.disabled  = depth < 2;
    }

    /** Build and toggle the stack dropdown. */
    _toggleRpfDropdown() {
        const el    = this.elements;
        const frame = this.rightPanelFrame;
        const dd    = el.rpfStackDropdown;
        if (!dd || !frame) return;

        if (!dd.classList.contains('hidden')) {
            dd.classList.add('hidden');
            return;
        }

        // Build dropdown from current stack info
        const items = frame.getStackInfo();
        dd.innerHTML = items.map(item => `
            <div class="rpf-stack-item${item.isActive ? ' rpf-active' : ''}"
                 data-stack-index="${item.stackIndex}">
                <span class="rpf-stack-item-icon">${item.icon}</span>
                <span class="rpf-stack-item-title">${_rpfEsc(item.title)}</span>
                ${item.isDirty ? '<span class="rpf-stack-item-dirty">●</span>' : ''}
                <button class="rpf-pin-btn${item.isPinned ? ' pinned' : ''}"
                        data-stack-index="${item.stackIndex}"
                        title="${item.isPinned ? 'Unpin' : 'Pin to stack'}">📌</button>
                <button class="rpf-close-item-btn"
                        data-stack-index="${item.stackIndex}"
                        title="Close">x</button>
            </div>
        `).join('');

        dd.querySelectorAll('.rpf-stack-item').forEach(row => {
            row.addEventListener('click', (e) => {
                e.stopPropagation();
                const idx = parseInt(row.dataset.stackIndex, 10);
                frame.activateByIndex(idx);
                dd.classList.add('hidden');
            });
        });

        // Pin toggle — stops propagation so it doesn't also activate the view
        dd.querySelectorAll('.rpf-pin-btn').forEach(btn => {
            btn.addEventListener('click', (e) => {
                e.stopPropagation();
                const idx  = parseInt(btn.dataset.stackIndex, 10);
                const view = frame._stack[idx];
                if (!view) return;
                if (view.isPinned()) view.unpin(); else view.pin();
                btn.classList.toggle('pinned', view.isPinned());
                btn.title = view.isPinned() ? 'Unpin' : 'Pin to stack';
            });
        });

        // Close button — remove view from stack
        dd.querySelectorAll('.rpf-close-item-btn').forEach(btn => {
            btn.addEventListener('click', (e) => {
                e.stopPropagation();
                const idx = parseInt(btn.dataset.stackIndex, 10);
                frame.closeByIndex(idx);
                dd.classList.add('hidden');
            });
        });

        dd.classList.remove('hidden');
    }

    cacheElements() {
        this.elements = {
            // Header
            versionBadge: document.getElementById('versionBadge'),
            serverBadge: document.getElementById('serverBadge'),
            hostBadge: document.getElementById('hostBadge'),
            sshBtn: document.getElementById('sshBtn'),
            serverStatus: document.getElementById('serverStatus'),
            folderBadge: document.getElementById('folderBadge'),
            folderPath: document.getElementById('folderPath'),
            providerSelect: document.getElementById('providerSelect'),
            modelSelect: document.getElementById('modelSelect'),
            toolsBadge: document.getElementById('toolsBadge'),
            toolsStatus: document.getElementById('toolsStatus'),
            agentBadge: document.getElementById('agentBadge'),
            agentStatus: document.getElementById('agentStatus'),
            undoBadge: document.getElementById('undoBadge'),
            streamingBadge: document.getElementById('streamingBadge'),
            usageBadge: document.getElementById('usageBadge'),
            clearBtn: document.getElementById('clearBtn'),
            quitBtn: document.getElementById('quitBtn'),
            reloadConfigBtn: document.getElementById('reloadConfigBtn'),
            themeBtn: document.getElementById('themeBtn'),
            menuBtn: document.getElementById('menuBtn'),
            menuDropdown: document.getElementById('menuDropdown'),
            saveSessionBtn: document.getElementById('saveSessionBtn'),
            exportBtn: document.getElementById('exportBtn'),
            verboseToolsBtn: document.getElementById('verboseToolsBtn'),
            verboseIndicator: document.getElementById('verboseIndicator'),
            debugLogBtn: document.getElementById('debugLogBtn'),
            debugIndicator: document.getElementById('debugIndicator'),
            settingsBtn: document.getElementById('settingsBtn'),
            contextBadge: document.getElementById('contextBadge'),
            contextUsage: document.getElementById('contextUsage'),
            hintsBadge: document.getElementById('hintsBadge'),
            hintsStatus: document.getElementById('hintsStatus'),
            clearContextBtn: document.getElementById('clearContextBtn'),

            // Messages
            messagesContainer: document.getElementById('messagesContainer'),

            // Input
            messageInput: document.getElementById('messageInput'),
            sendBtn: document.getElementById('sendBtn'),
            autocompleteDropdown: document.getElementById('autocompleteDropdown'),

            // File sidebar
            fileSidebar: document.getElementById('fileSidebar'),
            sidebarToggleBtn: document.getElementById('sidebarToggleBtn'),
            sidebarResizeHandle: document.getElementById('sidebarResizeHandle'),

            // Right Panel Frame
            rpfFrame:        document.getElementById('rpfFrame'),
            rpfViewport:     document.getElementById('rpfViewport'),
            rpfTitle:        document.getElementById('rpfTitle'),
            rpfDirty:        document.getElementById('rpfDirty'),
            rpfPosition:     document.getElementById('rpfPosition'),
            rpfBack:         document.getElementById('rpfBack'),
            rpfFwd:          document.getElementById('rpfFwd'),
            rpfClose:        document.getElementById('rpfClose'),
            rpfStackMenuBtn: document.getElementById('rpfStackMenuBtn'),
            rpfStackDropdown: document.getElementById('rpfStackDropdown'),
            resizeHandle:    document.getElementById('resizeHandle'),

            // Modals
            consentModal: document.getElementById('consentModal'),
            consentTitle: document.getElementById('consentTitle'),
            consentMessage: document.getElementById('consentMessage'),
            consentDetails: document.getElementById('consentDetails'),
            consentYes: document.getElementById('consentYes'),
            consentNo: document.getElementById('consentNo'),
            consentAlways: document.getElementById('consentAlways'),
            consentNever: document.getElementById('consentNever'),
            settingsModal: document.getElementById('settingsModal'),
            closeSettings: document.getElementById('closeSettings'),
            themeSetting: document.getElementById('themeSetting'),
            serverUrlSetting: document.getElementById('serverUrl'),
        };
    }

    setupEventListeners() {
        // Prevent accidental tab/window close when session is active
        window.addEventListener('beforeunload', (e) => {
            // Only warn if there's an active chat (messages beyond the welcome)
            const hasMessages = this.elements.messagesContainer &&
                this.elements.messagesContainer.querySelectorAll('.message.user-message').length > 0;
            if (hasMessages) {
                e.preventDefault();
                // Modern browsers ignore custom messages but require returnValue
                e.returnValue = '';
            }
        });

        // Input handling
        this.elements.messageInput.addEventListener('keydown', (e) => this.handleInputKeydown(e));
        this.elements.messageInput.addEventListener('input', () => this.handleInputChange());
        this.elements.sendBtn.addEventListener('click', () => this.sendMessage());

        // Auto-resize textarea
        this.elements.messageInput.addEventListener('input', () => {
            this.elements.messageInput.style.height = 'auto';
            this.elements.messageInput.style.height = Math.min(this.elements.messageInput.scrollHeight, 200) + 'px';
        });

        // Header controls
        this.elements.providerSelect.addEventListener('change', () => this.handleProviderChange());
        this.elements.modelSelect.addEventListener('change', () => this.handleModelChange());
        this.elements.toolsBadge.addEventListener('click', () => this.toggleTools());
        this.elements.agentBadge.addEventListener('click', () => this.toggleAgent());
        this.elements.undoBadge.addEventListener('click', () => this.undoCheckpoint());
        this.elements.clearBtn.addEventListener('click', () => this.clearConversation());
        this.elements.quitBtn.addEventListener('click', () => this.handleQuit());
        this.elements.themeBtn.addEventListener('click', () => this.cycleTheme());

        // Folder badge click to change working directory
        this.elements.folderBadge.addEventListener('click', () => this.handleFolderBadgeClick());

        // Menu
        this.elements.menuBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            this.elements.menuDropdown.classList.toggle('hidden');
        });
        document.addEventListener('click', () => {
            this.elements.menuDropdown.classList.add('hidden');
        });
        this.elements.saveSessionBtn.addEventListener('click', () => this.saveSession());
        this.elements.exportBtn.addEventListener('click', () => this.exportAnswer());
        this.elements.verboseToolsBtn.addEventListener('click', () => this.toggleVerboseTools());
        this.elements.debugLogBtn.addEventListener('click', () => this.toggleDebugLog());
        this.elements.reloadConfigBtn.addEventListener('click', () => this.reloadConfig());
        this.elements.settingsBtn.addEventListener('click', () => this.showSettings());
        this.elements.contextBadge.addEventListener('click', () => this.clearContextInjections());
        this.elements.clearContextBtn.addEventListener('click', () => this.clearContextInjections());

        // Settings modal
        this.elements.closeSettings.addEventListener('click', () => this.hideSettings());
        this.elements.settingsModal.addEventListener('click', (e) => {
            if (e.target === this.elements.settingsModal) this.hideSettings();
        });
        this.elements.themeSetting.addEventListener('change', () => {
            this.state.theme = this.elements.themeSetting.value;
            this.applyTheme();
            localStorage.setItem('ppxai-theme', this.state.theme);
        });
        this.elements.serverUrlSetting.addEventListener('change', () => {
            this.serverUrl = this.elements.serverUrlSetting.value;
            this.apiClient.setServerUrl(this.serverUrl);
            this.streamHandler.setServerUrl(this.serverUrl);
            localStorage.setItem('ppxai-server-url', this.serverUrl);
            this.connectToServer();
        });

        // File sidebar toggle button
        if (this.elements.sshBtn) {
            this.elements.sshBtn.addEventListener('click', () => this.openSshLauncher());
        }
        if (this.elements.sidebarToggleBtn) {
            this.elements.sidebarToggleBtn.addEventListener('click', () => this.toggleFileSidebar());
        }

        // === File upload: attach button + drag-drop (v1.17.4 Phase 5.1) ===
        this.pendingFiles = [];
        this._completeRequestId = 0;

        // Paperclip button triggers hidden file input
        const attachBtn = document.getElementById('attachBtn');
        const fileInput = document.getElementById('fileInput');
        if (attachBtn && fileInput) {
            attachBtn.addEventListener('click', () => fileInput.click());
            fileInput.addEventListener('change', () => {
                for (const file of fileInput.files) {
                    this._stageFile(file);
                }
                fileInput.value = '';  // reset so same file can be re-selected
            });

            // v1.18.6: passive vision-disabled badge on attach button.
            // Subscribes to AppState.modelSupportsVision (push-synced from
            // the engine on every model switch). When the active model
            // can't accept images, the button gets a `vision-disabled`
            // class — CSS turns the paperclip muted + adds a warning
            // tooltip so users see the gap BEFORE they click. The
            // per-file toast in `_stageFile` is the second-line catch.
            const updateAttachBadge = (hasVision) => {
                if (hasVision === false) {
                    attachBtn.classList.add('vision-disabled');
                    attachBtn.title = (
                        `Active model doesn't accept images. ` +
                        `Non-image files (PDF, code, Excel) still work. ` +
                        `Switch to a vision-capable model for images.`
                    );
                } else {
                    attachBtn.classList.remove('vision-disabled');
                    attachBtn.title = 'Attach files (images, PDF, Excel, PowerPoint, code)';
                }
            };
            updateAttachBadge(this.state.modelSupportsVision);
            this.state.on('modelSupportsVision', updateAttachBadge);
        }

        // Drag-drop on the input container
        const inputContainer = document.querySelector('.input-container');
        if (inputContainer) {
            let dragCounter = 0;
            inputContainer.addEventListener('dragenter', (e) => {
                e.preventDefault();
                dragCounter++;
                this._showDragOverlay();
            });
            inputContainer.addEventListener('dragover', (e) => {
                e.preventDefault();
            });
            inputContainer.addEventListener('dragleave', () => {
                dragCounter--;
                if (dragCounter <= 0) {
                    dragCounter = 0;
                    this._hideDragOverlay();
                }
            });
            inputContainer.addEventListener('drop', (e) => {
                e.preventDefault();
                dragCounter = 0;
                this._hideDragOverlay();
                for (const file of e.dataTransfer.files) {
                    this._stageFile(file);
                }
            });
        }

        // Also accept drag-drop anywhere on the page for convenience
        document.body.addEventListener('dragover', (e) => e.preventDefault());
        document.body.addEventListener('drop', (e) => {
            e.preventDefault();
            this._hideDragOverlay();
            if (e.dataTransfer.files.length > 0) {
                for (const file of e.dataTransfer.files) {
                    this._stageFile(file);
                }
            }
        });

        // Right panel frame resize handle
        this.initResizeHandle();

        // Sidebar resize handle
        this.initSidebarResizeHandle();

        // Quick commands - use event delegation on container
        this.elements.messagesContainer.addEventListener('click', (e) => {
            const btn = e.target.closest('.quick-cmd');
            if (btn && btn.dataset.cmd) {
                e.stopPropagation();
                this.elements.messageInput.value = btn.dataset.cmd;
                this.sendMessage();
            }
        });

        // Keyboard shortcuts
        document.addEventListener('keydown', (e) => {
            // Escape to stop streaming or close modals
            if (e.key === 'Escape') {
                if (this.state.isStreaming) {
                    this.interrupt();
                } else if (!this.elements.consentModal.classList.contains('hidden')) {
                    // Don't close consent modal with Escape
                } else if (!this.elements.settingsModal.classList.contains('hidden')) {
                    this.hideSettings();
                }
            }
        });
    }

    setupMarkdown() {
        // Configure marked.js v11+
        if (typeof marked !== 'undefined') {
            marked.setOptions({
                breaks: true,
                gfm: true  // GitHub Flavored Markdown (tables, strikethrough, etc.)
            });
            // Smoke defect 2 (2026-09-26, found in VSCode, same code here):
            // marked passes raw HTML through, so "Use '/auto <task>'" rendered
            // `<task>` as an element and the word vanished. Message text is
            // TEXT, so every raw-HTML token is escaped.
            marked.use({
                renderer: {
                    html(html) {
                        return escapeHtml(String(html));
                    },
                    // Code blocks in answers are highlighted like the file
                    // views' (hljs). Returning false keeps marked's own
                    // block: no language, an unknown one, or no hljs.
                    code(code, infostring) {
                        const lang = String(infostring || '').trim().split(/\s+/)[0];
                        if (!lang || typeof hljs === 'undefined' || !hljs.getLanguage(lang)) {
                            return false;
                        }
                        try {
                            const html = hljs.highlight(code, { language: lang, ignoreIllegals: true }).value;
                            return `<pre><code class="hljs language-${escapeHtml(lang)}">${html}</code></pre>\n`;
                        } catch {
                            return false;
                        }
                    },
                    // An image loads with no click, so a URL a prompt
                    // injection wrote could carry conversation data away.
                    // Only the server's own images load; a web image is a
                    // link until the user allows web images for this
                    // conversation (shared/image-policy.js,
                    // setupImageConsent). Fails closed if the policy
                    // script is missing.
                    image: (href, title, text) => {
                        const policy = window.PpxaiImagePolicy;
                        if (!policy) {
                            return `<span class="external-image">[image: ${text || 'image'}]</span>`;
                        }
                        return policy.imageHtml(href, title, text, window.location.origin, {
                            allowRemote: this._remoteImagesAllowed(),
                            proxyUrl: (u) => this._remoteImageUrl(u),
                        });
                    }
                }
            });
        }
    }

    // === Web images in answers: ask first ===

    /** The conversation the user's answer about web images belongs to. */
    _imageConversationKey() {
        return this.state?.sessionName || '';
    }

    _remoteImagesAllowed() {
        return Boolean(window.PPXAI_REMOTE_IMAGE_KEY)
            && Boolean(this._imagesAllowedFor?.has(this._imageConversationKey()));
    }

    /** The server route that fetches an allowed web image (public addresses only). */
    _remoteImageUrl(url) {
        const params = new URLSearchParams({ url, key: window.PPXAI_REMOTE_IMAGE_KEY || '' });
        return `${this.serverUrl}/files/remote-image?${params.toString()}`;
    }

    /**
     * Every message holding web images that were not loaded gets a bar
     * naming their hosts, with one button that allows web images for the
     * conversation. Messages render from many paths (stream, history,
     * re-render), so an observer on the container finds them all.
     */
    setupImageConsent() {
        this._imagesAllowedFor = new Set();
        const container = this.elements.messagesContainer;
        if (!container || typeof MutationObserver === 'undefined') { return; }
        let pending = false;
        const schedule = () => {
            if (pending) { return; }
            pending = true;
            requestAnimationFrame(() => { pending = false; this._gateRemoteImages(); });
        };
        new MutationObserver(schedule).observe(container, { childList: true, subtree: true });
        // A web image the server could not fetch goes back to a link.
        container.addEventListener('error', (e) => {
            const img = e.target;
            if (!(img instanceof HTMLImageElement) || !img.classList.contains('remote-image')) { return; }
            const holder = document.createElement('span');
            holder.innerHTML = window.PpxaiImagePolicy.linkHtml(
                img.dataset.src, img.getAttribute('alt') || '', 'Could not load image');
            // Marked failed, so loading the allowed images skips it.
            holder.querySelectorAll('[data-src]').forEach((el) => { el.dataset.failed = '1'; });
            img.replaceWith(...holder.childNodes);
        }, true);
    }

    _gateRemoteImages() {
        const policy = window.PpxaiImagePolicy;
        const container = this.elements.messagesContainer;
        if (!policy || !container) { return; }
        if (this._remoteImagesAllowed()) {
            this._loadRemoteImages();
            return;
        }
        container.querySelectorAll('.message').forEach((msg) => {
            const content = msg.querySelector('.message-content');
            const links = content ? [...content.querySelectorAll('a.external-image[data-src]:not([data-failed])')] : [];
            let bar = msg.querySelector(':scope > .image-consent-bar');
            if (!links.length || !window.PPXAI_REMOTE_IMAGE_KEY) {
                if (bar) { bar.remove(); }
                return;
            }
            const text = policy.consentText(policy.summarize(links.map((a) => a.dataset.src)));
            if (!bar) {
                bar = document.createElement('div');
                bar.className = 'image-consent-bar';
                bar.innerHTML = '<span class="image-consent-text"></span>'
                    + '<button type="button" class="image-consent-allow">Load images in this conversation</button>';
                bar.querySelector('.image-consent-allow').addEventListener('click', () => {
                    this._imagesAllowedFor.add(this._imageConversationKey());
                    this._loadRemoteImages();
                });
                content.before(bar);
            }
            const span = bar.querySelector('.image-consent-text');
            if (span.innerHTML !== text) { span.innerHTML = text; }
        });
    }

    /** After the user allowed it: every web-image link becomes the image. */
    _loadRemoteImages() {
        const policy = window.PpxaiImagePolicy;
        const container = this.elements.messagesContainer;
        container.querySelectorAll('.image-consent-bar').forEach((bar) => bar.remove());
        container.querySelectorAll('.message-content a.external-image[data-src]:not([data-failed])').forEach((a) => {
            const holder = document.createElement('span');
            holder.innerHTML = policy.proxiedImgHtml(
                a.dataset.src, a.dataset.alt || '', '', (u) => this._remoteImageUrl(u));
            a.replaceWith(...holder.childNodes);
        });
    }

    // === Server Connection ===

    /**
     * Connect to the server with circuit breaker pattern (v1.13.6)
     *
     * @param {boolean} withRetry - If true, retry with exponential backoff
     */
    async connectToServer(withRetry = false) {
        this.updateServerStatus('connecting');

        // Circuit breaker pattern: retry with exponential backoff (v1.13.6)
        const retryDelays = withRetry ? [1000, 2000, 3000, 5000] : [0];

        for (let i = 0; i < retryDelays.length; i++) {
            if (i > 0) {
                await new Promise(resolve => setTimeout(resolve, retryDelays[i]));
            }

            try {
                const response = await fetch(`${this.serverUrl}/health`, {
                    signal: AbortSignal.timeout(3000)
                });

                if (response.ok) {
                    const health = await response.json();
                    this.elements.versionBadge.textContent = `v${health.version}`;
                    this.updateServerStatus('connected');

                    // Show idle timeout info if configured (v1.13.6)
                    if (health.idle_timeout && health.idle_timeout > 0) {
                        console.log(`[PpxaiApp] Server idle timeout: ${health.idle_timeout}s`);
                    }

                    await this.loadInitialState();
                    return true;
                }
            } catch (error) {
                // Continue to next retry
                console.log(`[PpxaiApp] Connection attempt ${i + 1}/${retryDelays.length} failed`);
            }
        }

        // All retries failed
        this.updateServerStatus('disconnected');
        if (!withRetry) {
            this.showError('Could not connect to server. Start with: ppxai-server');
        }
        return false;
    }

    updateServerStatus(status) {
        const badge = this.elements.serverBadge;
        badge.classList.remove('connected', 'disconnected', 'connecting');

        switch (status) {
            case 'connected':
                badge.classList.add('connected');
                this.elements.serverStatus.textContent = 'Connected';
                badge.title = 'Server connected. Use Leave to stop it.';
                break;
            case 'disconnected':
                badge.classList.add('disconnected');
                this.elements.serverStatus.textContent = 'Disconnected';
                badge.title = 'Server not running; reconnects automatically.\nStart server with: ppxai-server';
                break;
            case 'connecting':
                badge.classList.add('connecting');
                this.elements.serverStatus.textContent = 'Connecting...';
                badge.title = 'Connecting to server...';
                break;
        }
    }

    /**
     * Handle Leave button (id quitBtn, v1.13.6) - shutdown server and
     * close tab. Label changed from "Quit" to "Leave" (owner decision,
     * 2026-09-20) — id/class/handler name are unchanged, only the
     * visible text and tooltip moved.
     * v1.17.0: In coder mode (path prefix /s/<user>), redirect to login
     * instead of killing the server — the pod must stay alive.
     */
    async handleQuit() {
        // ADR 0013 hub: leaving a remote session DETACHES (drops the local
        // forward) and returns to the hub; the remote server keeps running.
        const hub = hubLocation(window.location.pathname);
        if (hub) {
            const confirmed = confirm('Leave this remote session? The remote server keeps running.');
            if (!confirmed) return;
            try {
                await fetch(`${window.location.origin}/hub/hosts/${hub.host}/servers/${hub.serverId}/detach`,
                            { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' });
            } catch (error) {
                console.log('Hub detach failed (leaving anyway):', error);
            }
            window.location.href = '/#ssh';   // the local page, launcher open
            return;
        }

        const pathPrefix = window.location.pathname.match(CODER_PREFIX_RE)?.[1] || '';

        if (pathPrefix) {
            // Coder mode: don't kill the server, redirect to login
            const confirmed = confirm('Leave this session and return to login?');
            if (!confirmed) return;
            window.location.href = '/login';
            return;
        }

        // Desktop/local mode: shutdown server and close tab
        const confirmed = confirm('Stop the ppxai server and close this tab?');
        if (!confirmed) return;

        try {
            this.updateServerStatus('connecting');
            this.elements.serverStatus.textContent = 'Stopping...';

            await this.apiClient.shutdown();
        } catch (error) {
            // Expected - server shuts down before responding
            console.log('Server shutdown (connection closed as expected)');
        }

        // Close the tab
        window.close();

        // If window.close() didn't work (not opened by script), show message
        this.updateServerStatus('disconnected');
        this.showSystemMessage('Server stopped. You can close this tab.');
    }

    /**
     * Reload configuration from file without restarting server
     */
    async reloadConfig() {
        try {
            const result = await this.apiClient.reloadConfig();
            this.showSystemMessage(`Configuration reloaded from ${result.config_path || 'defaults'}`);
            // Re-sync state — config reload may change provider, model, tools, etc.
            await this.loadInitialState();
        } catch (error) {
            console.error('Failed to reload config:', error);
            this.showSystemMessage('Failed to reload configuration', 'error');
        }
    }

    async handleFolderBadgeClick() {
        const currentPath = this.elements.folderPath.textContent || '';
        const newPath = prompt('Enter working directory path:', currentPath === 'No folder' ? '' : currentPath);
        if (newPath !== null && newPath.trim()) {
            await this.setWorkingDir(newPath.trim());
        }
    }

    async loadWorkingDir() {
        try {
            const data = await this.apiClient.getWorkingDir();
            // v1.18.1 Phase C: AppState write fires
            // _onWorkingDirChanged → updateFolderBadge + tree refresh.
            this.state.workingDir = data.path || '';
        } catch (e) {
            console.error('Failed to load working directory:', e);
        }
    }

    async setWorkingDir(path) {
        try {
            const data = await this.apiClient.setWorkingDir(path);
            // v1.18.1 Phase C: AppState write fires the subscriber.
            this.state.workingDir = data.path || '';
            this.showSystemMessage(`Working directory set to: ${data.path}`);
        } catch (e) {
            this.showError(`Failed to set working directory: ${e.message}`);
        }
    }

    updateFolderBadge(path) {
        if (!path) {
            this.elements.folderPath.textContent = 'No folder';
            return;
        }
        // Show just the last component for brevity
        const parts = path.split('/');
        const shortName = parts[parts.length - 1] || parts[parts.length - 2] || path;
        this.elements.folderPath.textContent = shortName;
        this.elements.folderBadge.title = `Working directory: ${path}\nClick to change`;
    }

    /**
     * Handle state_sync SSE event — engine pushed a state change.
     *
     * Delegates translation and writes to the AppState facade:
     * `this.state.updateFromPython(changes)` handles snake_case →
     * camelCase mapping, fires observers, and surfaces drift warnings
     * for unknown Python fields. See `ppxai/web/shared/app-state.js`.
     *
     * This method only keeps the **side-effect dispatch** that
     * couples state changes to DOM elements and PpxaiApp methods
     * (reloading models on provider change, toggling badges, etc.).
     * Those side effects stay here because they're PpxaiApp concerns,
     * not AppState concerns.
     *
     * Invariant: the server only pushes fields listed in
     * `_SSE_SYNC_FIELDS` in `ppxai/engine/client.py`. High-frequency
     * fields (tokens, cost, streaming flags) are excluded there by
     * design and reach the web client through other paths
     * (`GET /usage`, local writes on SSE stream boundaries).
     */
    handleStateSync(changes) {
        // All translation + dedup + observer dispatch happens inside
        // AppState. We only need to know which Python fields changed
        // so we can fire the DOM / PpxaiApp side effects below.
        this.state.updateFromPython(changes);

        for (const pyKey of Object.keys(changes)) {
            const value = changes[pyKey];
            if (pyKey === 'provider') {
                this.elements.providerSelect.value = value;
                // Reload models for new provider
                this.loadModels();
                // Hints are provider-specific — refresh
                this.loadHintsStatus();
                // Context limit changes with provider — refresh badge
                this.updateContextInfo();
            } else if (pyKey === 'model') {
                this.elements.modelSelect.value = value;
                // Hints are model-specific — refresh
                this.loadHintsStatus();
                // Context limit changes with model — refresh badge
                this.updateContextInfo();
            } else if (pyKey === 'tools_enabled') {
                this.updateToolsBadge();
            } else if (pyKey === 'working_dir') {
                // v1.18.1 Phase C: side-effects (badge + file tree)
                // are handled by the _onWorkingDirChanged subscriber
                // installed in init(). This branch is intentionally
                // empty — left in to keep the keyMap exhaustive.
            } else if (pyKey === 'tools_verbose') {
                this.updateVerboseIndicator();
            } else if (pyKey === 'agent_mode') {
                this.updateAgentBadge();
            } else if (pyKey === 'debug_log') {
                this.updateDebugIndicator();
            } else if (pyKey === 'context_attachments') {
                // v1.17.4 Phase 5.4: update the attachment indicator
                // in the header bar. Full drag-drop + chip-strip UI
                // lands in Phase 5.1-5.3; for now we show/hide a
                // simple count badge so the user knows how many
                // files the model currently "sees" in context.
                this.updateAttachmentBadge();
            } else if (pyKey === 'agent_beat') {
                // P0 (v1.18.0): agent heartbeat badge. Engine pushes
                // the current iteration/tool/elapsed via AppState; on
                // run completion it sends an empty object which we
                // interpret as "hide the badge". Zombie trips route
                // here too — the engine clears agent_beat on
                // AGENT_RUN_ERROR so the badge auto-hides, but a
                // separate toast below surfaces the error cause.
                this.updateAgentBeatBadge();
            } else if (pyKey === 'background_agents') {
                // v1.19.0 (Inc 9): background-agents badge. The server
                // mirrors the active /v1/agent/* run set into AppState;
                // an empty list hides the badge.
                this.updateBackgroundAgentsBadge();
            } else if (pyKey === 'context_percentage') {
                // v1.19.1 Item 48 step 3: out-of-band mutations
                // (/clear, /compact, session load, checkpoint
                // rollback) — the engine enqueues ONE discrete
                // state_sync when the value changes outside a chat
                // stream (deliberately NOT in _SSE_SYNC_FIELDS; the
                // messages-changed fan-out would spam one per
                // message). The push is the trigger; re-poll
                // GET /context because the badge text also shows
                // token counts, which the pushed percent alone
                // can't render.
                this.updateContextInfo();
            }
        }
    }

    /**
     * Update the attachment count badge in the header (v1.17.4 Phase 5.4).
     *
     * Renders a compact indicator when context_attachments is non-empty.
     * The full attachment-chips component (drag-drop + per-file remove)
     * lands in Phase 5.1-5.3; this badge gives immediate visibility
     * that the AppState mirror is working and the server is pushing
     * attachment state changes correctly.
     */
    /**
     * Update the agent heartbeat badge in the header (P0 v1.18.0).
     *
     * Subscribes to `AppState.agent_beat` — the engine pushes the latest
     * `AgentBeatState.as_event_data()` dict after each tool iteration
     * and clears it (empty object) on run completion / run error. The
     * badge displays iteration + tool + elapsed wall-clock; CSS variant
     * reflects the failure streak so the user can see the zombie
     * threshold approaching before the breaker trips.
     */
    updateAgentBeatBadge() {
        const beat = this.state.agentBeat || {};
        const badge = document.getElementById('agentBeatBadge');
        const text = document.getElementById('agentBeatText');
        if (!badge || !text) return;

        const iteration = beat.iteration;
        const tool = beat.tool || '';
        const ok = beat.ok !== false;
        const failures = beat.failures || 0;
        const elapsed = beat.elapsed_s;

        // Empty / missing payload hides the badge entirely.
        if (!iteration && !tool && elapsed === undefined) {
            badge.classList.add('hidden');
            badge.classList.remove('warn', 'error');
            text.textContent = 'idle';
            return;
        }

        const parts = [`i${iteration || 0}`];
        if (tool) parts.push(tool);
        if (!ok) parts.push('fail');
        if (failures) parts.push(`×${failures}`);
        if (typeof elapsed === 'number') parts.push(`${elapsed}s`);
        text.textContent = parts.join(' · ');

        badge.classList.remove('warn', 'error');
        if (failures >= 2) badge.classList.add('warn');
        else if (!ok) badge.classList.add('error');
        badge.classList.remove('hidden');
    }

    /**
     * Update the background-agents badge in the header (v1.19.0 Inc 9).
     *
     * Subscribes to `AppState.background_agents` — the server mirrors the
     * active (non-terminal) /v1/agent/* run set
     * (`[{run_id, status, task, owner}, ...]`). Empty list hides the badge;
     * otherwise it shows the active count, and the single task as a tooltip
     * when there's exactly one run.
     */
    updateBackgroundAgentsBadge() {
        const runs = this.state.backgroundAgents || [];
        const badge = document.getElementById('backgroundAgentsBadge');
        const text = document.getElementById('backgroundAgentsText');
        if (!badge || !text) return;

        const count = Array.isArray(runs) ? runs.length : 0;
        if (count === 0) {
            badge.classList.add('hidden');
            badge.removeAttribute('title');
            return;
        }

        text.textContent = count === 1 ? '1 agent' : `${count} agents`;
        // Tooltip: list the active tasks (truncated) so hover reveals what's running.
        const tasks = runs
            .map((r) => (r && r.task ? String(r.task) : '(task)'))
            .map((t) => (t.length > 60 ? t.slice(0, 60) + '…' : t));
        badge.setAttribute('title', 'Background agents:\n' + tasks.join('\n'));
        badge.classList.remove('hidden');
    }

    updateAttachmentBadge() {
        const attachments = this.state.contextAttachments || [];
        const badge = document.getElementById('attachment-badge');
        if (!badge) return;
        if (attachments.length === 0) {
            badge.classList.add('hidden');
            badge.textContent = '';
        } else {
            const names = attachments.map(a => a.name || '?').slice(0, 3);
            let label = `\u{1F4CE} ${attachments.length} in context: ${names.join(', ')}`;
            if (attachments.length > 3) label += `, +${attachments.length - 3}`;
            badge.classList.remove('hidden');
            badge.textContent = label;
            badge.title = 'Click to preview attached file';
            badge.style.cursor = 'pointer';
            badge.onclick = () => {
                // Open the first (or only) attachment in the split panel
                // by fetching its bytes from the server via file_id.
                const a = attachments[0];
                if (!a || !a.file_id) return;
                this._previewAttachmentById(a.file_id, a.name, a.media_type);
            };
        }
    }

    /**
     * Fetch a file by file_id from the server and open it in the split panel.
     * Used by the status strip badge click handler.
     */
    async _previewAttachmentById(fileId, name, mediaType) {
        try {
            // Try in-memory cache first (avoids server round-trip + 404 for
            // files attached in the current page session).
            const cached = Object.values(window._ppxaiAttachData || {}).find(
                e => e.name === name
            );
            if (cached) {
                const key = Object.keys(window._ppxaiAttachData).find(
                    k => window._ppxaiAttachData[k] === cached
                );
                if (key) { this._previewAttachment(key); return; }
            }

            // Fall back to server fetch via file_id
            const resp = await fetch(`files/serve/${fileId}`, {
                headers: this.apiClient.getHeaders(),
            });
            if (!resp.ok) {
                this.showSystemMessage(`File not available for preview (uploaded in a previous session). Re-attach to preview.`, 'error');
                return;
            }
            const blob = await resp.blob();
            const reader = new FileReader();
            reader.onload = () => {
                const b64 = reader.result.split(',')[1];
                // Reuse the existing preview pipeline via the global attach map
                if (!window._ppxaiAttachData) window._ppxaiAttachData = {};
                const key = `ctx_${fileId}`;
                window._ppxaiAttachData[key] = { name, media_type: mediaType || blob.type, data: b64 };
                this._previewAttachment(key);
            };
            reader.readAsDataURL(blob);
        } catch (e) {
            this.showSystemMessage(`Preview failed: ${e.message}`, 'error');
        }
    }

    // === File upload helpers (v1.17.4 Phase 5.1-5.3) ===

    /**
     * Stage a file from the picker or drag-drop.
     * Reads the file as base64 and adds it to pendingFiles[].
     * @param {File} file - Browser File object
     */
    _stageFile(file) {
        // 10 MB limit (matches engine's MAX_FILE_BYTES)
        if (file.size > 10 * 1024 * 1024) {
            this.addMessage('system',
                `\u274C ${file.name} is ${(file.size / 1024 / 1024).toFixed(1)} MB \u2014 exceeds the 10 MB limit.`
            );
            return;
        }

        const reader = new FileReader();
        reader.onload = () => {
            // result is "data:<mime>;base64,<b64>"
            const b64 = reader.result.split(',')[1] || '';
            const mediaType = file.type || 'application/octet-stream';
            this.pendingFiles.push({
                name: file.name,
                media_type: mediaType,
                data: b64,
                size: file.size,
            });
            this._renderPendingBadges();

            // v1.18.6: warn proactively when the user stages an image
            // but the active model can't accept images. Catches the
            // silent-drop trap before send. Source of truth is AppState
            // model_supports_vision (push-synced from the engine on every
            // model switch). Non-image attachments stay silent.
            //
            // Routes through showValidationWarning (the v1.15.2 hallucination-
            // detection renderer) so the staging-time warning gets the SAME
            // orange .warning-message visual treatment as the send-time
            // engine WARNING event. Without this, users see two different
            // visual styles for the same conceptual warning depending on
            // when it fires \u2014 breaks visual consistency within the client.
            const isImage = mediaType.startsWith('image/');
            if (isImage && this.state.modelSupportsVision === false) {
                const activeModel = this.state.currentModel || 'unknown';
                // v1.19.0 (Item 24): the model can't view images. We no
                // longer promise a "text placeholder" — at send time the
                // server either routes the image through a VL sidecar / the
                // shell tool (if available) or BLOCKS the send entirely.
                // Keep this attach-time notice honest about both outcomes.
                this.showValidationWarning({
                    type: 'vision_unsupported',
                    severity: 'warning',
                    message: (
                        `${file.name} is an image, but the active model ` +
                        `(${activeModel}) can't view images. Unless a vision ` +
                        `sidecar or the shell tool is available to inspect it, ` +
                        `the send will be blocked — the image is never ` +
                        `silently dropped or described from a placeholder.`
                    ),
                    suggested_action: (
                        'Switch to a vision-capable model ' +
                        '(e.g. gpt-5.5, gemini-3-flash) before sending.'
                    ),
                });
            }
        };
        reader.onerror = () => {
            this.addMessage('system', `\u274C Failed to read ${file.name}`);
        };
        reader.readAsDataURL(file);
    }

    /** Render the pending-files badge strip below the input hint.
     *  Images get a small thumbnail preview using a data: URI from the
     *  base64 bytes already in memory — no server round trip needed.
     */
    _renderPendingBadges() {
        const container = document.getElementById('attachmentBadges');
        if (!container) return;

        if (this.pendingFiles.length === 0) {
            container.classList.add('hidden');
            container.innerHTML = '';
            return;
        }

        container.classList.remove('hidden');
        container.innerHTML = this.pendingFiles.map((f, i) => {
            const sizeKB = (f.size / 1024).toFixed(1);
            const shortName = f.name.length > 25 ? f.name.slice(0, 22) + '...' : f.name;
            // Inline thumbnail for images — shows the actual image in the badge
            const isImage = f.media_type.startsWith('image/');
            const thumb = isImage
                ? `<img class="badge-thumb" src="data:${f.media_type};base64,${f.data}" alt="${f.name}">`
                : `<span class="badge-icon">\u{1F4C4}</span>`;
            return `<span class="file-badge" data-index="${i}">
                ${thumb}
                <span class="badge-name" title="${f.name}">${shortName}</span>
                <span class="badge-size">(${sizeKB} KB)</span>
                <span class="badge-remove" onclick="window.ppxai._removePendingFile(${i})">\u00D7</span>
            </span>`;
        }).join('');
    }

    /** Remove a staged file by index (called from badge X button). */
    _removePendingFile(index) {
        this.pendingFiles.splice(index, 1);
        this._renderPendingBadges();
    }

    _showDragOverlay() {
        if (document.getElementById('drag-overlay')) return;
        const overlay = document.createElement('div');
        overlay.id = 'drag-overlay';
        overlay.className = 'drag-overlay';
        overlay.innerHTML = '<div class="drag-overlay-text">\u{1F4CE} Drop files to attach</div>';
        document.body.appendChild(overlay);
    }

    _hideDragOverlay() {
        const overlay = document.getElementById('drag-overlay');
        if (overlay) overlay.remove();
    }

    /**
     * Preview an attached file by key (called via onclick from message HTML).
     * Opens in the right-side split panel using the existing RightPanelFrame
     * infrastructure — same preview experience as clicking files in the
     * sidebar, but with bytes from the attachment staging buffer instead
     * of a server fetch.
     */
    _previewAttachment(key) {
        const entry = (window._ppxaiAttachData || {})[key];
        if (!entry) return;

        if (!this.rightPanelFrame) {
            // Fallback if right panel isn't available
            if (entry.media_type.startsWith('image/')) {
                this._openImagePreview(entry.name, entry.media_type, entry.data);
            }
            return;
        }

        // Build a shared context bag once; each renderer destructures
        // what it needs. Centralizes the b64-bytes-to-KB size math too.
        const ctx = {
            frame: this.rightPanelFrame,
            name: entry.name,
            mediaType: entry.media_type,
            b64: entry.data,
            sizeKB: (entry.data.length * 3 / 4 / 1024).toFixed(1),
        };
        const { mediaType, name } = ctx;

        if (mediaType.startsWith('image/')) {
            this._renderImageAttachment(ctx);
        } else if (mediaType === 'application/pdf') {
            this._renderPdfAttachment(ctx);
        } else if (mediaType.includes('sheet') || mediaType.includes('excel')
                   || name.endsWith('.xlsx') || name.endsWith('.xls') || name.endsWith('.csv')) {
            this._renderSpreadsheetAttachment(ctx);
        } else if (mediaType.includes('presentation') || mediaType.includes('powerpoint')
                   || name.endsWith('.pptx') || name.endsWith('.ppt')) {
            this._renderPresentationAttachment(ctx);
        } else if (mediaType.includes('word') || mediaType === 'application/msword'
                   || name.endsWith('.docx') || name.endsWith('.doc')) {
            this._renderWordAttachment(ctx);
        } else {
            this._renderGenericAttachment(ctx);
        }
    }

    _renderImageAttachment({ frame, name, mediaType, b64, sizeKB }) {
        const view = new AttachmentView(name, `attachment:${name}`, '\u{1F5BC}', (container) => {
            container.innerHTML = `
                <div class="rpf-view-toolbar">
                    <span class="rpf-view-info">Image • ${sizeKB} KB</span>
                    <button class="rpf-btn ifv-zoom-btn" title="Toggle zoom">\u{1F50D} Zoom</button>
                </div>
                <div class="ifv-img-wrapper">
                    <img class="ifv-img"
                         src="data:${mediaType};base64,${b64}"
                         alt="${name}"
                         title="Click to toggle zoom"
                         style="max-width:100%; max-height:100%;">
                </div>`;
            let zoomed = false;
            const img = container.querySelector('.ifv-img');
            const zoomBtn = container.querySelector('.ifv-zoom-btn');
            const toggleZoom = () => {
                zoomed = !zoomed;
                img.style.maxWidth = zoomed ? 'none' : '100%';
                img.style.maxHeight = zoomed ? 'none' : '100%';
                zoomBtn.textContent = zoomed ? '\u{1F50D} Fit' : '\u{1F50D} Zoom';
            };
            if (img) img.addEventListener('click', toggleZoom);
            if (zoomBtn) zoomBtn.addEventListener('click', toggleZoom);
        });
        frame.push(view);
    }

    _renderPdfAttachment({ frame, name, b64, sizeKB }) {
        // Use Blob URL instead of data: URI - large base64 PDFs
        // exceed browser limits for embed src attributes.
        const byteStr = atob(b64);
        const bytes = new Uint8Array(byteStr.length);
        for (let i = 0; i < byteStr.length; i++) bytes[i] = byteStr.charCodeAt(i);
        const blob = new Blob([bytes], { type: 'application/pdf' });
        const blobUrl = URL.createObjectURL(blob);
        const view = new AttachmentView(name, `attachment:${name}`, '\u{1F4D5}', (container) => {
            container.innerHTML = `
                <div class="rpf-view-toolbar">
                    <span class="rpf-view-info">PDF • ${sizeKB} KB</span>
                </div>
                <div class="pfv-embed-wrapper" style="flex:1; min-height:0;">
                    <iframe src="${blobUrl}"
                            style="width:100%; height:100%; border:none;">
                    </iframe>
                </div>`;
        });
        // Clean up Blob URL when view is evicted from stack
        const origUnmount = view.unmount.bind(view);
        view.unmount = () => { URL.revokeObjectURL(blobUrl); origUnmount(); };
        frame.push(view);
    }

    // v1.18.7: Office attachment renderers delegate the actual rendering
    // to OfficeFileView's static helpers — same UI as the file-tree
    // preview path, just driven from a SessionFileStore file_id / b64
    // payload instead of a working-dir path. One render implementation,
    // two entry points; the structural duplication that pre-dated v1.18.7
    // is gone.

    _renderSpreadsheetAttachment({ frame, name, b64, sizeKB }) {
        const isCsv = name.toLowerCase().endsWith('.csv');
        const view = new AttachmentView(name, `attachment:${name}`, '\u{1F4CA}', (container) => {
            container.innerHTML = `
                <div class="rpf-view-toolbar">
                    <span class="rpf-view-info">Loading spreadsheet…</span>
                </div>
                <div class="xlsx-preview" style="flex:1; overflow:auto;"></div>`;
            const previewEl = container.querySelector('.xlsx-preview');
            const infoEl    = container.querySelector('.rpf-view-info');
            OfficeFileView.renderSheetJsInto(previewEl, infoEl, b64, isCsv, sizeKB);
        });
        frame.push(view);
    }

    _renderPresentationAttachment({ frame, name, b64, sizeKB }) {
        const fileId = (this.state.contextAttachments || []).find(
            a => a.name === name
        )?.file_id || '';
        const apiClient = this.apiClient;
        let revokeHandle = null;
        let unmounted = false;  // item 28: guard the async .then against unmount-before-resolve
        const view = new AttachmentView(name, `attachment:${name}`, '\u{1F4CA}', (container) => {
            container.innerHTML = `
                <div class="rpf-view-toolbar">
                    <span class="rpf-view-info">Loading slides…</span>
                </div>
                <div class="pptx-preview" style="flex:1; display:flex; flex-direction:column; overflow:hidden;"></div>`;
            const previewEl = container.querySelector('.pptx-preview');
            const infoEl    = container.querySelector('.rpf-view-info');
            if (!fileId) {
                previewEl.innerHTML = '<p style="padding:16px; color:var(--text-muted);">No file_id — cannot render slides. Re-attach the file.</p>';
                infoEl.textContent = 'PowerPoint Presentation';
                return;
            }
            fetch(`files/preview/${fileId}?total=true`, { headers: apiClient.getHeaders() })
                .then(r => r.ok ? r.json() : Promise.reject(r.statusText))
                .then(info => {
                    if (unmounted) return;  // view gone before fetch resolved — don't create blob URLs into a detached container
                    // item 26: /files/preview now returns text_fallback (200) when
                    // LibreOffice is missing — degrade to extracted text like the
                    // file-tree OfficeFileView path, not a broken raster render.
                    const degraded = info.libreoffice_available === false || info.type === 'text_fallback';
                    if (degraded) {
                        infoEl.textContent = `${info.total} slide${info.total !== 1 ? 's' : ''} • text fallback • ${sizeKB} KB`;
                        const fetchSlideText = async (n) => {
                            const r = await fetch(`files/preview/${fileId}?slide=${n}`, { headers: apiClient.getHeaders() });
                            if (!r.ok) throw new Error(`HTTP ${r.status}`);
                            const d = await r.json();
                            if (typeof d.content !== 'string') throw new Error('preview response missing "content" key');
                            return d.content;
                        };
                        revokeHandle = OfficeFileView.renderTextFallbackInto(previewEl, info.total, fetchSlideText);
                    } else {
                        infoEl.textContent = `${info.total} slide${info.total !== 1 ? 's' : ''} • ${sizeKB} KB`;
                        const fetchSlide = async (n) => {
                            const r = await fetch(`files/preview/${fileId}?slide=${n}`, { headers: apiClient.getHeaders() });
                            if (!r.ok) throw new Error('Failed');
                            return r.blob();
                        };
                        revokeHandle = OfficeFileView.renderSlideNavInto(previewEl, info.total, fetchSlide);
                    }
                    if (unmounted && revokeHandle) { revokeHandle.revoke(); revokeHandle = null; }
                })
                .catch(err => {
                    if (unmounted) return;
                    previewEl.innerHTML = `<p style="padding:16px; color:var(--error-color);">
                        Slide rendering unavailable: ${err}</p>`;
                    infoEl.textContent = `PowerPoint • ${sizeKB} KB`;
                });
        });
        const origUnmount = view.unmount.bind(view);
        view.unmount = () => {
            unmounted = true;
            if (revokeHandle) { revokeHandle.revoke(); revokeHandle = null; }
            origUnmount();
        };
        frame.push(view);
    }

    _renderWordAttachment({ frame, name, sizeKB }) {
        const fileId = (this.state.contextAttachments || []).find(
            a => a.name === name
        )?.file_id || '';
        const apiClient = this.apiClient;
        let revokeHandle = null;
        let unmounted = false;  // item 28: guard the async .then against unmount-before-resolve
        const view = new AttachmentView(name, `attachment:${name}`, '\u{1F4C4}', (container) => {
            container.innerHTML = `
                <div class="rpf-view-toolbar">
                    <span class="rpf-view-info">Loading document…</span>
                </div>
                <div class="docx-preview" style="flex:1; min-height:0;"></div>`;
            const previewEl = container.querySelector('.docx-preview');
            const infoEl    = container.querySelector('.rpf-view-info');
            if (!fileId) {
                previewEl.innerHTML = '<p style="padding:16px; color:var(--text-muted);">No file_id — cannot render document. Re-attach the file.</p>';
                infoEl.textContent = `Word Document • ${sizeKB} KB`;
                return;
            }
            // item 26: when LibreOffice is missing the server now returns a 200
            // JSON text_fallback (not a PDF blob, not a 503). Branch on the
            // response content-type so we render text instead of feeding JSON
            // to the PDF iframe.
            fetch(`files/preview/${fileId}?slide=1`, { headers: apiClient.getHeaders() })
                .then(async (r) => {
                    if (!r.ok) return Promise.reject(r.statusText);
                    const ct = r.headers.get('content-type') || '';
                    if (ct.includes('application/json')) {
                        const d = await r.json();
                        if (typeof d.content !== 'string') throw new Error('preview response missing "content" key');
                        return { kind: 'text', content: d.content };
                    }
                    return { kind: 'pdf', blob: await r.blob() };
                })
                .then(result => {
                    if (unmounted) return;
                    infoEl.textContent = `Word Document • ${sizeKB} KB`;
                    if (result.kind === 'pdf') {
                        revokeHandle = OfficeFileView.renderDocxPdfInto(previewEl, result.blob);
                        if (unmounted && revokeHandle) { revokeHandle.revoke(); revokeHandle = null; }
                    } else {
                        // text fallback — reuse the shared renderer (single unit).
                        revokeHandle = OfficeFileView.renderTextFallbackInto(
                            previewEl, 1, async () => result.content,
                        );
                    }
                })
                .catch(err => {
                    if (unmounted) return;
                    infoEl.textContent = `Word Document • ${sizeKB} KB`;
                    previewEl.innerHTML = `<div style="padding:24px; color:var(--text-secondary);">
                        <h3 style="margin-bottom:12px; color:var(--text-primary);">${name}</h3>
                        <p style="margin-bottom:8px;">Word Document • ${sizeKB} KB</p>
                        <p style="font-size:12px; opacity:0.7;">
                            PDF conversion unavailable: ${err}<br>
                            Ask the model to summarize or analyze its contents.
                        </p>
                    </div>`;
                });
        });
        const origUnmount = view.unmount.bind(view);
        view.unmount = () => {
            unmounted = true;
            if (revokeHandle) { revokeHandle.revoke(); revokeHandle = null; }
            origUnmount();
        };
        frame.push(view);
    }

    _renderGenericAttachment({ frame, name, mediaType, b64, sizeKB }) {
        // Other office files -> info panel; anything else -> decode as text.
        const officeMimes = [
            'application/vnd.openxmlformats-officedocument.',
            'application/msword',
        ];
        const isOffice = officeMimes.some(m => mediaType.startsWith(m));
        if (isOffice) {
            const typeLabel = `${name.split('.').pop().toUpperCase()} Document`;
            const view = new AttachmentView(name, `attachment:${name}`, '\u{1F4C4}', (container) => {
                container.innerHTML = `
                    <div class="rpf-view-toolbar">
                        <span class="rpf-view-info">${typeLabel} • ${sizeKB} KB</span>
                    </div>
                    <div style="padding:24px; color:var(--text-secondary);">
                        <h3 style="margin-bottom:12px; color:var(--text-primary);">${name}</h3>
                        <p style="margin-bottom:8px;">${typeLabel} • ${sizeKB} KB</p>
                        <p style="font-size:12px; opacity:0.7;">
                            Browser preview is not available for this file type.
                            Ask the model to summarize or analyze its contents.
                        </p>
                    </div>`;
            });
            frame.push(view);
            return;
        }
        // Text/code files - decode and show as pre
        try {
            const text = atob(b64);
            const view = new AttachmentView(name, `attachment:${name}`, '\u{1F4C4}', (container) => {
                container.innerHTML = `
                    <div class="rpf-view-toolbar">
                        <span class="rpf-view-info">File • ${sizeKB} KB</span>
                    </div>
                    <pre style="padding:16px; overflow:auto; flex:1;">${text.replace(/</g,'&lt;').replace(/>/g,'&gt;')}</pre>`;
            });
            frame.push(view);
        } catch (e) {
            console.error('[ppxai] File preview failed:', e);
        }
    }

    /**
     * Open an image in a full-screen lightbox overlay.
     * Uses a data: URI for immediate display — no server round trip.
     * Browsers block window.open on data: URIs, so we use an in-page
     * overlay instead.
     */
    _openImagePreview(name, mediaType, b64Data) {
        // Remove any existing lightbox
        const existing = document.getElementById('image-lightbox');
        if (existing) existing.remove();

        const overlay = document.createElement('div');
        overlay.id = 'image-lightbox';
        overlay.className = 'image-lightbox';
        overlay.innerHTML = `
            <div class="lightbox-header">
                <span class="lightbox-title">${name}</span>
                <button class="lightbox-close" title="Close (Esc)">\u00D7</button>
            </div>
            <div class="lightbox-body">
                <img src="data:${mediaType};base64,${b64Data}" alt="${name}">
            </div>`;

        // Close on backdrop click, close button, or Escape
        overlay.addEventListener('click', (e) => {
            if (e.target === overlay || e.target.closest('.lightbox-close')) {
                overlay.remove();
            }
        });
        const escHandler = (e) => {
            if (e.key === 'Escape') {
                overlay.remove();
                document.removeEventListener('keydown', escHandler);
            }
        };
        document.addEventListener('keydown', escHandler);

        document.body.appendChild(overlay);
    }

    async loadInitialState() {
        try {
            // Load providers
            const providersData = await this.apiClient.getProviders();
            this.populateProviders(providersData.providers);

            // Load status — returns full AppState snapshot from server.
            // Sync all known fields so local state matches server from the start.
            const status = await this.apiClient.getStatus();
            this.state.currentProvider = status.provider || '';
            this.state.currentModel = status.model || '';
            this.state.toolsEnabled = status.tools_enabled || false;
            this.state.toolsVerbose = status.tools_verbose || false;
            this.state.agentMode = status.agent_mode || false;
            this.state.debugLog = status.debug_log || false;
            this.state.workingDir = status.working_dir || '';
            this.state.contextAttachments = status.context_attachments || [];
            // v1.18.8: session auto-restore mode ("always" | "prompt" | "never").
            this._autoRestoreMode = status.auto_restore || 'prompt';

            // Select current provider/model
            this.elements.providerSelect.value = this.state.currentProvider;
            await this.loadModels();
            this.elements.modelSelect.value = this.state.currentModel;

            // Update badges
            this.updateToolsBadge();
            this.updateAgentBadge();
            this.updateAttachmentBadge();
            if (this.state.workingDir) {
                this.updateFolderBadge(this.state.workingDir);
            } else {
                // Fallback: dedicated endpoint if snapshot had empty working_dir
                await this.loadWorkingDir();
            }

            // Load checkpoint status (agent_mode already synced from /status above)
            try {
                const agentData = await this.apiClient.getAgentStatus();
                // Update undo badge from checkpoint data
                if (agentData.checkpoint && agentData.checkpoint.last_checkpoint) {
                    this.state.lastCheckpoint = agentData.checkpoint.last_checkpoint;
                    this.elements.undoBadge.classList.remove('hidden');
                    this.elements.undoBadge.disabled = !agentData.checkpoint.is_valid;
                } else {
                    this.elements.undoBadge.classList.add('hidden');
                }
            } catch {}

            // Load usage and context info
            await this.updateUsage();
            await this.updateContextInfo();

            // Update menu indicators (already synced from /status above)
            this.updateVerboseIndicator();
            this.updateDebugIndicator();

            // Load bootstrap hints status (shows active AGENTS.md hints)
            await this.loadHintsStatus();

            // v1.13.9: Check for last session to restore
            await this.checkSessionRestore();

        } catch (error) {
            this.showError(`Failed to load initial state: ${error.message}`);
        }
    }

    /**
     * Check if there's a last session to restore (v1.13.9)
     */
    async checkSessionRestore() {
        // v1.18.8: honor the server's auto_restore mode instead of always
        // popping a confirm(). "never" skips; "always" restores silently
        // (no fragile blocking dialog — fixes restore landing on defaults
        // when the confirm was dismissed/suppressed); "prompt" still asks.
        const mode = this._autoRestoreMode || 'prompt';
        if (mode === 'never') return;
        try {
            const data = await this.apiClient.getLastSession();

            if (data.last_session && data.last_session.name) {
                const session = data.last_session;
                const msgCount = session.message_count || 0;

                if (mode === 'always') {
                    await this.restoreLastSession();
                    return;
                }

                // mode === 'prompt'
                const restorePrompt = session.dirty
                    ? `Restore interrupted session "${session.name}" (${msgCount} messages)?`
                    : `Restore last session "${session.name}" (${msgCount} messages)?`;

                if (confirm(restorePrompt)) {
                    await this.restoreLastSession();
                }
            }
        } catch (error) {
            console.log('[PpxaiApp] No session to restore:', error.message);
        }
    }

    /**
     * Restore the last session (v1.13.9)
     * v1.15.3: Now restores provider and model from session metadata
     */
    async restoreLastSession() {
        try {
            const data = await this.apiClient.restoreSession();
            this.showSystemMessage(`✓ Session restored: ${data.name} (${data.message_count} messages)`);
            // The restore's events carry the new session_name; its
            // subscriber re-renders the restored conversation.
            this.commandDispatcher._drainEvents(data.events);

            // Update state from restored session — AppState writes
            // fire their respective DOM-side subscribers
            // (badge + file tree for workingDir, badge for tools).
            if (data.working_dir) {
                this.state.workingDir = data.working_dir;
            }
            if (data.tools_enabled) {
                this.state.toolsEnabled = true;
                this.updateToolsBadge();
            }

            // Restore provider and model (v1.15.3)
            if (data.provider) {
                this.state.currentProvider = data.provider;
                this.elements.providerSelect.value = data.provider;
                console.log(`[PpxaiApp] Restored provider: ${data.provider}`);
            }
            if (data.model) {
                this.state.currentModel = data.model;
                // Reload models for the restored provider
                await this.loadModels();
                this.elements.modelSelect.value = data.model;
                console.log(`[PpxaiApp] Restored model: ${data.model}`);
            }

            // Reload working dir badge
            await this.loadWorkingDir();
        } catch (error) {
            console.error('[PpxaiApp] Failed to restore session:', error);
            this.showSystemMessage('Failed to restore session', 'error');
        }
    }

    populateProviders(providers) {
        this.elements.providerSelect.innerHTML = '';
        providers.forEach(p => {
            const option = document.createElement('option');
            option.value = p.id;
            option.textContent = p.name;
            if (!p.has_api_key) option.disabled = true;
            this.elements.providerSelect.appendChild(option);
        });
    }

    async loadModels() {
        try {
            const data = await this.apiClient.getModels();

            this.elements.modelSelect.innerHTML = '';
            data.models.forEach(m => {
                const option = document.createElement('option');
                option.value = m.id;
                option.textContent = m.name;
                option.title = m.description;
                this.elements.modelSelect.appendChild(option);
            });
        } catch (error) {
            console.error('Failed to load models:', error);
        }
    }

    async handleProviderChange() {
        const providerId = this.elements.providerSelect.value;
        try {
            const data = await this.apiClient.setProvider(providerId);
            // "Loading the <provider> provider…" and friends (ADR 0016 §5)
            // ride on the response's events, as on a /provider command.
            this.commandDispatcher._drainEvents(data.events);
            this.state.currentProvider = providerId;
            await this.loadModels();

            // Get new default model
            const status = await this.apiClient.getStatus();
            this.state.currentModel = status.model;
            this.elements.modelSelect.value = this.state.currentModel;

            let msg = `Switched to provider: ${providerId}`;
            if (data.context_reset) {
                msg += ` (${data.context_reset} messages cleared from context)`;
            }
            this.showSystemMessage(msg);

            // Refresh badges directly. Until ADR 0016 step 4 the
            // response's `events` were ignored here, so this call was the
            // only refresh before the user's next message; they are now
            // drained above, and this stays as the explicit refresh.
            // VSCode does the symmetric direct updateStatus() call
            // (extension.ts:switchProvider/Model).
            await this.updateContextInfo();
            await this.updateUsage();
            // v1.18.6 fix: re-anchor full AppState (including
            // modelSupportsVision) so the attach-button badge reflects
            // the new model's vision capability immediately. Without
            // this, the badge tooltip lies until the user sends the
            // first chat (which is when state_sync events finally drain
            // from the engine queue per the comment block above).
            await this._reanchorFromServer();
        } catch (error) {
            // v1.19.2: the server refuses a switch while a response streams
            // (409). Put the dropdown back on the provider actually in use.
            this.elements.providerSelect.value = this.state.currentProvider;
            this.showError(`Failed to switch provider: ${error.message}`);
        }
    }

    async handleModelChange() {
        const modelId = this.elements.modelSelect.value;
        try {
            const data = await this.apiClient.setModel(modelId);
            this.state.currentModel = modelId;
            let msg = `Switched to model: ${modelId}`;
            if (data.context_reset) {
                msg += ` (${data.context_reset} messages cleared from context)`;
            }
            this.showSystemMessage(msg);
            // See handleProviderChange — same envelope-drain caveat.
            await this.updateContextInfo();
            await this.updateUsage();
            // v1.18.6 fix: re-anchor modelSupportsVision (see
            // handleProviderChange for the rationale).
            await this._reanchorFromServer();
        } catch (error) {
            // v1.19.2: see handleProviderChange — revert the dropdown.
            this.elements.modelSelect.value = this.state.currentModel;
            this.showError(`Failed to switch model: ${error.message}`);
        }
    }

    // === Tools & Agent ===

    async toggleTools() {
        try {
            const newState = !this.state.toolsEnabled;
            await this.apiClient.setToolsEnabled(newState);
            this.state.toolsEnabled = newState;
            this.updateToolsBadge();
            this.showSystemMessage(`Tools ${newState ? 'enabled' : 'disabled'}`);
        } catch (error) {
            this.showError(`Failed to toggle tools: ${error.message}`);
        }
    }

    updateToolsBadge() {
        this.elements.toolsStatus.textContent = `Tools: ${this.state.toolsEnabled ? 'on' : 'off'}`;
        this.elements.toolsBadge.classList.toggle('enabled', this.state.toolsEnabled);
    }

    async toggleAgent() {
        try {
            const newState = !this.state.agentMode;
            const data = await (newState ? this.apiClient.enableAgent() : this.apiClient.disableAgent());
            this.state.agentMode = data.agent_mode;
            this.state.toolsEnabled = data.tools_enabled || this.state.toolsEnabled;
            this.updateAgentBadge();
            this.updateToolsBadge();
            this.showSystemMessage(`Agent mode ${this.state.agentMode ? 'enabled' : 'disabled'}`);
        } catch (error) {
            this.showError(`Failed to toggle agent: ${error.message}`);
        }
    }

    updateAgentBadge() {
        this.elements.agentStatus.textContent = `Agent: ${this.state.agentMode ? 'on' : 'off'}`;
        this.elements.agentBadge.classList.toggle('enabled', this.state.agentMode);
    }

    async undoCheckpoint() {
        try {
            const data = await this.apiClient.undoCheckpoint();
            this.showSystemMessage(data.message || 'Checkpoint restored');
            this.elements.undoBadge.classList.add('hidden');
            this.state.lastCheckpoint = null;
        } catch (error) {
            this.showError(`Undo failed: ${error.message}`);
        }
    }

    // === Chat ===

    async sendMessage() {
        const content = this.elements.messageInput.value.trim();
        if (!content || this.state.isStreaming || this.state.isSending) return;

        // Debounce guard to prevent rapid-fire
        this.state.isSending = true;

        // Save to history — unless it carries a secret (ADR 0007 step
        // 3a-sec). `/token set <bearer>` must not be recallable with
        // ArrowUp and must not be written to localStorage, where it would
        // outlive the tab. Driven by the roster's `sensitive` flag, never
        // by a hardcoded command name; with no roster EVERY slash
        // command's args count as secret (fail closed, as in the
        // dispatcher).
        if (content !== this.state.commandHistory[0]
                && !this._isSensitiveInput(content)) {
            this.state.commandHistory.unshift(content);
            if (this.state.commandHistory.length > 100) this.state.commandHistory.pop();
            localStorage.setItem('ppxai-history', JSON.stringify(this.state.commandHistory));
        }
        this.state.historyIndex = -1;

        // Clear input
        this.elements.messageInput.value = '';
        this.elements.messageInput.style.height = 'auto';
        this.hideAutocomplete();

        // Hide welcome message
        const welcome = this.elements.messagesContainer.querySelector('.welcome-message');
        if (welcome) welcome.remove();

        // Handle slash commands
        if (content.startsWith('/')) {
            try {
                await this.handleSlashCommand(content);
            } finally {
                this.state.isSending = false;
            }
            return;
        }

        // Show user message with clickable attachment indicators.
        // Images get inline thumbnails, PDFs/other get file badges.
        // All are clickable: images open a lightbox, PDFs open in
        // browser's built-in viewer via Blob URL.
        if (this.pendingFiles.length > 0) {
            // Store file data in a global map so onclick handlers can
            // retrieve it after pendingFiles is cleared. Using a global
            // map + onclick attributes is more reliable than event
            // delegation through complex innerHTML-rendered DOM.
            if (!window._ppxaiAttachData) window._ppxaiAttachData = {};
            const attachId = Date.now();

            let attachHtml = '<div class="message-attachments">';
            for (let i = 0; i < this.pendingFiles.length; i++) {
                const f = this.pendingFiles[i];
                const key = `${attachId}_${i}`;
                window._ppxaiAttachData[key] = {
                    name: f.name,
                    media_type: f.media_type,
                    data: f.data,
                };
                const sizeKB = (f.size / 1024).toFixed(1);
                if (f.media_type.startsWith('image/')) {
                    attachHtml += `<img class="attachment-thumbnail" `
                        + `src="data:${f.media_type};base64,${f.data}" `
                        + `alt="${f.name}" `
                        + `title="${f.name} (${sizeKB} KB) — click to preview" `
                        + `onclick="window.ppxai._previewAttachment('${key}')">`;
                } else {
                    attachHtml += `<span class="attachment-file-badge" `
                        + `title="${f.name} (${sizeKB} KB) — click to preview" `
                        + `onclick="window.ppxai._previewAttachment('${key}')">`
                        + `\u{1F4CE} ${f.name}</span>`;
                }
            }
            attachHtml += '</div>';

            const msgEl = this.addMessage('user', '');
            const contentEl = msgEl.querySelector('.message-content');
            if (contentEl) {
                contentEl.innerHTML = this.renderMarkdown(content) + attachHtml;
            }
        } else {
            this.addMessage('user', content);
        }

        // Snapshot pending files and clear the staging buffer before
        // streaming starts — same pattern as Rich TUI's try/finally.
        const files = [...this.pendingFiles];
        this.pendingFiles = [];
        this._renderPendingBadges();

        // Start streaming (isSending will be reset by streamChat's finally block)
        await this.streamChat(content, files);
    }

    async streamChat(message, files = []) {
        this.state.isStreaming = true;
        this.elements.streamingBadge.classList.remove('hidden');
        this.state.currentAbortController = new AbortController();

        // Create assistant message container
        const msgEl = this.addMessage('assistant', '', true);
        const contentEl = msgEl.querySelector('.message-content');
        let fullContent = '';
        // Track inline image markdown appended during streaming so stream_end doesn't lose it
        this._streamInlineImages = '';

        // Track this as the current assistant message for correct tool call ordering
        this.state.currentAssistantMessage = msgEl;

        try {
            // v1.16.2: Delegate SSE fetch + line-buffering to StreamHandler
            // v1.17.4 Phase 5.3: pass files array for multimodal attachments
            for await (const event of this.streamHandler.stream(message, this.state.currentAbortController.signal, files)) {
                fullContent = this.handleStreamEvent(event, contentEl, fullContent);
            }

            // Final render
            if (fullContent) {
                contentEl.innerHTML = this.renderMarkdown(fullContent);
            }

        } catch (error) {
            if (error.name === 'AbortError') {
                this.showSystemMessage('*Interrupted*');
            } else {
                this.showError(`Chat error: ${error.message}`);
            }
        } finally {
            this.state.isStreaming = false;
            this.state.isSending = false;
            this.elements.streamingBadge.classList.add('hidden');
            this.state.currentAbortController = null;
            // v1.19.3: close the per-turn tool strip BEFORE dropping the
            // anchor it was inserted against. Runs on error and abort too, so
            // an interrupted tool loop cannot leak into the next turn.
            this.endToolTurn();
            this.state.currentAssistantMessage = null;
            // The usage badge shows the CUMULATIVE session total, so fetch it
            // via GET /usage (authoritative running total). STREAM_END metadata
            // carries only the PER-TURN usage — rendering that made the
            // "Session" badge shrink/fluctuate each turn instead of accumulating.
            await this.updateUsage();
            await this.updateContextInfo();
            this.scrollToBottom();
        }
    }

    handleStreamEvent(event, contentEl, fullContent) {
        switch (event.type) {
            case 'stream_start':
                // Model info from engine — no UI action needed, chunks follow
                break;

            case 'reasoning_chunk':
                // v1.13.9: Reasoning tokens from DeepSeek R1, GPT-OSS 120B
                // Show in collapsible thinking section
                this.appendReasoningChunk(contentEl, event.data);
                break;

            case 'stream_chunk':
                // v1.13.2: Clear thinking indicator when first content arrives
                if (!fullContent && event.data) {
                    this.clearThinkingIndicator(contentEl);
                    // v1.13.9: Close reasoning section when content starts
                    this.closeReasoningSection(contentEl);
                }
                fullContent += event.data || '';
                // Debounce markdown rendering via rAF — avoids layout thrashing
                if (!this._streamRafPending) {
                    this._streamRafPending = true;
                    requestAnimationFrame(() => {
                        contentEl.innerHTML = this.renderMarkdown(fullContent);
                        this.scrollToBottom();
                        this._streamRafPending = false;
                    });
                }
                break;

            case 'stream_end':
                // v1.13.2: Clear thinking indicator on stream end
                this.clearThinkingIndicator(contentEl);
                // Full response (especially when tools are used).
                // Append any inline image markdown that was injected during streaming —
                // stream_end carries the canonical text-only response from the server.
                if (event.data && event.data.trim()) {
                    // Inline images precede the AI text — preserves the order shown
                    // during streaming (display_file fires before the final response).
                    fullContent = (this._streamInlineImages || '') + event.data;
                    contentEl.innerHTML = this.renderMarkdown(fullContent);
                } else if (!fullContent) {
                    // v1.13.2: Handle empty responses from AI (common with GPT-OSS 120B after tool iterations)
                    contentEl.innerHTML = '<em class="empty-response">Task completed. (No additional response from AI)</em>';
                }
                // ADR 0019: the turn's numbered sources, under the answer. A
                // sibling of the content element, so the final re-render of
                // the content (after the stream loop) leaves it in place.
                if (window.PpxaiSources) {
                    window.PpxaiSources.attachSources(contentEl, event.metadata && event.metadata.sources);
                }
                break;

            case 'tool_group_start':
                this.onToolGroupStart(event.data);
                break;

            case 'tool_group_end':
                this.onToolGroupEnd(event.data);
                break;

            case 'tool_call':
                this.showToolCall(event.data);
                break;

            case 'tool_result':
                this.showToolResult(event.data);
                break;

            case 'tool_error':
                // event.data is {tool: "...", error: "..."} object
                const toolErr = event.data;
                const toolErrMsg = toolErr?.error || (typeof toolErr === 'string' ? toolErr : JSON.stringify(toolErr));
                this.showError(`Tool error (${toolErr?.tool || 'unknown'}): ${toolErrMsg}`);
                break;

            case 'consent_request':
                this.handleConsentRequest(event.data);
                break;

            case 'context_injected':
                this.showContextInjected(event.data);
                break;

            case 'status':
                // v1.16.0: Suppress individual checkpoint/snapshot bubbles — the
                // final "Changes committed: <hash>" message provides sufficient context.
                if (typeof event.data === 'string' && (event.data.startsWith('✓ Checkpoint created:') || event.data.startsWith('✓ Snapshot saved:'))) {
                    this.state.checkpointCount = (this.state.checkpointCount || 0) + 1;
                } else {
                    let msg = event.data;
                    // Enrich commit message with checkpoint count
                    if (this.state.checkpointCount > 0 && typeof msg === 'string' && msg.startsWith('✓ Changes committed:')) {
                        msg += ` (${this.state.checkpointCount} file${this.state.checkpointCount !== 1 ? 's' : ''} checkpointed)`;
                        this.state.checkpointCount = 0;
                    }
                    this.showSystemMessage(msg);
                }
                break;

            case 'working_dir_changed':
                // v1.18.1 Phase C: write through AppState, the
                // _onWorkingDirChanged subscriber does the badge +
                // file-tree refresh. AppState.set is equality-
                // deduplicated, so session restore replaying the
                // same cwd three times only fires the side-effects
                // once — replaces the prior 300ms debounce hack.
                if (event.data && event.data.path) {
                    this.state.workingDir = event.data.path;
                }
                break;

            case 'agent_iteration': {
                // v1.19.3: this used to add its own system message per
                // iteration, doubling the strips it was already competing
                // with. Inside a tool turn it is progress on the strip; with
                // no strip (no tools used) the old message is still the only
                // signal the loop is advancing.
                const iter = event.data;
                const turnLabel = this._toolTurn
                    ? this._toolTurn.el.querySelector('.tool-turn-label')
                    : null;
                if (turnLabel) {
                    turnLabel.textContent =
                        `Working… step ${iter.iteration || 0}/${iter.max || 10}`;
                } else {
                    this.showSystemMessage(`━━━ Iteration ${iter.iteration || 0}/${iter.max || 10} ━━━`);
                }
                break;
            }

            case 'agent_complete':
                this.showSystemMessage('✅ Task completed!');
                // Only show undo badge if a commit was made (checkpoint exists)
                if (event.data && event.data.commit) {
                    this.elements.undoBadge.classList.remove('hidden');
                }
                break;

            case 'agent_max_iterations':
                this.showSystemMessage('⚠️ Max iterations reached. Task may be incomplete.');
                break;

            case 'info':
                // v1.13.2: Display processing/iteration info messages
                // These are emitted during tool iterations to show progress
                const infoMsg = typeof event.data === 'string' ? event.data : (event.data?.message || '');
                if (infoMsg) {
                    this.updateThinkingIndicator(infoMsg, contentEl);
                }
                break;

            case 'state_sync':
                // v1.17.1: Engine pushed a state change — sync local AppState.
                // event.data is {key: value} dict with one or more changed fields.
                if (event.data && typeof event.data === 'object') {
                    this.handleStateSync(event.data);
                }
                break;

            case 'error':
                this.showError(event.data);
                break;

            case 'display_file':
                // v1.15.2: Handle display_file event from AI tool
                if (event.data && event.data.filepath) {
                    const fp = event.data.filepath;
                    // v1.16.2: Inject inline image into chat bubble for image files
                    const imgExt = fp.split('.').pop().toLowerCase();
                    const inlineImageExts = new Set(['png','jpg','jpeg','gif','svg','webp','bmp','ico']);
                    if (inlineImageExts.has(imgExt)) {
                        // v1.18.1 hotfix: append ?session= so the server resolves
                        // the path against THIS user's session (and its working
                        // dir / file_store), not the default session. <img> tags
                        // can't add custom headers, so the session ID has to ride
                        // on the URL itself.
                        const sid = encodeURIComponent(this.apiClient.getSessionId());
                        const imgUrl = `${this.apiClient.serverUrl}/files/image/${encodeURIComponent(fp)}?session=${sid}`;
                        const basename = fp.split('/').pop().split('\\').pop();
                        const inlineImgMd = `\n\n![${basename}](${imgUrl})\n`;
                        fullContent += inlineImgMd;
                        // Keep a separate copy so stream_end can re-append it (stream_end
                        // overwrites fullContent with the server's text-only response).
                        this._streamInlineImages = (this._streamInlineImages || '') + inlineImgMd;
                        contentEl.innerHTML = this.renderMarkdown(fullContent);
                        // Click inline image → zoom overlay (lightbox)
                        const img = contentEl.querySelector(`img[src="${imgUrl}"]`);
                        if (img) {
                            img.title = 'Click to zoom';
                            img.addEventListener('click', () => this._showImageOverlay(imgUrl, basename));
                        }
                        this.scrollToBottom();
                    } else {
                        // Non-image files → open in RightPanelFrame
                        this.displayFileFromEvent(fp);
                    }
                }
                break;

            case 'warning':
                // v1.15.2: Handle validation warnings (hallucination detection)
                if (event.data) {
                    this.showValidationWarning(event.data);
                }
                break;
        }

        return fullContent;
    }

    /**
     * An event that arrived outside a chat stream: in a command's or a
     * REST mutation's `events[]` (command-dispatcher `_drainEvents`, the
     * cwd-anchor 409). Only the kinds that need no streaming bubble are
     * handled, through the same cases as the live stream; stream-only
     * kinds (chunks, tool steps) have no bubble to land in and are skipped.
     */
    processSseEvent(event) {
        if (!event || !PpxaiApp.OUT_OF_STREAM_EVENTS.has(event.type)) return;
        this.handleStreamEvent(event, null, '');
    }

    /**
     * Show the engine's current conversation (after a restore, /load or a
     * page reload) from GET /sessions/current/messages. A conversation with
     * no turns leaves the chat as it is; one with turns replaces it.
     */
    async showConversation() {
        if (this.state.isStreaming) return;
        const token = (this._conversationRender = (this._conversationRender || 0) + 1);
        let data;
        try {
            data = await this.apiClient.getCurrentMessages();
        } catch (error) {
            console.warn('[PpxaiApp] Could not fetch the conversation:', error);
            return;
        }
        // A later call (another session switch) or a chat that started
        // meanwhile wins.
        if (token !== this._conversationRender || this.state.isStreaming) return;
        const turns = Array.isArray(data?.messages) ? data.messages : [];
        if (turns.length === 0) return;

        this._toolTurn = null;
        this._currentToolGroup = null;
        this.elements.messagesContainer.innerHTML = '';
        this._scrollSpacer.style.height = '0';
        this.elements.messagesContainer.prepend(this._scrollSpacer);
        this._domMessageCount = 0;
        for (const turn of turns) {
            let text = String(turn.text || '');
            const names = (turn.attachments || []).map((a) => a && a.name).filter(Boolean);
            if (names.length) {
                text += `\n\n\u{1F4CE} ${names.map((n) => `\`${n}\``).join(', ')}`;
            }
            this.addMessage(turn.role === 'user' ? 'user' : 'assistant', text);
        }
        this.showSystemMessage(`Conversation ${data.name || ''}: ${turns.length} messages`);
    }

    async interrupt() {
        try {
            await fetch(`${this.serverUrl}/interrupt`, {
                method: 'POST',
                headers: this.getSessionHeaders(),
                signal: AbortSignal.timeout(1000)
            });
        } catch {}

        if (this.state.currentAbortController) {
            this.state.currentAbortController.abort();
        }
    }

    // === Slash Commands ===

    async handleSlashCommand(input) {
        await this.commandDispatcher.dispatch(input);
    }

    async handleShowCommand(args) {
        // v1.18.1: route through the unified dispatcher; the
        // factory's display.show handler emits OPEN_VIEWER /
        // SHOW_IMAGE / SHOW_PDF as appropriate.
        await this.commandDispatcher.dispatch(`/show ${args}`);
    }

    // === Messages ===

    addMessage(role, content, streaming = false) {
        // Normalize multimodal content (list[dict]) to display text before
        // rendering. SSE stream chunks are always strings so this is a no-op
        // during streaming; the break point is loaded session messages where
        // content may be an OpenAI-style content-blocks array.
        content = this.normalizeContent(content);

        const msgEl = document.createElement('div');
        msgEl.className = `message ${role}-message`;

        const timestamp = new Date().toLocaleTimeString();

        // v1.13.2: Show thinking indicator for streaming assistant messages
        const thinkingHtml = streaming && role === 'assistant'
            ? '<div class="thinking-indicator"><span class="thinking-dots"></span><span class="thinking-text">Thinking...</span></div>'
            : '';

        // Add copy button for assistant messages
        const copyButton = role === 'assistant'
            ? '<button class="copy-btn" title="Copy to clipboard" onclick="window.ppxai.copyMessageToClipboard(this)">📋</button>'
            : '';

        msgEl.innerHTML = `
            <div class="message-header">
                <span class="message-role">${role === 'user' ? 'You' : role === 'assistant' ? 'Assistant' : 'System'}</span>
                <span class="message-time">${timestamp}</span>
                ${copyButton}
            </div>
            <div class="message-content">${streaming ? thinkingHtml : this.renderMarkdown(content)}</div>
        `;

        this.elements.messagesContainer.appendChild(msgEl);
        this.scrollToBottom();

        // v1.16.2: Virtual scroll — trim oldest message when DOM cap is exceeded
        this._domMessageCount++;
        const MAX_DOM_MESSAGES = 150;
        if (this._domMessageCount > MAX_DOM_MESSAGES) {
            const oldest = this.elements.messagesContainer.querySelector('.message');
            if (oldest) {
                // Batch read then write to avoid layout thrashing
                const spacerH = this._scrollSpacer.offsetHeight;
                const oldestH = oldest.offsetHeight;
                oldest.remove();
                this._scrollSpacer.style.height = (spacerH + oldestH) + 'px';
                this._domMessageCount--;
            }
        }

        return msgEl;
    }

    // v1.15.0: Copy message content to clipboard
    // v1.15.2: Added fallback for non-secure contexts
    copyMessageToClipboard(button) {
        const msgEl = button.closest('.message');
        if (!msgEl) return;

        const contentEl = msgEl.querySelector('.message-content');
        if (!contentEl) return;

        // Get text content (strips HTML but preserves text)
        const text = contentEl.innerText || contentEl.textContent;

        // Try modern Clipboard API first, then fallback
        this.copyTextToClipboard(text).then(success => {
            if (success) {
                // Visual feedback
                const originalText = button.textContent;
                button.textContent = '✓';
                button.classList.add('copied');
                setTimeout(() => {
                    button.textContent = originalText;
                    button.classList.remove('copied');
                }, 1500);
            } else {
                this.showError('Failed to copy to clipboard');
            }
        });
    }

    // v1.15.2: Copy text with fallback for non-secure contexts
    async copyTextToClipboard(text) {
        // Try modern Clipboard API first
        if (navigator.clipboard && navigator.clipboard.writeText) {
            try {
                await navigator.clipboard.writeText(text);
                return true;
            } catch (err) {
                console.warn('Clipboard API failed, trying fallback:', err);
            }
        }

        // Fallback: Create temporary textarea and use execCommand
        try {
            const textarea = document.createElement('textarea');
            textarea.value = text;
            textarea.style.position = 'fixed';
            textarea.style.left = '-9999px';
            textarea.style.top = '-9999px';
            document.body.appendChild(textarea);
            textarea.focus();
            textarea.select();

            const success = document.execCommand('copy');
            document.body.removeChild(textarea);

            if (!success) {
                console.error('execCommand copy failed');
            }
            return success;
        } catch (err) {
            console.error('Fallback copy failed:', err);
            return false;
        }
    }

    // v1.13.2: Update thinking indicator with processing status
    updateThinkingIndicator(status, contentEl) {
        if (!contentEl) return;

        // Check if we have a thinking indicator
        let indicator = contentEl.querySelector('.thinking-indicator');
        if (!indicator) {
            // Create one if content is empty
            if (!contentEl.textContent.trim()) {
                indicator = document.createElement('div');
                indicator.className = 'thinking-indicator';
                indicator.innerHTML = '<span class="thinking-dots"></span><span class="thinking-text"></span>';
                contentEl.appendChild(indicator);
            } else {
                return; // Content already present, don't overlay
            }
        }

        // Update the status text
        const textEl = indicator.querySelector('.thinking-text');
        if (textEl) {
            textEl.textContent = status;
        }
        this.scrollToBottom();
    }

    // v1.13.2: Clear thinking indicator when content arrives
    clearThinkingIndicator(contentEl) {
        if (!contentEl) return;
        const indicator = contentEl.querySelector('.thinking-indicator');
        if (indicator) {
            indicator.remove();
        }
    }

    // v1.13.9: Append reasoning chunk to collapsible section
    appendReasoningChunk(contentEl, chunk) {
        if (!contentEl || !chunk) return;

        // Clear thinking indicator when reasoning starts
        this.clearThinkingIndicator(contentEl);

        // Find or create reasoning section
        let reasoningSection = contentEl.querySelector('.reasoning-section');
        if (!reasoningSection) {
            reasoningSection = document.createElement('details');
            reasoningSection.className = 'reasoning-section';
            reasoningSection.open = true; // Start open while streaming
            reasoningSection.innerHTML = `
                <summary class="reasoning-header">
                    <span class="reasoning-icon">💭</span>
                    <span class="reasoning-title">Thinking...</span>
                </summary>
                <div class="reasoning-content"></div>
            `;
            contentEl.appendChild(reasoningSection);
        }

        // Append chunk to reasoning content
        const reasoningContent = reasoningSection.querySelector('.reasoning-content');
        if (reasoningContent) {
            reasoningContent.textContent += chunk;
        }
        this.scrollToBottom();
    }

    // v1.13.9: Close reasoning section when main content starts
    closeReasoningSection(contentEl) {
        if (!contentEl) return;
        const reasoningSection = contentEl.querySelector('.reasoning-section');
        if (reasoningSection) {
            // Update title to show it's complete
            const title = reasoningSection.querySelector('.reasoning-title');
            if (title) {
                title.textContent = 'Thought process';
            }
            // Collapse the section
            reasoningSection.open = false;
        }
    }

    showSystemMessage(content, level = 'info') {
        this.addMessage('system', content);
        // Forward to server debug log (fire-and-forget)
        fetch(`${this.serverUrl}/client-log`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ level, message: content, client: 'web' }),
        }).catch(() => {});
    }

    showError(message) {
        const msgEl = document.createElement('div');
        msgEl.className = 'message error-message';
        msgEl.innerHTML = `
            <div class="message-content">${escapeHtml(message)}</div>
        `;
        this.elements.messagesContainer.appendChild(msgEl);
        this.scrollToBottom();
        // Forward to server debug log
        fetch(`${this.serverUrl}/client-log`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ level: 'error', message, client: 'web' }),
        }).catch(() => {});
    }

    /**
     * Show a validation warning (v1.15.2 - hallucination detection)
     * @param {Object} data - Warning data with type, severity, message, details, suggested_action
     */
    showValidationWarning(data) {
        const msgEl = document.createElement('div');
        msgEl.className = `message warning-message severity-${data.severity || 'warning'}`;

        // Build warning message
        let warningIcon = '⚠️';
        if (data.severity === 'error') {
            warningIcon = '🚨';
        }

        let content = `<div class="warning-header">
            <span class="warning-icon">${warningIcon}</span>
            <span class="warning-type">${escapeHtml(data.type || 'validation_warning')}</span>
        </div>`;

        content += `<div class="warning-message-text">${escapeHtml(data.message || 'Validation warning')}</div>`;

        if (data.details) {
            content += `<div class="warning-details">${escapeHtml(data.details)}</div>`;
        }

        if (data.suggested_action) {
            content += `<div class="warning-action"><strong>Suggestion:</strong> ${escapeHtml(data.suggested_action)}</div>`;
        }

        msgEl.innerHTML = content;
        this.elements.messagesContainer.appendChild(msgEl);
        this.scrollToBottom();

        // Log to console for debugging
        console.warn('[Validation Warning]', data);
    }

    onToolGroupStart(data) {
        const iteration = data?.iteration || 0;
        const count = data?.count || 0;
        const groupEl = document.createElement('div');
        groupEl.className = 'tool-group collapsed';

        const header = document.createElement('div');
        header.className = 'tool-group-header';
        header.innerHTML = `
            <span class="tool-group-toggle">▶</span>
            <span class="tool-group-label">Iteration ${iteration}: ${count} tool${count !== 1 ? 's' : ''}</span>
            <span class="tool-group-status"></span>
        `;
        header.addEventListener('click', () => {
            groupEl.classList.toggle('collapsed');
        });
        groupEl.appendChild(header);

        const body = document.createElement('div');
        body.className = 'tool-group-body';
        groupEl.appendChild(body);

        // v1.19.3: nest inside the per-TURN wrapper. The engine emits one
        // group per tool-loop ITERATION (engine/chat.py TOOL_GROUP_START), and
        // an agentic run is usually one or two tools per iteration — so twelve
        // iterations used to stack twelve strips between the prompt and the
        // answer, each one pushing the answer further down. The wrapper is the
        // missing level above that.
        const turnEl = this._ensureToolTurn();
        if (turnEl) {
            turnEl.querySelector('.tool-turn-body').appendChild(groupEl);
            this._toolTurn.groups += 1;
            this._toolTurn.tools += count;
            this._updateToolTurnHeader();
        } else if (this.state.currentAssistantMessage) {
            this.elements.messagesContainer.insertBefore(groupEl, this.state.currentAssistantMessage);
        } else {
            this.elements.messagesContainer.appendChild(groupEl);
        }
        this._currentToolGroup = groupEl;
        this.scrollToBottom();
    }

    onToolGroupEnd(data) {
        if (!this._currentToolGroup) return;
        const allOk = data?.all_succeeded !== false;
        const tools = data?.tools || [];
        const status = allOk ? '✓' : '✗';
        const statusClass = allOk ? 'success' : 'failure';

        // Update header with tool names and status
        const label = this._currentToolGroup.querySelector('.tool-group-label');
        const statusEl = this._currentToolGroup.querySelector('.tool-group-status');
        if (label && tools.length) {
            label.textContent = `Iteration ${data?.iteration || 0}: ${tools.join(', ')}`;
        }
        if (statusEl) {
            statusEl.textContent = status;
            statusEl.className = `tool-group-status ${statusClass}`;
        }

        // v1.19.3: a single failed iteration marks the whole turn.
        if (this._toolTurn) {
            if (!allOk) this._toolTurn.failed = true;
            if (tools.length) this._toolTurn.names.push(...tools);
            this._updateToolTurnHeader();
        }

        this._currentToolGroup = null;
        this.scrollToBottom();
    }

    /**
     * Make one element with a class and optional text (v1.19.3 helper).
     *
     * `textContent`, never `innerHTML`: these strips carry tool names and
     * arguments straight from the model, and a builder that cannot express
     * markup cannot be turned into an injection by a later edit.
     */
    _el(tag, className, text) {
        const el = document.createElement(tag);
        if (className) el.className = className;
        if (text !== undefined) el.textContent = text;
        return el;
    }

    /**
     * Click + Enter/Space toggling for a collapsible strip (v1.19.3).
     *
     * Everything collapsible in this transcript was mouse-only before, with
     * no `aria-expanded` anywhere in the web app. New interactive UI does not
     * get to repeat that.
     */
    _wireDisclosure(header, target, collapsedClass) {
        const toggle = () => {
            const collapsed = target.classList.toggle(collapsedClass);
            const open = collapsedClass === 'collapsed' ? !collapsed : collapsed;
            header.setAttribute('aria-expanded', String(open));
        };
        header.addEventListener('click', toggle);
        header.addEventListener('keydown', (e) => {
            if (e.key === 'Enter' || e.key === ' ' || e.key === 'Spacebar') {
                e.preventDefault();
                toggle();
            }
        });
    }

    /**
     * Per-turn tool wrapper (v1.19.3).
     *
     * One collapsed strip per assistant turn — `14 tools · 8 steps ✓` —
     * holding every iteration group of that turn. Created lazily on the first
     * `tool_group_start`, finalised by `endToolTurn()` in the streaming
     * `finally`, so an interrupted or failed turn still closes cleanly.
     *
     * Returns null when there is no assistant message to anchor to (a tool
     * event outside a chat turn); callers then fall back to the old ungrouped
     * placement rather than dropping the bubble.
     */
    _ensureToolTurn() {
        if (this._toolTurn) return this._toolTurn.el;
        if (!this.state.currentAssistantMessage) return null;

        const el = this._el('div', 'tool-turn collapsed');

        const header = this._el('div', 'tool-turn-header');
        header.setAttribute('role', 'button');
        header.setAttribute('tabindex', '0');
        header.setAttribute('aria-expanded', 'false');

        const toggleIcon = this._el('span', 'tool-turn-toggle', '▶');
        toggleIcon.setAttribute('aria-hidden', 'true');
        header.appendChild(toggleIcon);
        header.appendChild(this._el('span', 'tool-turn-label', 'Using tools…'));
        header.appendChild(this._el('span', 'tool-turn-status'));

        const body = this._el('div', 'tool-turn-body');
        body.id = `tool-turn-body-${Date.now()}-${Math.floor(Math.random() * 1e6)}`;
        header.setAttribute('aria-controls', body.id);

        this._wireDisclosure(header, el, 'collapsed');

        el.appendChild(header);
        el.appendChild(body);
        this.elements.messagesContainer.insertBefore(el, this.state.currentAssistantMessage);

        this._toolTurn = { el, groups: 0, tools: 0, names: [], failed: false };
        return el;
    }

    /** Rewrite the strip's label from the running counts. */
    _updateToolTurnHeader() {
        if (!this._toolTurn) return;
        const { el, groups, tools, names, failed } = this._toolTurn;
        const label = el.querySelector('.tool-turn-label');
        const statusEl = el.querySelector('.tool-turn-status');
        if (label) {
            const unique = [...new Set(names)];
            // Name the tools while they still fit; past four the names stop
            // being a summary and the counts carry it.
            const detail = unique.length && unique.length <= 4 ? ` · ${unique.join(', ')}` : '';
            label.textContent =
                `${tools} tool${tools === 1 ? '' : 's'} · ` +
                `${groups} step${groups === 1 ? '' : 's'}${detail}`;
        }
        if (statusEl && this._toolTurnClosed) {
            statusEl.textContent = failed ? '✗' : '✓';
            statusEl.className = `tool-turn-status ${failed ? 'failure' : 'success'}`;
        }
    }

    /**
     * Close the per-turn wrapper. Called from the streaming `finally`, so it
     * runs on success, on error and on abort alike — a turn interrupted
     * mid-loop must not leave the next turn appending into this strip.
     */
    endToolTurn() {
        this._currentToolGroup = null;
        if (!this._toolTurn) return;
        this._toolTurnClosed = true;
        this._updateToolTurnHeader();
        this._toolTurnClosed = false;
        this._toolTurn = null;
    }

    /**
     * Fill one tool bubble: header + details, details ALWAYS built (v1.19.3).
     *
     * The old form emitted `.tool-details` only when `toolsVerbose` was on
     * while the ▶ chevron rendered unconditionally — so with verbose off,
     * clicking a bubble toggled `.expanded` and revealed nothing. The VSCode
     * webview never had that bug (`media/webview/main.js`): it always renders
     * the details and treats verbose as "start expanded". This matches it.
     *
     * A bubble with no payload at all gets no chevron and no keyboard focus,
     * because there is genuinely nothing behind it.
     */
    _fillToolBubble(msgEl, icon, name, payload) {
        const hasPayload = Boolean(payload);

        const header = this._el('div', hasPayload ? 'tool-header' : 'tool-header is-static');
        const iconEl = this._el('span', 'tool-icon', icon);
        iconEl.setAttribute('aria-hidden', 'true');
        header.appendChild(iconEl);
        header.appendChild(this._el('span', 'tool-name', name));
        msgEl.appendChild(header);

        if (!hasPayload) return;

        const chevron = this._el('span', 'tool-expand', '▶');
        chevron.setAttribute('aria-hidden', 'true');
        header.appendChild(chevron);

        const details = this._el('div', 'tool-details');
        details.id = `tool-details-${Date.now()}-${Math.floor(Math.random() * 1e6)}`;
        details.appendChild(this._el('pre', null, payload));
        msgEl.appendChild(details);

        header.setAttribute('role', 'button');
        header.setAttribute('tabindex', '0');
        header.setAttribute('aria-controls', details.id);
        header.setAttribute('aria-expanded', 'false');

        if (this.state.toolsVerbose) {
            // Verbose means "start expanded", not "render at all".
            msgEl.classList.add('expanded');
            header.setAttribute('aria-expanded', 'true');
        }
        this._wireDisclosure(header, msgEl, 'expanded');
    }

    showToolCall(data) {
        const msgEl = document.createElement('div');
        msgEl.className = 'message tool-message';

        const args = data.arguments === undefined || data.arguments === null
            ? ''
            : (typeof data.arguments === 'string' ? data.arguments : JSON.stringify(data.arguments, null, 2));
        this._fillToolBubble(msgEl, '🔧', data.tool || 'Unknown tool', args);

        // v1.16.0: Append inside tool group if active, otherwise insert before assistant message
        if (this._currentToolGroup) {
            this._currentToolGroup.querySelector('.tool-group-body').appendChild(msgEl);
        } else if (this.state.currentAssistantMessage) {
            this.elements.messagesContainer.insertBefore(msgEl, this.state.currentAssistantMessage);
        } else {
            this.elements.messagesContainer.appendChild(msgEl);
        }
        this.scrollToBottom();
    }

    showToolResult(data) {
        // display_file results are already handled inline (image in chat bubble or
        // file opened in RightPanelFrame) — no separate tool result bubble needed.
        if (data && data.tool === 'display_file') return;

        const msgEl = document.createElement('div');
        msgEl.className = 'message tool-message tool-result';

        let result = '';
        if (data.result !== undefined && data.result !== null) {
            result = typeof data.result === 'string' ? data.result : JSON.stringify(data.result, null, 2);
            if (result.length > 2000) result = `${result.slice(0, 2000)}\n...(truncated)`;
        }
        this._fillToolBubble(msgEl, '📋', data.tool || 'Result', result);

        // v1.16.0: Append inside tool group if active
        if (this._currentToolGroup) {
            this._currentToolGroup.querySelector('.tool-group-body').appendChild(msgEl);
        } else if (this.state.currentAssistantMessage) {
            this.elements.messagesContainer.insertBefore(msgEl, this.state.currentAssistantMessage);
        } else {
            this.elements.messagesContainer.appendChild(msgEl);
        }
        this.scrollToBottom();
    }

    showContextInjected(data) {
        const msgEl = document.createElement('div');
        msgEl.className = 'message context-message';
        msgEl.innerHTML = `
            <div class="context-badge">
                <span class="context-icon">📎</span>
                <span class="context-source">${escapeHtml(data.source || 'Context')}</span>
                ${data.language ? `<span class="context-lang">${data.language}</span>` : ''}
                ${data.size ? `<span class="context-size">${data.size} chars</span>` : ''}
                ${data.truncated ? '<span class="context-truncated">(truncated)</span>' : ''}
            </div>
        `;

        // Insert before current assistant message
        if (this.state.currentAssistantMessage) {
            this.elements.messagesContainer.insertBefore(msgEl, this.state.currentAssistantMessage);
        } else {
            this.elements.messagesContainer.appendChild(msgEl);
        }
        this.scrollToBottom();
    }

    // === Consent ===

    handleConsentRequest(data) {
        this.elements.consentModal.classList.remove('hidden');

        if (data.type === 'shell') {
            this.elements.consentTitle.textContent = 'Shell Command';
            this.elements.consentMessage.textContent = 'The AI wants to run the following command:';
            this.elements.consentDetails.textContent = data.command || '';

            this.setupConsentButtons((response) => {
                this.sendShellConsent(data.command, data.working_dir || '.', response);
            });
        } else {
            // File edit consent
            this.elements.consentTitle.textContent = 'File Edit';
            this.elements.consentMessage.textContent = `The AI wants to edit: ${data.file_path || 'unknown file'}`;

            let details = '';
            if (data.operation) details += `Operation: ${data.operation}\n`;
            if (data.preview) details += `\n${data.preview}`;
            this.elements.consentDetails.textContent = details;

            this.setupConsentButtons((response) => {
                this.sendFileConsent(data.file_path, response);
            });
        }
    }

    setupConsentButtons(callback) {
        const cleanup = () => {
            this.elements.consentModal.classList.add('hidden');
        };

        this.elements.consentYes.onclick = () => { callback('y'); cleanup(); };
        this.elements.consentNo.onclick = () => { callback('n'); cleanup(); };
        this.elements.consentAlways.onclick = () => { callback('always'); cleanup(); };
        this.elements.consentNever.onclick = () => { callback('never'); cleanup(); };
    }

    async sendFileConsent(filePath, response) {
        try {
            await this.apiClient.submitConsent(filePath, response);
        } catch (error) {
            this.showError(`Failed to send consent: ${error.message}`);
        }
    }

    async sendShellConsent(command, workingDir, response) {
        try {
            await this.apiClient.submitShellConsent(command, workingDir, response);
        } catch (error) {
            this.showError(`Failed to send consent: ${error.message}`);
        }
    }

    // === Autocomplete ===

    handleInputKeydown(e) {
        // Handle autocomplete navigation
        if (this.state.autocompleteVisible) {
            if (e.key === 'ArrowDown') {
                e.preventDefault();
                this.state.autocompleteIndex = Math.min(this.state.autocompleteIndex + 1, this.state.autocompleteItems.length - 1);
                this.renderAutocomplete();
                return;
            } else if (e.key === 'ArrowUp') {
                e.preventDefault();
                this.state.autocompleteIndex = Math.max(this.state.autocompleteIndex - 1, 0);
                this.renderAutocomplete();
                return;
            } else if (e.key === 'Tab' || e.key === 'Enter') {
                if (this.state.autocompleteItems.length > 0) {
                    e.preventDefault();
                    this.selectAutocompleteItem(this.state.autocompleteIndex);
                    return;
                }
            } else if (e.key === 'Escape') {
                this.hideAutocomplete();
                return;
            }
        }

        // Command history
        if (e.key === 'ArrowUp' && !this.state.autocompleteVisible) {
            if (this.elements.messageInput.selectionStart === 0) {
                e.preventDefault();
                if (this.state.historyIndex < this.state.commandHistory.length - 1) {
                    this.state.historyIndex++;
                    this.elements.messageInput.value = this.state.commandHistory[this.state.historyIndex];
                }
            }
        } else if (e.key === 'ArrowDown' && !this.state.autocompleteVisible) {
            if (this.elements.messageInput.selectionStart === this.elements.messageInput.value.length) {
                e.preventDefault();
                if (this.state.historyIndex > 0) {
                    this.state.historyIndex--;
                    this.elements.messageInput.value = this.state.commandHistory[this.state.historyIndex];
                } else if (this.state.historyIndex === 0) {
                    this.state.historyIndex = -1;
                    this.elements.messageInput.value = '';
                }
            }
        }

        // Send on Enter (but allow Shift+Enter for newlines)
        if (e.key === 'Enter' && !e.shiftKey && !this.state.autocompleteVisible) {
            e.preventDefault();
            this.sendMessage();
        }
    }

    handleInputChange() {
        const value = this.elements.messageInput.value;
        const cursorPos = this.elements.messageInput.selectionStart;
        const beforeCursor = value.slice(0, cursorPos);

        // ADR 0007 step 3a-sec: never send a buffer that carries a secret
        // to POST /complete. Only the VALUE is withheld — `/token se`
        // still completes to `set`, because sensitivity needs content
        // AFTER the flagged subcommand. There is no useful completion
        // for a bearer token anyway.
        if (this._isSensitiveInput(beforeCursor)) {
            this.hideAutocomplete();
            return;
        }

        // Delegate to server-side completion for slash commands and @file refs
        if (beforeCursor.startsWith('/') || /@[\w.\-/]*$/.test(beforeCursor)) {
            this._fetchAutocomplete(beforeCursor, cursorPos);
        } else {
            this.hideAutocomplete();
        }
    }

    /**
     * Does this composer text carry a secret? (ADR 0007 step 3a-sec.)
     *
     * One question, one answer-er: `CommandRoster.isSensitive`, which
     * derives it from the server-declared `sensitive` flag on the
     * command's subcommands. This wrapper exists only to fail closed if
     * the roster OBJECT is somehow absent — a slash command is then
     * assumed to carry one.
     */
    _isSensitiveInput(text) {
        const roster = this.commandRoster;
        if (roster && typeof roster.isSensitive === 'function') {
            return roster.isSensitive(text);
        }
        return typeof text === 'string' && text.trim().startsWith('/');
    }

    /**
     * Drop already-persisted secrets from the input history.
     *
     * `ppxai-history` in localStorage survives reloads, so a
     * `/token set <bearer>` typed BEFORE this fix is still sitting there,
     * recallable with ArrowUp. Runs once, right after the roster lands —
     * deliberately not before, because the fail-closed rule would then
     * classify every slash command as sensitive and wipe the lot.
     */
    _purgeSensitiveHistory() {
        if (!this.commandRoster || !this.commandRoster.isLoaded()) return;
        const kept = (this.state.commandHistory || [])
            .filter((entry) => !this.commandRoster.isSensitive(entry));
        if (kept.length === this.state.commandHistory.length) return;
        this.state.commandHistory = kept;
        this.state.historyIndex = -1;
        try {
            localStorage.setItem('ppxai-history', JSON.stringify(kept));
        } catch (_e) { /* private mode — the in-memory copy is clean anyway */ }
    }

    async _fetchAutocomplete(buffer, cursor) {
        const reqId = ++this._completeRequestId;
        try {
            const data = await this.apiClient.complete(buffer, cursor);
            if (reqId !== this._completeRequestId) return;
            if (!data.items || data.items.length === 0) {
                this.hideAutocomplete();
                return;
            }
            this.state.autocompleteItems = data.items.map(item => ({
                label: item.display,
                description: item.description || '',
                value: item.text,
                replaceStart: item.replace_start,
                kind: item.kind,
            }));
            this.state.autocompleteType = 'server';
            this.state.autocompleteIndex = 0;
            this.showAutocomplete();
        } catch (error) {
            if (reqId !== this._completeRequestId) return;
            console.warn('[PpxaiApp] autocomplete failed:', error);
            this.hideAutocomplete();
        }
    }

    showAutocomplete() {
        if (this.state.autocompleteItems.length === 0) {
            this.hideAutocomplete();
            return;
        }

        this.state.autocompleteVisible = true;
        this.renderAutocomplete();
        this.elements.autocompleteDropdown.classList.remove('hidden');
    }

    hideAutocomplete() {
        this.state.autocompleteVisible = false;
        this.elements.autocompleteDropdown.classList.add('hidden');
    }

    renderAutocomplete() {
        this.elements.autocompleteDropdown.innerHTML = this.state.autocompleteItems.map((item, i) => `
            <div class="autocomplete-item ${i === this.state.autocompleteIndex ? 'selected' : ''}"
                 data-index="${i}">
                <span class="autocomplete-label">${escapeHtml(item.label)}</span>
                <span class="autocomplete-desc">${escapeHtml(item.description)}</span>
            </div>
        `).join('');

        // Add click handlers
        this.elements.autocompleteDropdown.querySelectorAll('.autocomplete-item').forEach(el => {
            el.addEventListener('click', () => {
                this.selectAutocompleteItem(parseInt(el.dataset.index));
            });
        });
    }

    selectAutocompleteItem(index) {
        const item = this.state.autocompleteItems[index];
        if (!item) return;

        const input = this.elements.messageInput;
        const cursorPos = input.selectionStart;

        if (item.replaceStart !== undefined) {
            // Server-provided replace_start: negative offset from cursor
            const replaceFrom = cursorPos + item.replaceStart;
            // Dirs get no trailing space so the user can continue typing the path
            const insertText = item.value + (item.kind === 'dir' ? '' : ' ');
            input.value = input.value.slice(0, replaceFrom) + insertText + input.value.slice(cursorPos);
            const newPos = replaceFrom + insertText.length;
            input.selectionStart = input.selectionEnd = newPos;
            this.hideAutocomplete();
            input.focus();
            // Re-trigger completion so dir traversal feels seamless
            if (item.kind === 'dir') {
                input.dispatchEvent(new Event('input'));
            }
        } else {
            // Legacy fallback (should not be reached with server completion)
            if (this.state.autocompleteType === 'command') {
                input.value = item.value + ' ';
            } else {
                const beforeCursor = input.value.slice(0, cursorPos);
                const atPos = beforeCursor.lastIndexOf('@');
                input.value = beforeCursor.slice(0, atPos) + item.value + ' ' + input.value.slice(cursorPos);
            }
            this.hideAutocomplete();
            input.focus();
        }
    }

    // === Session Management ===

    /**
     * Clear the conversation — the BUTTON path.
     *
     * Routes through the command envelope (`POST /command/clear` →
     * `CommandFactory` → `handle_clear`), NOT the bespoke
     * `POST /sessions/clear` endpoint it used pre-v1.19.1. Per the
     * command-envelope pattern (docs/patterns/command-envelope.md, rule 1:
     * "never add a bespoke REST endpoint for command logic"), clearing a
     * session IS command logic — a button and a typed `/clear` must reach
     * the same handler and get the same envelope back.
     *
     * Why it matters beyond tidiness: the envelope carries `events[]`, and
     * `_dispatchToFactory` drains them through `handleStateSync`. That is
     * how server-side AppState changes (context_percentage, and anything
     * added later) reach this client. The old bespoke call discarded the
     * response body, so every pushed field had to be re-fetched by hand
     * here — a list that silently grew stale with each new field.
     *
     * `_dispatchToFactory` is used rather than `dispatch()` because the
     * latter echoes `> /clear` as a system message, which is right for a
     * typed command and noise for a button press.
     */
    async clearConversation() {
        try {
            await this.commandDispatcher._dispatchToFactory('clear', '');
            // v1.19.3: the wrapper and group point at DOM we are about to
            // discard; without this the next turn appends into a detached node
            // and its tools vanish from the transcript.
            this._toolTurn = null;
            this._currentToolGroup = null;
            this.elements.messagesContainer.innerHTML = `
                <div class="welcome-message">
                    <h2>Welcome to ppxai</h2>
                    <p>AI-powered chat with multiple providers</p>
                    <div class="quick-commands">
                        <button class="quick-cmd" data-cmd="/help">📖 Help</button>
                        <button class="quick-cmd" data-cmd="/tools enable">🛠 Enable Tools</button>
                        <button class="quick-cmd" data-cmd="/provider list">🔄 Providers</button>
                        <button class="quick-cmd" data-cmd="/model list">📋 Models</button>
                    </div>
                </div>
            `;
            // Re-prepend spacer (lost when innerHTML was replaced) and reset counter
            this._scrollSpacer.style.height = '0';
            this.elements.messagesContainer.prepend(this._scrollSpacer);
            this._domMessageCount = 0;
            // Pending (staged) files are CLIENT-side only — no server event
            // can reset them, so they're cleared by hand. Server-derived
            // state (context_attachments, context_percentage, ...) is NOT
            // touched here: the envelope's events[] drain above already
            // pushed it through handleStateSync, which owns those badges.
            this.pendingFiles = [];
            this._renderPendingBadges();
            // Quick command handlers use event delegation, no need to re-attach
            //
            // The handler's own ConfirmationResult ("Conversation history
            // cleared") was rendered by _dispatchToFactory and then wiped by
            // the innerHTML reset above — the welcome screen is the point of
            // the button. Re-show it here so both entry points report the
            // SAME message (typed /clear shows the handler's text; a
            // hand-written string here would drift from it).
            this.showSystemMessage('Conversation history cleared');
        } catch (error) {
            this.showError(`Failed to clear: ${error.message}`);
        }
    }

    async saveSession(name) {
        try {
            const data = await this.apiClient.post('/sessions/save', name ? { name } : {});
            this.showSystemMessage(`Session saved: ${data.name}`);
        } catch (error) {
            this.showError(`Failed to save session: ${error.message}`);
        }
    }

    async exportAnswer(filename) {
        try {
            const data = await this.apiClient.post('/export', filename ? { filename } : {});
            this.showSystemMessage(`Exported to: ${data.filepath}`);
        } catch (error) {
            this.showError(`Failed to export: ${error.message}`);
        }
    }

    async loadSession(name) {
        if (!name) {
            this.showError('Usage: /load <session_name>');
            await this.listSessions();
            return;
        }

        try {
            const data = await this.apiClient.loadSession(name.trim());
            this.showSystemMessage(`Session loaded: ${data.name}`);
            // Refresh model/provider status after loading
            await this.loadInitialState();
        } catch (error) {
            this.showError(`Failed to load session: ${error.message}`);
        }
    }

    async listSessions() {
        try {
            const data = await this.apiClient.getSessions();

            if (!data.sessions || data.sessions.length === 0) {
                this.showSystemMessage('No saved sessions found.');
                return;
            }

            let text = '**Saved Sessions:**\n\n';
            text += '| Session | Messages | Provider/Model | Created | Last Saved |\n';
            text += '|:--------|:--------:|:---------------|:--------|:-----------|\n';
            data.sessions.forEach(s => {
                const created = s.created_at ? s.created_at.slice(0, 16).replace('T', ' ') : 'unknown';
                const saved = s.saved_at ? s.saved_at.slice(0, 16).replace('T', ' ') : '-';
                text += `| \`${s.name}\` | ${s.message_count} | ${s.provider}/${s.model} | ${created} | ${saved} |\n`;
            });
            text += '\n*Use `/load <session_name>` to load a session*';

            this.addMessage('system', text);
        } catch (error) {
            this.showError(`Failed to list sessions: ${error.message}`);
        }
    }

    /**
     * Handle /edit command - open file in CodeMirror 6 editor (v1.14.1)
     * Syntax: /edit filepath[:line[:col]]
     * v1.16.2: Delegates to EditorController
     */
    async handleEditCommand(args) {
        // Route through RightPanelFrame (v1.16.2)
        // args format: "filepath" or "filepath:line:col"
        if (this.rightPanelFrame) {
            const parts  = (args || '').trim().split(':');
            const relPath = parts[0];
            const line    = parts.length > 1 ? parseInt(parts[1], 10) || 1 : 1;
            const col     = parts.length > 2 ? parseInt(parts[2], 10) || 1 : 1;
            this.rightPanelFrame.push(new CodeEditorView(relPath, this.state, { mode: 'edit', line, col }));
            this.elements.resizeHandle.classList.remove('hidden');
            return;
        }
        // Legacy no-op (editorController removed in v1.16.2)
    }

    // === /preview Command (v1.15.4, v1.17.1 --serve) ===

    openHtmlPreview(filepath, externalUrl = null, proxied = false) {
        // Route through RightPanelFrame (v1.16.2): push an inline iframe view
        if (this.rightPanelFrame) {
            const app = this;
            const served = !!externalUrl;
            const viewPath = htmlPreviewPath(filepath, proxied ? 'proxy' : served ? 'serve' : 'static');
            const iframeView = Object.assign(Object.create(BaseView.prototype), {
                getTitle()   { return filepath.split('/').pop() + (served ? ' ⚡' : ''); },
                getPath()    { return viewPath; },
                getIcon()    { return served ? '⚡' : '🌐'; },
                mount(container) {
                    this._container = container;
                    let src;
                    if (externalUrl) {
                        src = externalUrl;
                    } else {
                        // Strip the working_dir prefix when filepath is absolute
                        // under cwd, so the resulting URL does not contain a
                        // `//` between `/preview/` and the rest. Behind a
                        // proxy (e.g. K8s nginx ingress) `//` collapses to `/`
                        // and the server then resolves `workspace/x.html`
                        // relative to `/workspace/` → `/workspace/workspace/x.html`
                        // → 404. When filepath is outside working_dir we leave
                        // the leading slash so the server treats it as absolute
                        // (path-traversal guard allows files under $HOME).
                        // v1.19.2: normalise separators BEFORE comparing or
                        // splitting. On Windows the server returns a native
                        // path (`C:\\proj\\index.html`) while working_dir
                        // carries forward slashes, so the startsWith below
                        // never matched: the path stayed absolute, `split('/')`
                        // saw ONE segment, and the whole thing was
                        // percent-encoded backslashes and all
                        // (`C%3A%5Cproj%5Cindex.html`). The server answered 500
                        // and the split pane rendered an empty iframe while
                        // `/preview` itself reported success -- the command
                        // looked fine and only the view was broken.
                        let pathForUrl = String(filepath).replace(/\\/g, '/');
                        const wd = String(app.state?.workingDir || '').replace(/\\/g, '/');
                        if (wd && pathForUrl.startsWith(wd + '/')) {
                            pathForUrl = pathForUrl.slice(wd.length + 1);
                        }
                        const encodedPath = pathForUrl.split('/').map(encodeURIComponent).join('/');
                        src = `${this._serverUrl}/preview/${encodedPath}?session=${encodeURIComponent(this._sessionId)}`;
                    }
                    // Header bar with stop button (--serve and --proxy modes)
                    let header = '';
                    if (served || proxied) {
                        const label = proxied
                            ? `🔌 Proxying to localhost:${externalUrl.match(/:(\d+)/)?.[1] || '?'}`
                            : `⚡ Backend running on ${externalUrl}`;
                        const stopLabel = proxied ? '■ Disconnect' : '■ Stop';
                        header = `<div style="display:flex;align-items:center;justify-content:space-between;padding:2px 8px;background:var(--bg-secondary,#1e1e1e);border-bottom:1px solid var(--border-color,#333);font-size:12px;color:var(--text-dim,#888);">
                             <span>${label}</span>
                             <button onclick="this.closest('.rpf-served-preview').dispatchEvent(new CustomEvent('stop-backend'))"
                                     style="background:var(--bg-tertiary,#333);color:var(--text-color,#ccc);border:1px solid var(--border-color,#555);border-radius:3px;padding:1px 8px;cursor:pointer;font-size:11px;">
                               ${stopLabel}
                             </button>
                           </div>`;
                    }
                    container.innerHTML = `<div class="rpf-served-preview" style="display:flex;flex-direction:column;height:100%;">
                        ${header}
                        <iframe src="${src}" style="flex:1;width:100%;border:none;background:#fff;" class="rpf-html-iframe"></iframe>
                    </div>`;
                    // Wire stop button
                    if (served || proxied) {
                        container.querySelector('.rpf-served-preview').addEventListener('stop-backend', () => {
                            if (proxied) {
                                app.apiClient.stopPreviewProxy().catch(() => {});
                                app.showSystemMessage('Proxy disconnected.');
                            }
                            app.closeHtmlPreview();
                        });
                    }
                },
                unmount() {
                    if (proxied) {
                        app.apiClient.stopPreviewProxy().catch(() => {});
                    } else if (served) {
                        app.apiClient.stopPreviewServe().catch(() => {});
                    }
                    if (this._container) { this._container.innerHTML = ''; this._container = null; }
                },
                // Running /preview again on an open preview re-focuses it
                // (one view per path) and calls this: show the file as it is now.
                async reload() {
                    const frame = this._container?.querySelector('iframe.rpf-html-iframe');
                    if (frame) frame.src = frame.src;
                },
                focus()     {},
                onKeyDown() { return false; },
            });
            iframeView._serverUrl  = this.serverUrl;
            iframeView._sessionId  = this.sessionId;
            iframeView._container  = null;
            this.rightPanelFrame.push(iframeView);
            this.elements.resizeHandle.classList.remove('hidden');
            this.state.htmlPreviewActive  = true;
            this.state.htmlPreviewFilepath = filepath;
            this.state.htmlPreviewServed = served;
            this.state.htmlPreviewProxied = proxied;
            return;
        }
    }

    async openServedPreview(filepath, command, port) {
        this.showSystemMessage('Starting backend...', 'info');
        try {
            const result = await this.apiClient.startPreviewServe(filepath, command, port);
            this.showSystemMessage(`Backend running on ${result.url} (pid ${result.pid})`, 'info');
            this.openHtmlPreview(filepath, result.url);
        } catch (error) {
            this.showError(`Failed to start backend: ${error.message}`);
        }
    }

    async openProxiedPreview(filepath, port) {
        this.showSystemMessage(`Connecting to port ${port}...`, 'info');
        try {
            const result = await this.apiClient.startPreviewProxy(port);
            this.showSystemMessage(`Proxying to ${result.url}`, 'info');
            // Use the proxy URL through ppxai's server (same origin, works behind ingress)
            const proxyUrl = `${this.serverUrl}/preview/proxy/`;
            this.openHtmlPreview(filepath, proxyUrl, true);
        } catch (error) {
            this.showError(`Failed to connect: ${error.message}`);
        }
    }

    async stopServedPreview() {
        try {
            await this.apiClient.stopPreviewServe();
            this.showSystemMessage('Backend stopped.');
        } catch {}
        this.closeHtmlPreview();
    }

    closeHtmlPreview() {
        // Pop only a preview: the user may have moved to another view since.
        const top = this.rightPanelFrame?.activeView;
        if (this.state.htmlPreviewActive && top
            && String(top.getPath()).startsWith(HTML_PREVIEW_PATH_PREFIX)) {
            this.rightPanelFrame.pop();
        }
        if (this.state.htmlPreviewProxied) {
            this.apiClient.stopPreviewProxy().catch(() => {});
        }
        this.state.htmlPreviewActive  = false;
        this.state.htmlPreviewFilepath = null;
        this.state.htmlPreviewServed = false;
        this.state.htmlPreviewProxied = false;
    }

    /**
     * Trigger native browser download for a file (v1.18.7).
     *
     * Called by both the file-tree download icon (onFileDownload
     * callback in FileTreeComponent) and the BaseView toolbar
     * download button (via window.ppxai.onFileDownload). One
     * implementation, two entry points.
     *
     * Uses a hidden <a download> click rather than window.location
     * so that the URL's Content-Disposition: attachment header
     * fires the browser's download dialog without navigating away
     * from the app.
     *
     * @param {string} filepath  Working-dir-relative or absolute
     * @param {string} [cwdAnchor]  cwd at click time for drift detection
     */
    onFileDownload(filepath, cwdAnchor = null) {
        if (!this.apiClient?.downloadFileUrl) return;
        const url = this.apiClient.downloadFileUrl(filepath, cwdAnchor);
        const a = document.createElement('a');
        a.href = url;
        a.download = filepath.split('/').pop();
        a.style.display = 'none';
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
    }

    /**
     * Upload one or more files from the user's local PC into the
     * workspace (v1.18.7).
     *
     * The complement to multi-modal attach: attach stages files into
     * conversation context; upload writes them to disk under
     * working_dir/<destRelPath>/<file.name> so the agent can later
     * read_file / edit_file / list_directory against them like any
     * other workspace content.
     *
     * Closes the design gap that surfaced once coder.internal went
     * live — pods spawn with empty /workspace and not every user is
     * comfortable cloning a repo from the terminal. The same UI ships
     * to ppxai-desktop too (where filesystem access is direct, so the
     * affordance is convenient but not strictly necessary).
     *
     * Conflict policy: ask the user on the first conflict; if they
     * confirm overwrite, apply it to the rest of the batch silently
     * (so a 30-file upload doesn't ask 30 times). Server returns 409
     * without overwrite=true.
     *
     * @param {string} destRelPath  Destination dir relative to working_dir,
     *                              empty string = working_dir root
     * @param {File[]} fileList     Browser File objects from drop or picker
     * @param {string} [cwdAnchor]  cwd at click time for 409 drift detection
     */
    async onFileUpload(destRelPath, fileList, cwdAnchor = null) {
        if (!fileList || fileList.length === 0) return;
        if (!this.apiClient?.uploadFile) {
            this.showError('Upload not supported by this server build');
            return;
        }

        const destLabel = destRelPath || './';
        let overwriteAll = false;
        let uploaded = 0;
        let skipped = 0;
        const errors = [];

        for (const file of fileList) {
            try {
                let resp;
                try {
                    resp = await this.apiClient.uploadFile(
                        destRelPath, file, /*overwrite*/ overwriteAll, cwdAnchor
                    );
                } catch (e) {
                    if (e?.status === 409) {
                        // Ask once per batch.
                        const ok = window.confirm(
                            `"${file.name}" already exists in ${destLabel}.\n\n` +
                            `Overwrite it (and any other conflicts in this batch)?`
                        );
                        if (!ok) { skipped += 1; continue; }
                        overwriteAll = true;
                        resp = await this.apiClient.uploadFile(
                            destRelPath, file, /*overwrite*/ true, cwdAnchor
                        );
                    } else if (e?.status === 413) {
                        errors.push(`${file.name}: too large (>100 MB)`);
                        continue;
                    } else {
                        errors.push(`${file.name}: ${e?.message || 'upload failed'}`);
                        continue;
                    }
                }
                uploaded += 1;
            } catch (e) {
                errors.push(`${file.name}: ${e?.message || 'upload failed'}`);
            }
        }

        // Refresh the tree so the user sees what they just uploaded.
        // (Also refreshes if everything failed — better than leaving a
        // confused stale view.)
        if (this._fileTree) { this._fileTree.refresh(); }

        const summary = [];
        if (uploaded) summary.push(`Uploaded ${uploaded} file(s) to ${destLabel}`);
        if (skipped) summary.push(`Skipped ${skipped} (conflict, kept existing)`);
        if (errors.length) summary.push(`Errors: ${errors.join('; ')}`);
        const msg = summary.join(' • ');
        if (errors.length) this.showError(msg);
        else if (msg) this.showSystemMessage(msg);
    }

    /**
     * Display file from display_file event (v1.15.2)
     * Called when AI uses the display_file tool
     */
    async displayFileFromEvent(filepath, cwdAnchor = null) {
        // cwdAnchor (v1.18.1 Phase D): the working_dir the relpath
        // was anchored against when the click happened. Threaded
        // through to each view's readFile call so the server can
        // 409 if engine cwd has drifted since.
        if (!this.rightPanelFrame) return;
        const ext = filepath.split('.').pop().toLowerCase();
        const imageExts = new Set(['png','jpg','jpeg','gif','svg','webp','bmp','ico','tiff']);
        // v1.18.7: csv now routed to OfficeFileView for the richer
        // SheetJS-based experience (sheet tabs, sortable/filterable
        // table). DataFileView still handles tsv/tab and the
        // structured-data formats (json/yaml/toml/hcl/tf/tfvars).
        const dataExts  = new Set(['json','yaml','yml','toml','hcl','tf','tfvars','tsv','tab']);
        const mdExts    = new Set(['md','markdown']);
        const opts = { cwdAnchor };
        let view;
        if (imageExts.has(ext)) {
            view = new ImageFileView(filepath, this.state, opts);
        } else if (ext === 'pdf') {
            view = new PdfFileView(filepath, this.state, opts);
        } else if (mdExts.has(ext)) {
            view = new MarkdownFileView(filepath, this.state, opts);
        } else if (OfficeFileView.canRender(filepath)) {
            // v1.18.7: pptx/ppt/docx/doc/xlsx/xls/csv via OfficeFileView.
            // Closes the file-tree office-preview regression (pre-v1.18.7
            // these extensions fell through to CodeEditorView, which got
            // "Cannot read binary file" 400 from /files/read).
            // v1.18.8 (item 25): the `typeof OfficeFileView !== 'undefined'`
            // guard was removed — a missing OfficeFileView script is a deploy
            // error that should surface loudly, not silently downgrade office
            // files to CodeEditorView (which renders base64 as text).
            view = new OfficeFileView(filepath, this.state, opts);
        } else if (dataExts.has(ext)) {
            view = new DataFileView(filepath, this.state, opts);
        } else {
            view = new CodeEditorView(filepath, this.state, { mode: 'view', cwdAnchor });
        }
        this.rightPanelFrame.push(view);
        this.elements.resizeHandle.classList.remove('hidden');
    }

    showPreviewPanel(filename, _content, _size, _lines) {
        // Route through RightPanelFrame (v1.16.2); view fetches its own data
        if (this.rightPanelFrame) {
            this.displayFileFromEvent(filename);
        }
    }

    /**
     * Show lightbox zoom overlay for inline chat images (v1.16.2).
     * Click overlay or press Escape to close.
     */
    _showImageOverlay(src, title) {
        const overlay = document.createElement('div');
        overlay.className = 'image-overlay';
        overlay.innerHTML = `
            <div class="image-overlay-title">${title}</div>
            <img src="${src}" alt="${title}" />
        `;
        const close = () => overlay.remove();
        overlay.addEventListener('click', close);
        const onKey = (e) => { if (e.key === 'Escape') { close(); document.removeEventListener('keydown', onKey); } };
        document.addEventListener('keydown', onKey);
        document.body.appendChild(overlay);
    }

    /**
     * Show image preview (v1.13.10)
     */
    showImagePreview(filename, _base64Content, _mimeType, _size) {
        // Route through RightPanelFrame (v1.16.2)
        if (this.rightPanelFrame) {
            this.rightPanelFrame.push(new ImageFileView(filename, this.state));
            this.elements.resizeHandle.classList.remove('hidden');
        }
    }

    /**
     * Show PDF preview (v1.13.10)
     */
    showPdfPreview(filename, _base64Content, _size) {
        // Route through RightPanelFrame (v1.16.2)
        if (this.rightPanelFrame) {
            this.rightPanelFrame.push(new PdfFileView(filename, this.state));
            this.elements.resizeHandle.classList.remove('hidden');
            return;
        }
        // Legacy fallback — no-op (previewPanel removed in v1.16.2)
    }

    // (renderPreviewContent, renderDataViewer, renderMarkdownPreview, renderCodePreview,
    //  togglePreviewViewMode, updateViewToggleUI, parseCSV, parseCSVLine,
    //  detectCSVDelimiter, parseStructuredData, buildTreeNode removed in v1.16.2 Phase 5 —
    //  all functionality moved to DataFileView / MarkdownFileView / CodeEditorView)

    hidePreviewPanel() {
        // Route through RightPanelFrame (v1.16.2)
        if (this.rightPanelFrame) {
            this.rightPanelFrame.hideFrame();
            this.elements.resizeHandle.classList.add('hidden');
            return;
        }
        // Legacy fallback — no-op (previewPanel removed in v1.16.2)
    }

    // === RightPanelFrame Stack Persistence (v1.16.2 Phase 4) ================

    /**
     * Persist the current open-file stack to sessionStorage.
     * Only runs when rpfPersist is true (opt-in, off by default).
     * Dirty views are skipped — they cannot be restored with their unsaved content.
     */
    _saveRpfStack() {
        if (!this.state.rpfPersist || !this.rightPanelFrame) return;
        const entries = [];
        for (const view of this.rightPanelFrame._stack) {
            const path = view.getPath();
            if (!path) continue;
            if (isSyntheticViewPath(path)) continue;  // previews, runs, attachments: not files
            if (view instanceof SshLauncherView) continue;  // not a file; reopened by its button
            if (view.isDirty()) continue;  // skip views with unsaved changes
            let viewType = 'code';
            if (view instanceof MarkdownFileView) viewType = 'markdown';
            else if (view instanceof DataFileView)  viewType = 'data';
            else if (view instanceof ImageFileView) viewType = 'image';
            else if (view instanceof PdfFileView)   viewType = 'pdf';
            else if (view instanceof OfficeFileView) viewType = 'office';  // item 25: round-trip office views
            entries.push({ path, viewType });
        }
        try {
            sessionStorage.setItem(`ppxai-rpf-stack-${this.sessionId}`, JSON.stringify(entries));
        } catch {}
    }

    /**
     * Restore the view stack from a previous session.
     * Only runs when rpfPersist is true. Views are pushed in bottom-first order
     * so the last push (previously active view) ends up on top.
     */
    _restoreRpfStack() {
        if (!this.state.rpfPersist || !this.rightPanelFrame) return;
        let entries;
        try {
            const raw = sessionStorage.getItem(`ppxai-rpf-stack-${this.sessionId}`);
            if (!raw) return;
            entries = JSON.parse(raw);
        } catch { return; }
        if (!Array.isArray(entries) || entries.length === 0) return;

        for (const entry of entries) {
            if (!entry.path) continue;
            let view;
            switch (entry.viewType) {
                case 'markdown': view = new MarkdownFileView(entry.path, this.state); break;
                case 'data':     view = new DataFileView(entry.path, this.state);     break;
                case 'image':    view = new ImageFileView(entry.path, this.state);    break;
                case 'pdf':      view = new PdfFileView(entry.path, this.state);      break;
                case 'office':   view = new OfficeFileView(entry.path, this.state);   break;  // item 25: was restored as CodeEditorView → base64-as-text
                default:         view = new CodeEditorView(entry.path, this.state, { mode: 'view' }); break;
            }
            this.rightPanelFrame.push(view);
        }
        if (this.rightPanelFrame.stackSize > 0) {
            this.elements.resizeHandle.classList.remove('hidden');
        }
    }

    // === SSH Launcher (ADR 0013 phase 5) ===

    /**
     * On a page the hub proxies (/h/<host>/<id>/), name the remote in the
     * header and the tab title. On the local page, show the SSH button only
     * when this server is a hub: GET /hub/hosts answers 200 only when
     * `remote.hosts` is configured (otherwise it is an unknown path). A
     * coder page (/s/<slug>) never asks. `#ssh` (where Leave on a remote
     * page lands) opens the launcher.
     */
    async _initRemoteHub() {
        const hub = hubLocation(window.location.pathname);
        if (hub) {
            document.title = `ppxai — ${hub.host}`;
            const badge = this.elements.hostBadge;
            if (badge) {
                badge.textContent = `🖥 ${hub.host} · ${hub.serverId.slice(0, 8)}`;
                badge.title = `Remote ppxai server ${hub.serverId} on ${hub.host}, through the local hub`;
                badge.classList.remove('hidden');
            }
            return;
        }
        if (servedPathPrefix(window.location.pathname) || !this.elements.sshBtn) return;
        let isHub = false;
        try {
            const resp = await fetch(`${window.location.origin}/hub/hosts`);
            // 401 hub_auth_required: the hub is ON but locked (no cookie yet).
            // Only a 404 means "no hub"; the launcher pane explains the lock.
            isHub = resp.ok || resp.status === 401;
        } catch (_) { /* no hub */ }
        if (!isHub) return;
        this.elements.sshBtn.innerHTML = `${sshLauncherIconHtml(16)} SSH`;
        this.elements.sshBtn.classList.remove('hidden');
        if (window.location.hash === '#ssh') {
            history.replaceState(null, '', window.location.pathname + window.location.search);
            this.openSshLauncher();
        }
    }

    openSshLauncher() {
        if (!this.rightPanelFrame) return;
        // One launcher, whatever rpfDedup says: push() promotes an existing
        // view with the same path only when dedup is on.
        const at = this.rightPanelFrame._stack.findIndex(v => v instanceof SshLauncherView);
        if (at >= 0) this.rightPanelFrame.activateByIndex(at);
        else this.rightPanelFrame.push(new SshLauncherView(this.state));
        this.elements.resizeHandle.classList.remove('hidden');
    }

    // === File Sidebar (v1.16.2) ===

    toggleFileSidebar() {
        const sidebar = this.elements.fileSidebar;
        const btn = this.elements.sidebarToggleBtn;
        const handle = this.elements.sidebarResizeHandle;

        const isHidden = sidebar.classList.contains('hidden');
        if (isHidden) {
            sidebar.classList.remove('hidden');
            handle.classList.remove('hidden');
            btn.classList.add('active');
            // Lazy-init FileTreeComponent on first open
            if (!this._fileTree) {
                this._fileTree = new FileTreeComponent(sidebar, {
                    serverUrl: this.serverUrl,
                    getHeaders: () => this.getSessionHeaders(),
                    onFileClick: (relPath, cwdAnchor) =>
                        this.displayFileFromEvent(relPath, cwdAnchor),
                    onFileEdit:  (relPath, cwdAnchor) => {
                        if (this.rightPanelFrame) {
                            this.rightPanelFrame.push(new CodeEditorView(
                                relPath, this.state,
                                { mode: 'edit', cwdAnchor }
                            ));
                            this.elements.resizeHandle.classList.remove('hidden');
                        }
                    },
                    onFileInject: (relPath) => this._injectFileRef(relPath),
                    onFileDownload: (relPath, cwdAnchor) => this.onFileDownload(relPath, cwdAnchor),
                    onFileUpload: (destRelPath, files, cwdAnchor) =>
                        this.onFileUpload(destRelPath, files, cwdAnchor),
                    onDirCd: (path) => this.commandDispatcher.dispatch(`/cd ${path}`),
                });
            } else {
                this._fileTree.refresh();
            }
        } else {
            sidebar.classList.add('hidden');
            handle.classList.add('hidden');
            btn.classList.remove('active');
        }
    }

    _injectFileRef(relPath) {
        const input = this.elements.messageInput;
        const ref = `@file:${relPath} `;
        const pos = input.selectionStart || input.value.length;
        input.value = input.value.slice(0, pos) + ref + input.value.slice(pos);
        input.selectionStart = input.selectionEnd = pos + ref.length;
        input.focus();
        // Trigger autocomplete/resize handlers
        input.dispatchEvent(new Event('input'));
    }

    /**
     * Initialize drag-to-resize for sidebar panel
     */
    initSidebarResizeHandle() {
        const handle = this.elements.sidebarResizeHandle;
        const panel = this.elements.fileSidebar;
        if (!handle || !panel) return;

        let isDragging = false;
        let startX = 0;
        let startWidth = 0;

        handle.addEventListener('mousedown', (e) => {
            isDragging = true;
            startX = e.clientX;
            startWidth = panel.offsetWidth;
            handle.classList.add('dragging');
            document.body.style.cursor = 'col-resize';
            document.body.style.userSelect = 'none';
            e.preventDefault();
        });

        document.addEventListener('mousemove', (e) => {
            if (!isDragging) return;
            const deltaX = e.clientX - startX;  // Moving right increases width
            let newWidth = startWidth + deltaX;
            newWidth = Math.max(140, Math.min(400, newWidth));
            panel.style.width = newWidth + 'px';
        });

        document.addEventListener('mouseup', () => {
            if (isDragging) {
                isDragging = false;
                handle.classList.remove('dragging');
                document.body.style.cursor = '';
                document.body.style.userSelect = '';
            }
        });
    }

    /**
     * Initialize drag-to-resize for preview panel
     */
    initResizeHandle() {
        const handle = this.elements.resizeHandle;
        const panel = this.elements.rpfFrame;
        if (!handle || !panel) return;
        const container = panel.parentElement;  // .main-content

        let isDragging = false;
        let startX = 0;
        let startWidth = 0;

        handle.addEventListener('mousedown', (e) => {
            isDragging = true;
            startX = e.clientX;
            startWidth = panel.offsetWidth;
            handle.classList.add('dragging');
            document.body.style.cursor = 'col-resize';
            document.body.style.userSelect = 'none';
            e.preventDefault();
        });

        document.addEventListener('mousemove', (e) => {
            if (!isDragging) return;

            const containerWidth = container.offsetWidth;
            const deltaX = startX - e.clientX;  // Moving left increases panel width
            let newWidth = startWidth + deltaX;

            // Enforce min/max constraints (200px to 80% of container)
            const minWidth = 200;
            const maxWidth = containerWidth * 0.8;
            newWidth = Math.max(minWidth, Math.min(maxWidth, newWidth));

            panel.style.flex = `0 0 ${newWidth}px`;
        });

        document.addEventListener('mouseup', () => {
            if (isDragging) {
                isDragging = false;
                handle.classList.remove('dragging');
                document.body.style.cursor = '';
                document.body.style.userSelect = '';
            }
        });
    }

    // === Verbose Tools ===

    async toggleVerboseTools() {
        try {
            const newState = !this.state.toolsVerbose;
            await this.apiClient.setToolConfig('verbose', newState ? 'on' : 'off');
            this.state.toolsVerbose = newState;
            this.updateVerboseIndicator();
            this.showSystemMessage(`Verbose tool output ${newState ? 'enabled' : 'disabled'}`);
        } catch (error) {
            this.showError(`Failed to toggle verbose tools: ${error.message}`);
        }
    }

    updateVerboseIndicator() {
        this.elements.verboseIndicator.className = `menu-indicator ${this.state.toolsVerbose ? 'active' : ''}`;
    }

    // === Debug Log ===

    async toggleDebugLog() {
        try {
            const newState = !this.state.debugLog;
            const data = await this.apiClient.setDebugLog(newState);
            this.state.debugLog = data.enabled;
            this.updateDebugIndicator();
            this.showSystemMessage(`Debug logging ${data.enabled ? 'enabled' : 'disabled'}${data.log_file ? `: ${data.log_file}` : ''}`);
        } catch (error) {
            this.showError(`Failed to toggle debug log: ${error.message}`);
        }
    }

    updateDebugIndicator() {
        this.elements.debugIndicator.className = `menu-indicator ${this.state.debugLog ? 'active' : ''}`;
    }

    /**
     * Load and display bootstrap hints status.
     * Shows a badge when AGENTS.md is loaded with active hints for the
     * current provider/model — important for coder deployments where
     * hints control tool-calling behavior.
     */
    async loadHintsStatus() {
        try {
            const hints = await this.apiClient.getContextHints();
            const badge = this.elements.hintsBadge;
            const status = this.elements.hintsStatus;
            if (!badge || !status) return;

            if (!hints.loaded) {
                badge.classList.add('hidden');
                badge.title = 'No bootstrap hints loaded';
                return;
            }

            const provCount = (hints.provider_hints || []).length;
            const modelCount = (hints.model_hints || []).length;
            const total = provCount + modelCount;

            if (total > 0) {
                status.textContent = `Hints: ${total}`;
                badge.title = `${provCount} provider + ${modelCount} model hints active\nSource: ${hints.source || 'AGENTS.md'}\nClick /context hints for details`;
                badge.classList.remove('hidden');
                badge.classList.add('enabled');
            } else {
                status.textContent = 'Hints: 0';
                badge.title = `Bootstrap loaded from ${hints.source || 'AGENTS.md'} but no hints match current provider/model`;
                badge.classList.remove('hidden', 'enabled');
            }
        } catch (e) {
            // Hints are informational — don't block on failure
            console.debug('Failed to load hints status:', e);
        }
    }

    // === Usage ===

    /**
     * Update the usage badge + AppState usage fields.
     *
     * The badge is a CUMULATIVE session total, so it reads from GET /usage
     * (the authoritative running total the server accumulates across turns).
     * `usageData` may be passed to render a pre-fetched snapshot without the
     * round-trip, but it MUST be cumulative — passing a per-turn delta makes
     * the "Session" badge shrink/fluctuate.
     */
    async updateUsage(usageData = null) {
        try {
            const data = usageData || await this.apiClient.getUsage();

            const prompt = data.prompt_tokens || 0;
            const completion = data.completion_tokens || 0;
            const cost = data.estimated_cost || 0;
            const cacheRead = data.cache_read_input_tokens || 0;
            const cacheWrite = data.cache_creation_input_tokens || 0;

            this.state.promptTokens = prompt;
            this.state.completionTokens = completion;
            this.state.totalTokens = data.total_tokens || (prompt + cacheRead + cacheWrite + completion);
            this.state.estimatedCost = cost;

            // Format badge — shared helper keeps the string identical
            // to the Rich TUI and VSCode extension (v1.18.0 Phase 4).
            this.elements.usageBadge.textContent = SharedFormatters.formatUsageBadge(prompt, completion, cost, cacheRead, cacheWrite);
            this.elements.usageBadge.title = `Prompt: ${prompt}, Cache read: ${cacheRead}, Cache write: ${cacheWrite}, Completion: ${completion}, Cost: $${cost.toFixed(4)}`;
        } catch {}
    }

    // === Context Info (v1.13.9) ===

    async updateContextInfo() {
        try {
            const data = await this.apiClient.getContextInfo();

            const percent = data.usage_percent || 0;
            const tokens = data.estimated_tokens || 0;
            const limit = data.context_limit || 128000;
            const injectedCount = (data.injected_contexts || []).length;

            // Format the display
            const formatTokens = (n) => n >= 1000 ? `${(n/1000).toFixed(0)}K` : n;
            this.elements.contextUsage.textContent = `${percent.toFixed(0)}% (${formatTokens(tokens)}/${formatTokens(limit)})`;

            // Update badge state based on usage percentage
            this.elements.contextBadge.classList.remove('warning', 'critical');
            if (percent >= 100) {
                this.elements.contextBadge.classList.add('critical');
            } else if (percent >= 80) {
                this.elements.contextBadge.classList.add('warning');
            }

            // Update tooltip with details
            let tooltip = `Context: ${percent.toFixed(1)}%\n${formatTokens(tokens)} / ${formatTokens(limit)} tokens`;
            if (injectedCount > 0) {
                tooltip += `\n${injectedCount} injected file(s) - Click to clear`;
            }
            this.elements.contextBadge.title = tooltip;
        } catch {}
    }

    async clearContextInjections() {
        try {
            const data = await this.apiClient.clearContextInjections();

            if (data.removed_count > 0) {
                this.showSystemMessage(`Cleared ${data.removed_count} injected context(s) from conversation.`);
            } else {
                this.showSystemMessage('No injected contexts to clear.');
            }

            // Update the badge
            await this.updateContextInfo();
        } catch (error) {
            console.error('Failed to clear context:', error);
        }
    }

    // === Theme ===

    applyTheme() {
        if (this.state.theme === 'system') {
            const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
            document.body.dataset.theme = prefersDark ? 'dark' : 'light';
        } else {
            document.body.dataset.theme = this.state.theme;
        }

        this.elements.themeBtn.textContent = this.state.theme === 'dark' ? '🌙' : '☀️';
        this.elements.themeSetting.value = this.state.theme;
    }

    cycleTheme() {
        const themes = ['dark', 'light'];
        const currentIndex = themes.indexOf(this.state.theme);
        this.state.theme = themes[(currentIndex + 1) % themes.length];
        this.applyTheme();
        localStorage.setItem('ppxai-theme', this.state.theme);
    }

    // === Settings ===

    showSettings() {
        this.elements.serverUrlSetting.value = this.serverUrl;
        this.elements.themeSetting.value = this.state.theme;
        this.elements.settingsModal.classList.remove('hidden');
    }

    hideSettings() {
        this.elements.settingsModal.classList.add('hidden');
    }

    // === Utilities ===

    // Flatten multimodal Message.content (string | array of content blocks)
    // to a plain text string for display. Image / file parts are replaced
    // with [Image: name] / [File: name] placeholders so the user sees
    // *something* for attached media. Mirrors Message.text_content() in the
    // Python engine.
    normalizeContent(content) {
        if (typeof content === 'string') return content;
        if (!Array.isArray(content)) return content == null ? '' : String(content);
        const parts = [];
        for (const block of content) {
            if (!block || typeof block !== 'object') continue;
            const btype = block.type;
            if (btype === 'text') {
                parts.push(block.text || '');
            } else if (btype === 'image_url') {
                const name = block.name || 'image';
                parts.push(`[Image: ${name}]`);
            } else if (btype === 'input_file' || btype === 'file') {
                const name = block.name || block.filename || 'file';
                parts.push(`[File: ${name}]`);
            } else if (btype === 'uploaded_file') {
                // R5 (v1.17.6): first-class uploaded_file content block
                // (PDFs, Office docs, large CSVs). The engine flattens it
                // to the legacy text marker before sending to the LLM,
                // but for UI display we render a compact badge.
                const name = block.name || 'file';
                const media = block.media_type || '';
                parts.push(media ? `[Attached: ${name} (${media})]` : `[Attached: ${name}]`);
            } else {
                parts.push(`[${btype || 'part'}]`);
            }
        }
        return parts.join('\n');
    }

    renderMarkdown(text) {
        if (typeof marked !== 'undefined') {
            try {
                return marked.parse(text);
            } catch (e) {
                return escapeHtml(text);
            }
        }
        return escapeHtml(text);
    }

    /**
     * Get headers with session ID for API requests (v1.14.0)
     */
    getSessionHeaders(includeContentType = false) {
        const headers = {
            'X-Session-Id': this.sessionId
        };
        if (includeContentType) {
            headers['Content-Type'] = 'application/json';
        }
        return headers;
    }

    scrollToBottom() {
        if (this._scrollRafPending) return;
        this._scrollRafPending = true;
        requestAnimationFrame(() => {
            this.elements.messagesContainer.scrollTop = this.elements.messagesContainer.scrollHeight;
            this._scrollRafPending = false;
        });
    }
}

// Event kinds `processSseEvent` handles outside a chat stream: each has a
// `handleStreamEvent` case that needs no streaming bubble.
PpxaiApp.OUT_OF_STREAM_EVENTS = new Set([
    'status', 'error', 'warning', 'working_dir_changed', 'state_sync',
]);

// ── RightPanelFrame helpers ───────────────────────────────────────────────────

/**
 * HTML-escape helper used in rpf dropdown template literals.
 * @param {*} str
 * @returns {string}
 */
function _rpfEsc(str) {
    return String(str ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

// Initialize app when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    window.ppxai = new PpxaiApp();
});
