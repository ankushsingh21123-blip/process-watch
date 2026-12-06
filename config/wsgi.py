import os
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()

# Serverless: create tables on cold start (SQLite lives at DB_PATH, /tmp on Vercel)
try:
    from django.core.management import call_command
    call_command("migrate", run_syncdb=True, verbosity=0)
except Exception:
    pass
