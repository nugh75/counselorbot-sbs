"""Import a CounselorBot class export into this instance.

Run inside the TARGET backend container (uses DATABASE_URL):
    python -I import_classes.py EXPORT_DIR             # preview: everything runs, then ROLLBACK
    python -I import_classes.py EXPORT_DIR --apply     # real import (COMMIT)

EXPORT_DIR holds data.json and users_mapping.csv (edit the target_username column;
an empty target_username excludes that person). Re-running is safe: classes and plans
with the same code and name, existing memberships, paths with the same title and
identical results are reused, not duplicated.
Procedure: docs/operations/class-export-import.md.
"""
import argparse
import csv
import datetime as dt
import json
import os
import secrets
import string
import sys

from sqlalchemy import MetaData, create_engine, null, select
from sqlalchemy.sql import sqltypes

SKIPPED_STEP_TYPES = {"meeting", "forum", "assignment"}  # their class objects are not exported


def new_code(prefix):
    return prefix + "".join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(6))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("export_dir")
    parser.add_argument("--apply", action="store_true", help="commit (default: preview + rollback)")
    args = parser.parse_args()

    with open(os.path.join(args.export_dir, "data.json"), encoding="utf-8") as fh:
        data = json.load(fh)
    if data.get("format") != "counselorbot-class-export" or data.get("version") != 1:
        sys.exit("data.json: unknown format/version")
    with open(os.path.join(args.export_dir, "users_mapping.csv"), encoding="utf-8", newline="") as fh:
        mapping = {r["source_username"]: (r["target_username"] or "").strip() or None for r in csv.DictReader(fh)}

    engine = create_engine(os.environ["DATABASE_URL"])
    meta = MetaData()
    meta.reflect(engine, only=["student_groups", "class_settings", "group_memberships", "administration_plans",
                               "class_paths", "class_path_steps", "questionnaire_results", "user_display_names"])
    t = meta.tables
    report = []
    counts = {}

    def bump(key):
        counts[key] = counts.get(key, 0) + 1

    def prepare(table, row, drop=("id",), **override):
        """Keep only columns the target has; ISO strings back to dates."""
        out = {}
        for key, value in {**row, **override}.items():
            if key in drop or key not in table.c:
                continue
            col_type = table.c[key].type
            if isinstance(value, str) and isinstance(col_type, sqltypes.DateTime):
                value = dt.datetime.fromisoformat(value)
            elif isinstance(value, str) and isinstance(col_type, sqltypes.Date):
                value = dt.date.fromisoformat(value)
            elif value is None and isinstance(col_type, sqltypes.JSON):
                value = null()  # SQL NULL, not the JSON literal null
            out[key] = value
        return out

    def insert(conn, table, values):
        return conn.execute(table.insert().values(**values).returning(*table.primary_key.columns)).scalar()

    def mapped(username):
        return mapping.get(username) if username else None

    with engine.connect() as conn:
        tx = conn.begin()
        sg, ap, cp, st = t["student_groups"], t["administration_plans"], t["class_paths"], t["class_path_steps"]

        # 1. classes
        group_map, reused_groups = {}, set()
        for g in data["classes"]:
            owner = mapped(g["owner_username"])
            if not owner:
                report.append(f"CLASSE ESCLUSA «{g['name']}»: il docente {g['owner_username']} non ha target_username")
                continue
            same = conn.execute(select(sg.c.id, sg.c.name).where(sg.c.code == g["code"])).first()
            if same and same.name == g["name"]:
                group_map[g["id"]] = same.id
                reused_groups.add(same.id)
                bump("classi già presenti")
                continue
            code = g["code"] if not same else new_code("GR-")
            image = g.get("image_url")
            if image and image.startswith("/api/groups/"):  # uploaded file stays on the source server
                report.append(f"Classe «{g['name']}»: immagine caricata non trasferita, ricaricala")
                image = None
            group_map[g["id"]] = insert(conn, sg, prepare(sg, g, code=code, owner_username=owner,
                                                          institution_id=None, image_url=image))
            bump("classi create")
            if code != g["code"]:
                report.append(f"Classe «{g['name']}»: codice {g['code']} già usato qui, nuovo codice {code}")

        # 2. class settings (counselor ids differ between instances: not carried over)
        cset = t["class_settings"]
        for s in data["class_settings"]:
            gid = group_map.get(s["group_id"])
            if not gid or conn.execute(select(cset.c.group_id).where(cset.c.group_id == gid)).first():
                continue
            owner = next(mapped(g["owner_username"]) for g in data["classes"] if g["id"] == s["group_id"])
            conn.execute(cset.insert().values(**prepare(
                cset, s, drop=(), group_id=gid, disabled_counselor_ids=[], default_counselor_id=None,
                locked_counselor_ids={}, revision=1, updated_by=owner)))
            bump("impostazioni classe")

        # 3. memberships
        gm = t["group_memberships"]
        for m in data["memberships"]:
            gid, user = group_map.get(m["group_id"]), mapped(m["username"])
            if not gid or not user:
                if gid:
                    bump("iscritti esclusi (senza target_username)")
                continue
            if conn.execute(select(gm.c.id).where(gm.c.group_id == gid, gm.c.username == user)).first():
                bump("iscritti già presenti")
                continue
            insert(conn, gm, prepare(gm, m, group_id=gid, username=user))
            bump("iscritti aggiunti")

        # 4. administration plans (institute link and credentials stay on the source instance)
        plan_map = {}
        for p in data["administration_plans"]:
            gid = group_map.get(p["group_id"]) if p["group_id"] else None
            if p["group_id"] and not gid:
                continue
            same = conn.execute(select(ap.c.id, ap.c.title, ap.c.group_id).where(ap.c.code == p["code"])).first()
            if same and same.title == p["title"] and same.group_id == gid:
                plan_map[p["id"]] = same.id
                bump("piani già presenti")
                continue
            code = p["code"] if not same else new_code("AP-")
            plan_map[p["id"]] = insert(conn, ap, prepare(
                ap, p, code=code, group_id=gid, institution_id=None, institution_link_state="unlinked",
                reconciliation_reason=None, institution_code=None, institution_password=None,
                created_by_username=mapped(p.get("created_by_username")) or next(
                    (mapped(g["owner_username"]) for g in data["classes"] if g["id"] == p["group_id"]), None)))
            bump("piani di somministrazione creati")
            if p.get("institution_id"):
                report.append(f"Piano «{p['title']}» ({code}): era collegato a un istituto, qui è senza istituto")

        # 5. questionnaire results (dedup: same person, type, date and scores)
        qr = t["questionnaire_results"]
        for r in data["questionnaire_results"]:
            user = mapped(r["username"])
            if not user:
                bump("risultati esclusi (senza target_username)")
                continue
            values = prepare(qr, r, username=user, research_contact_id=None,
                             administration_plan_id=plan_map.get(r["administration_plan_id"]))
            dup = conn.execute(select(qr.c.id, qr.c.scores).where(
                qr.c.username == user, qr.c.questionnaire_type == r["questionnaire_type"],
                qr.c.submitted_at.is_(None) if values.get("submitted_at") is None
                else qr.c.submitted_at == values["submitted_at"])).all()
            if any(d.scores == r["scores"] for d in dup):
                bump("risultati già presenti")
                continue
            insert(conn, qr, values)
            bump("risultati importati")

        # 6. class paths and steps
        for p in data["class_paths"]:
            gid = group_map.get(p["group_id"])
            if not gid:
                continue
            if gid in reused_groups and conn.execute(
                    select(cp.c.id).where(cp.c.group_id == gid, cp.c.title == p["title"])).first():
                bump("percorsi già presenti")
                continue
            path_id = insert(conn, cp, prepare(cp, p, group_id=gid, template_id=None, template_revision=None,
                                               created_by=mapped(p["created_by"]) or next(
                                                   mapped(g["owner_username"]) for g in data["classes"]
                                                   if g["id"] == p["group_id"])))
            bump("percorsi creati")
            step_map, position = {}, 0
            for s in sorted((s for s in data["class_path_steps"] if s["path_id"] == p["id"]), key=lambda s: s["position"]):
                if s["step_type"] in SKIPPED_STEP_TYPES:
                    report.append(f"Percorso «{p['title']}»: passo {s['position']} ({s['step_type']}"
                                  f"{' «' + s['title'] + '»' if s['title'] else ''}) non importato, ricrealo a mano")
                    continue
                if s["step_type"] == "questionnaire_administration" and s["administration_plan_id"] not in plan_map:
                    report.append(f"Percorso «{p['title']}»: passo {s['position']} senza piano, non importato")
                    continue
                results_step = None
                if s["results_step_id"]:  # deep dive: an earlier step of the same path
                    results_step = step_map.get(s["results_step_id"])
                    if not results_step:
                        report.append(f"Percorso «{p['title']}»: passo {s['position']} rimanda a un passo "
                                      "non importato, non importato")
                        continue
                position += 1
                step_map[s["id"]] = insert(conn, st, prepare(
                    st, s, path_id=path_id, position=position, results_step_id=results_step,
                    administration_plan_id=plan_map.get(s["administration_plan_id"]), assignment_id=None,
                    topic_id=None, meeting_id=None, follows_step_id=None, template_step_id=None))
                bump("passi creati")

        # 7. display names and emails of mapped people, when unknown here
        dn = t["user_display_names"]
        for n in data["user_display_names"]:
            user = mapped(n["username"])
            if user and not conn.execute(select(dn.c.username).where(dn.c.username == user)).first():
                conn.execute(dn.insert().values(**prepare(dn, n, drop=(), username=user)))
                bump("nomi utente")

        for line in report:
            print("-", line)
        print(json.dumps(counts, ensure_ascii=False, indent=1))
        if args.apply:
            tx.commit()
            print("IMPORT COMPLETATO (commit).")
        else:
            tx.rollback()
            print("ANTEPRIMA: nessuna modifica salvata. Rilancia con --apply per importare.")


if __name__ == "__main__":
    main()
