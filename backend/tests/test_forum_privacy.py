"""Architectural privacy gate: forum data has only the forum HTTP consumer."""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FORUM_FILES = {"backend.routes.forum", "backend.forum_schemas"}
FORUM_SYMBOLS = {"ForumTopic", "ForumPost", "ForumRead", "ForumModerationLog", "ForumMute",
                 "forum_topics", "forum_posts", "forum_reads", "forum_moderation_log", "forum_mutes"}
# TF7 (#154): the one named metadata reader for class-path forum steps. It may
# name only these columns, never a whole forum row, and only path_step_types
# imports it. Titles, bodies, display names and moderation reasons stay out.
METADATA_READER = Path("forum_completion.py")
METADATA_COLUMNS = {
    "ForumTopic": {"id", "group_id", "status", "hidden_at", "locked"},
    "ForumPost": {"id", "topic_id", "author_username", "status", "hidden_at", "deleted_at", "created_at"},
    "ForumMute": {"id", "group_id", "username", "lifted_at", "until"},
}


def module_path(name):
    path = ROOT.parent.joinpath(*name.split('.')).with_suffix('.py')
    return path if path.is_file() else None


def forum_write_seam_only(source):
    """Every forum import is `from .routes.forum import create_path_topic`, alone."""
    forum = [node for node in ast.walk(ast.parse(source)) if isinstance(node, ast.ImportFrom)
             and node.module in {"routes.forum", "backend.routes.forum"}]
    return bool(forum) and all([alias.name for alias in node.names] == ["create_path_topic"] for node in forum)


def imports(name, source, *, nested=False):
    tree = ast.parse(source)
    nodes = ast.walk(tree) if nested else tree.body
    result = set()
    package = name.split('.')[:-1]
    for node in nodes:
        if isinstance(node, ast.Import):
            result.update(alias.name for alias in node.names if alias.name.startswith('backend.'))
        elif isinstance(node, ast.ImportFrom):
            base = '.'.join(package[:len(package) - node.level + 1]) if node.level else ''
            target = '.'.join(part for part in (base, node.module) if part)
            candidates = [target] + [f'{target}.{alias.name}' for alias in node.names]
            result.update(candidate for candidate in candidates if module_path(candidate))
    return result


def test_forum_import_graph_has_no_ai_rag_context_or_export_path():
    seen = set()
    pending = list(FORUM_FILES)
    while pending:
        name = pending.pop()
        if name in seen:
            continue
        seen.add(name)
        # Shared infrastructure exposes unrelated functions with lazy imports.
        # Only its module initialization runs on the forum route; forum-owned
        # modules are checked at every depth, including future lazy imports.
        source = module_path(name).read_text()
        if name in FORUM_FILES:
            for node in ast.walk(ast.parse(source)):
                if isinstance(node, ast.Import):
                    external = [alias.name for alias in node.names]
                elif isinstance(node, ast.ImportFrom) and not node.level:
                    external = [node.module or '']
                else:
                    external = []
                assert all(item.split('.')[0] not in {
                    'openai', 'anthropic', 'google', 'mistralai', 'ollama', 'httpx',
                    'requests', 'urllib', 'aiohttp', 'socket', 'subprocess', 'importlib',
                } for item in external), f'Forum provider/network dependency in {name}'
                if isinstance(node, ast.Name):
                    assert node.id not in {'__import__', 'get_personal_ai_db'}
        pending.extend(imports(name, source, nested=name in FORUM_FILES) - seen)
    assert seen == {
        "backend.routes.forum",
        "backend.forum_schemas",
        "backend.auth",
        "backend.database",
        "backend.db_compat",  # SQL-only helpers: no provider, content or export dependency.
        "backend.models",
        "backend.group_visibility",
        "backend.class_tools",
        "backend.class_access",
        # Tutor read-only shares: the request method lives in a contextvar.
        # Pure stdlib, no provider, network, RAG or export dependency.
        "backend.request_context",
        # P11: models.py imports the encrypted column types. Local AES-GCM and key handling only:
        # no provider, network, RAG or export dependency.
        "backend.privacy.encrypted_types",
        "backend.privacy.field_crypto",
        "backend.privacy.keys",
        "backend.privacy.crypto",
        "backend.privacy.errors",
        "backend.privacy.types",
    }
    route = ast.parse(module_path("backend.routes.forum").read_text())
    db_references = {node.attr for node in ast.walk(route) if isinstance(node, ast.Attribute)
                     and isinstance(node.value, ast.Name) and node.value.id == 'database'}
    assert db_references == {'get_db'}, "Forum must never use the personal AI database dependency"


