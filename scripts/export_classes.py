"""Export CounselorBot classes (structure + questionnaire results) to a folder.

Run inside the SOURCE backend container (uses DATABASE_URL):
    python -I export_classes.py OUT_DIR [--group ID ...]

Writes data.json (read by scripts/import_classes.py), users_mapping.csv and
readable CSV copies. Procedure: docs/operations/class-export-import.md.
"""
import argparse
import csv
import datetime as dt
import decimal
import json
import os
import sys

from sqlalchemy import MetaData, create_engine, select

FORMAT = "counselorbot-class-export"
VERSION = 1


def plain(value):
    if isinstance(value, (dt.datetime, dt.date)):
        return value.isoformat()
    if isinstance(value, decimal.Decimal):
        return float(value)
    return value


def rows(conn, table, where=None):
    query = select(table)
    if where is not None:
        query = query.where(where)
    query = query.order_by(*table.primary_key.columns)
    return [{k: plain(v) for k, v in r._mapping.items()} for r in conn.execute(query)]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("out_dir")
    parser.add_argument("--group", type=int, action="append", help="class id (default: all)")
    args = parser.parse_args()

    engine = create_engine(os.environ["DATABASE_URL"])
    meta = MetaData()
    names = ["student_groups", "class_settings", "group_memberships", "administration_plans",
             "class_paths", "class_path_steps", "questionnaire_results", "user_display_names"]
    meta.reflect(engine, only=names)
    t = meta.tables

    with engine.connect() as conn:
        groups = rows(conn, t["student_groups"], t["student_groups"].c.id.in_(args.group) if args.group else None)
        gids = [g["id"] for g in groups]
        settings = rows(conn, t["class_settings"], t["class_settings"].c.group_id.in_(gids))
        members = rows(conn, t["group_memberships"], t["group_memberships"].c.group_id.in_(gids))
        paths = rows(conn, t["class_paths"], t["class_paths"].c.group_id.in_(gids))
        cs = t["class_path_steps"]  # removed steps only keep old history: not exported
        steps = rows(conn, cs, cs.c.path_id.in_([p["id"] for p in paths]) & cs.c.removed_at.is_(None))
        plan_ids = {s["administration_plan_id"] for s in steps if s["administration_plan_id"]}
        ap = t["administration_plans"]
        plans = rows(conn, ap, ap.c.group_id.in_(gids) | ap.c.id.in_(plan_ids))
        users = sorted({m["username"] for m in members} | {g["owner_username"] for g in groups})
        member_users = sorted({m["username"] for m in members})
        results = rows(conn, t["questionnaire_results"], t["questionnaire_results"].c.username.in_(member_users))
        names_rows = rows(conn, t["user_display_names"], t["user_display_names"].c.username.in_(users))

    for p in plans:  # legacy institute credentials never leave the instance
        p.pop("institution_password", None)

    data = {
        "format": FORMAT,
        "version": VERSION,
        "exported_at": dt.datetime.now(dt.UTC).isoformat(),
        "classes": groups,
        "class_settings": settings,
        "memberships": members,
        "administration_plans": plans,
        "class_paths": paths,
        "class_path_steps": steps,
        "questionnaire_results": results,
        "user_display_names": names_rows,
    }
    os.makedirs(args.out_dir, exist_ok=True)
    with open(os.path.join(args.out_dir, "data.json"), "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)

    def write_csv(name, header, body):
        with open(os.path.join(args.out_dir, name), "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(header)
            w.writerows(body)

    gname = {g["id"]: g["name"] for g in groups}
    write_csv("classi.csv", ["id", "codice", "nome", "scuola", "livello", "docente", "attiva", "creata"],
              [[g["id"], g["code"], g["name"], g["school"], g.get("school_level"), g["owner_username"],
                g["is_active"], g["created_at"]] for g in groups])
    write_csv("iscritti.csv", ["classe_id", "classe", "username", "iscritto_via", "data"],
              [[m["group_id"], gname[m["group_id"]], m["username"], m["joined_via"], m["created_at"]] for m in members])
    write_csv("risultati.csv", ["id", "username", "questionario", "piano_id", "lingua", "data", "punteggi_json"],
              [[r["id"], r["username"], r["questionnaire_type"], r["administration_plan_id"], r.get("locale"),
                r["submitted_at"], json.dumps(r["scores"], ensure_ascii=False)] for r in results])
    write_csv("percorsi.csv", ["percorso_id", "classe", "titolo", "stato", "passo", "tipo", "strumento", "piano_id", "titolo_passo"],
              [[s["path_id"], gname[p["group_id"]], p["title"], p["status"], s["position"], s["step_type"],
                s["tool_key"], s["administration_plan_id"], s["title"]]
               for p in paths for s in sorted(steps, key=lambda x: x["position"]) if s["path_id"] == p["id"]])

    info = {n["username"]: n for n in names_rows}
    owners = {g["owner_username"] for g in groups}
    write_csv("users_mapping.csv", ["source_username", "display_name", "email", "ruolo", "classi", "target_username"],
              [[u, (info.get(u) or {}).get("display_name") or "", (info.get(u) or {}).get("email") or "",
                "docente" if u in owners else "studente",
                "; ".join(sorted({gname[g["id"]] for g in groups if g["owner_username"] == u}
                                 | {gname[m["group_id"]] for m in members if m["username"] == u})), u]
               for u in users])

    print(json.dumps({k: len(v) for k, v in data.items() if isinstance(v, list)}, indent=1))


if __name__ == "__main__":
    sys.exit(main())
