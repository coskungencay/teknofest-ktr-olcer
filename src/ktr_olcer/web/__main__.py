"""`python -m ktr_olcer.web` — yerel geliştirme sunucusunu başlatır."""

from __future__ import annotations

import os


def main() -> None:
    import uvicorn

    host = os.getenv("KTR_WEB_HOST", "127.0.0.1")
    port = int(os.getenv("KTR_WEB_PORT", "8000"))
    reload = os.getenv("KTR_WEB_RELOAD", "false").lower() in {"1", "true", "yes"}
    print(f"KTR Ölçer web: http://{host}:{port}  (API: /api , docs: /docs)")
    uvicorn.run("ktr_olcer.web.app:app", host=host, port=port, reload=reload)


if __name__ == "__main__":
    main()