def test_no_non_forum_consumer_can_read_forum_models_or_tables():
    violations = []
    # Product decision 2026-10-24 (#890): the student's own published contributions
    # may enter teacher-requested whole-journey noticing, through this one scoped reader.
    # Decision C (2026-12-09): the student's own unread topics feed the «Riprendi il
    # filo» UI cards through this one reader; `_resume_prompt` keeps them out of the
    # AI prompt. It is the only other module allowed to touch forum metadata.
    allowed = {"models.py", "forum_schemas.py", "routes/forum.py", "noticing_sources.py",
               "resume.py"}
    for path in ROOT.rglob('*.py'):
        relative = path.relative_to(ROOT)
        if relative.parts[0] in {'tests', '.venv'} or str(relative) in allowed:
            continue
        tree = ast.parse(path.read_text())
        # Class settings may append metadata-only option changes to the log.
        # Permit only this constructor, never log queries or content consumers.
        metadata_log_constructors = {
            id(node.func) for node in ast.walk(tree) if relative == Path('routes/groups.py')
            and isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
            and isinstance(node.func.value, ast.Name) and node.func.value.id == 'models'
            and node.func.attr == 'ForumModerationLog'
            and not node.args and {kw.arg for kw in node.keywords} == {
                'group_id', 'actor_username', 'action', 'target_kind', 'reason'}
            and any(kw.arg == 'action' and isinstance(kw.value, ast.Constant)
                    and kw.value.value == 'settings_change' for kw in node.keywords)
        }
        # The named reader: `models.<Forum model>.<allowed column>` and nothing else.
        metadata_columns = {
            id(node.value) for node in ast.walk(tree) if relative == METADATA_READER
            and isinstance(node, ast.Attribute) and isinstance(node.value, ast.Attribute)
            and isinstance(node.value.value, ast.Name) and node.value.value.id == 'models'
            and node.attr in METADATA_COLUMNS.get(node.value.attr, set())
        }
        for node in ast.walk(tree):
            if id(node) in metadata_log_constructors or id(node) in metadata_columns:
                continue
            value = node.id if isinstance(node, ast.Name) else node.attr if isinstance(node, ast.Attribute) else node.name if isinstance(node, ast.alias) else node.value if isinstance(node, ast.Constant) else None
            if isinstance(value, str) and any(token in value for token in FORUM_SYMBOLS):
                violations.append(f'{relative}:{node.lineno}')
        name = 'backend.' + '.'.join(relative.with_suffix('').parts)
        # main may register the router, but may not consume forum data. Path
        # publication (#172) may import only the write-only discussion seam.
        if relative == Path('path_templates.py') and forum_write_seam_only(path.read_text()):
            continue
        if relative != Path('main.py') and imports(name, path.read_text(), nested=True) & FORUM_FILES:
            violations.append(f'{relative}:forum import')
    assert not violations, f'Forum data reached a non-forum consumer: {violations}'


def test_forum_metadata_reader_is_isolated_from_ai_rag_context_and_exports():
    reader = ROOT / METADATA_READER
    source = reader.read_text()
    assert imports("backend.forum_completion", source, nested=True) == {"backend.models"}
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, (ast.Import, ast.ImportFrom)) and not getattr(node, 'level', 0):
            modules = [alias.name for alias in node.names] if isinstance(node, ast.Import) else [node.module or '']
            assert all(item.split('.')[0] == 'sqlalchemy' for item in modules), modules
    graph = {}
    for path in ROOT.rglob('*.py'):
        relative = path.relative_to(ROOT)
        if relative.parts[0] in {'tests', '.venv'}:
            continue
        name = 'backend.' + '.'.join(relative.with_suffix('').parts)
        graph[name] = imports(name, path.read_text(), nested=True)
    importers = {name for name, targets in graph.items() if "backend.forum_completion" in targets}
    assert importers == {"backend.path_step_types"}
    # Everything that can load the reader, at any depth: class paths and their
    # administration seams only, never chat, RAG, context builders, exports or PDFs.
    reach, changed = {"backend.forum_completion"}, True
    while changed:
        found = {name for name, targets in graph.items() if name not in reach and targets & reach}
        reach |= found
        changed = bool(found)
    # The reader returns metadata only (checked above), so reach grows with the
    # class-path features that import path_step_types. Decision C (2026-12-09):
    # `resume` reads the student's own forum metadata for the «Riprendi il filo»
    # UI cards, and only `routes.orientation` computes it. The orientation prompt
    # builder does NOT import resume, so chat/AI/RAG/PDF stay out of this reach;
    # `test_resume_keeps_forum_in_the_ui_but_never_in_the_ai_prompt` proves the
    # forum content never reaches the prompt. Any other new importer is a
    # deliberate, reviewed change.
    forbidden = {"backend.chat_logic", "backend.ai_service", "backend.rag_index", "backend.pdf_generator",
                 "backend.routes.site_chat", "backend.routes.survey", "backend.routes.chat", "backend.routes.forum"}
    assert not reach & forbidden, sorted(reach & forbidden)
    assert reach == {
        "backend.forum_completion",
        "backend.path_step_types",
        "backend.resume",
        "backend.results_deep_dive",
        "backend.questionnaire_entry",
        "backend.path_templates",
        "backend.path_activity",
        "backend.class_council",
        "backend.class_noticing",
        "backend.prompt_health",
        "backend.prompt_health_llm",
        "backend.telegram_state",
        "backend.main",
        "backend.routes.admin",
        "backend.routes.administration_plans",
        "backend.routes.assignment_work",
        "backend.routes.assignments",
        "backend.routes.class_council",
        "backend.routes.class_meetings",
        "backend.routes.class_paths",
        "backend.routes.frozen_sessions",
        "backend.routes.futuro",
        "backend.routes.goals",
        "backend.routes.groups",
        "backend.routes.orientation",
        "backend.routes.path_templates",
        "backend.routes.prompt_health",
        "backend.routes.telegram",
    }


