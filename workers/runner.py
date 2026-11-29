"""Worker persistente de jobs."""
from __future__ import annotations

import os
import time

from crawler.jobs import claim_job, complete_job, fail_job, recover_abandoned
from crawler.observability import configure_logging, get_logger, set_job_id
from crawler.persistence.database import create_db_engine, make_session_factory

logger = get_logger(__name__)


def _run_crawl(job) -> dict:
    from crawler.cli import main as crawler_main
    from crawler.migrate_sqlite import migrate

    args = ["--only", job.fonte] if job.fonte else []
    code = crawler_main(args)
    source = os.getenv("SQLITE_SOURCE", "agenda.db")
    if code == 0 and os.path.exists(source):
        migrate(source)
    return {"source": job.fonte, "exit_code": code}


def process_one(engine) -> bool:
    factory = make_session_factory(engine)
    with factory() as session:
        recover_abandoned(session)
        session.commit()
        job = claim_job(session)
        if not job:
            return False
        set_job_id(job.id)
        session.commit()
        try:
            if job.tipo == "crawl":
                result = _run_crawl(job)
            else:
                raise ValueError(f"Tipo de job não suportado: {job.tipo}")
            if result.get("exit_code") not in (0, None):
                raise RuntimeError(f"coleta terminou com código {result['exit_code']}")
            complete_job(session, job.id, result)
            session.commit()
            logger.info("job concluído")
            return True
        except Exception as exc:
            session.rollback()
            fail_job(session, job.id, str(exc))
            session.commit()
            logger.exception("job falhou")
            return True


def run(once: bool = False) -> None:
    configure_logging()
    engine = create_db_engine()
    idle = 0
    while True:
        if process_one(engine):
            idle = 0
            continue
        idle += 1
        if once:
            return
        time.sleep(min(30, idle * 2))


if __name__ == "__main__":
    run(once=os.getenv("WORKER_ONCE", "0") == "1")