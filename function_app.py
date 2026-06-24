#azure function entry point — timer-triggered compliance scan.
#schedule: 1st of every month at 06:00 UTC.
#cron expression: 0 0 6 1 * *

import logging
from datetime import datetime, timezone

import azure.functions as func

app = func.FunctionApp()


@app.timer_trigger(
    schedule="0 0 6 1 * *",
    arg_name="timer",
    run_on_startup=False,
)
def compliance_scan_trigger(timer: func.TimerRequest) -> None:
    run_date = datetime.now(timezone.utc)
    logging.info("compliance scan triggered at %s", run_date.isoformat())

    if timer.past_due:
        logging.warning("timer is past due — running immediately.")

    from main import main
    try:
        main()
        logging.info("compliance scan completed successfully.")
    except Exception:
        logging.exception("compliance scan failed.")
        raise


@app.route(route="run-scan", auth_level=func.AuthLevel.FUNCTION, methods=["POST"])
def compliance_scan_http(req: func.HttpRequest) -> func.HttpResponse:
    """Manual trigger for testing — POST with a function key."""
    logging.info("manual compliance scan requested at %s", datetime.now(timezone.utc).isoformat())
    from main import main
    try:
        main()
    except Exception as e:
        logging.exception("manual compliance scan failed.")
        return func.HttpResponse(f"failed: {e}", status_code=500)
    return func.HttpResponse("compliance scan completed", status_code=200)