def test_exports_and_pdf_do_not_query_or_include_forum_content():
    import asyncio
    from sqlalchemy import event
    from backend import models
    from backend.routes import admin, survey
    from backend.pdf_generator import generate_questionnaire_pdf
    from backend.tests.artifact_database import artifact_session

    with artifact_session() as db:
        group = models.StudentGroup(code='GR-PRIVACY', name='Synthetic privacy class', owner_username='owner')
        db.add(group)
        db.flush()
        topic = models.ForumTopic(group_id=group.id, title='FORUM_PRIVATE_TITLE_C4', body='FORUM_PRIVATE_BODY_C4',
                                  author_username='owner', author_display_name='FORUM_PRIVATE_NAME_C4')
        db.add(topic)
        db.flush()
        db.add(models.ForumPost(topic_id=topic.id, author_username='student', author_display_name='Student', body='FORUM_PRIVATE_REPLY_C4'))
        db.commit()
        statements = []
        connection = db.get_bind()
        def record_sql(_, __, statement, ___, ____, _____):
            statements.append(statement.lower())
        event.listen(connection, 'before_cursor_execute', record_sql)
        try:
            identity = {'username': 'owner', 'is_admin': True, 'is_researcher': False}
            research = asyncio.run(survey.export_validation_csv(instrument_code=None, locale=None, version_label=None, current_user=identity, db=db))
            results = asyncio.run(survey.get_questionnaire_results(questionnaire_type=None, current_user=identity, db=db))
            assert results == []
            training = asyncio.run(admin.admin_export_training_jsonl(instrument_code=None, locale=None, phase=None, status=None, current_user=identity, db=db))
            logs = asyncio.run(admin.export_logs(format='json', current_user=identity, db=db))
            pdf = generate_questionnaire_pdf(questionnaire_type='QSA', scores={}, session_id='synthetic', submitted_at=None,
                                             summary_text='Synthetic summary', messages=[], language='en')
            payloads = [research.body, logs.body, training.body, pdf.getvalue()]
            assert all(b'FORUM_PRIVATE_' not in payload for payload in payloads)
            assert all(not any(table in statement for table in ['forum_topics', 'forum_posts', 'forum_reads', 'forum_moderation_log']) for statement in statements)
        finally:
            event.remove(connection, 'before_cursor_execute', record_sql)


def test_resume_keeps_forum_in_the_ui_but_never_in_the_ai_prompt():
    """Decision C: «Riprendi il filo» shows forum cards, but forum titles, posts
    and reads never reach the orientation prompt or any AI/RAG/PDF/export context."""
    from backend import models, orientation
    from backend.resume import build_resume
    from backend.tests.artifact_database import artifact_session

    with artifact_session() as db:
        group = models.StudentGroup(code='GR-FORUM-PROMPT', name='Synthetic',
                                    owner_username='teacher', is_active=True)
        db.add(group)
        db.flush()
        db.add(models.GroupMembership(group_id=group.id, username='forum.student'))
        topic = models.ForumTopic(
            group_id=group.id, title='FORUM_TITLE_IN_PROMPT_C', body='FORUM_BODY_C',
            author_username='forum.student', author_display_name='Student', status='published')
        db.add(topic)
        db.flush()
        db.add(models.ForumPost(
            topic_id=topic.id, author_username='other', author_display_name='Other',
            body='FORUM_REPLY_C', status='published'))
        db.commit()

        overview = build_resume(db, 'forum.student')
        assert any(item['kind'] == 'forum' for item in overview['items']), 'UI keeps the forum cards'
        prompt = orientation._resume_prompt(overview['items'])
        assert '[forum]' not in prompt
        for secret in ('FORUM_TITLE_IN_PROMPT_C', 'FORUM_BODY_C', 'FORUM_REPLY_C'):
            assert secret not in prompt

        prepared = orientation.prepare_turn(
            db, 'Ciao', 'it', None, None, 'forum.student', resume_overview=overview)
        assert 'FORUM_TITLE_IN_PROMPT_C' not in prepared.system_prompt
        assert 'FORUM_TITLE_IN_PROMPT_C' not in prepared.message
