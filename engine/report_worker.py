import sys

from models.trail_crossing import TrailCrossing

from app import app

from services.report_service import (
    generate_pdf_report
)


def run_report_worker():

    with app.app_context():

        report = generate_pdf_report()

        sys.stdout.buffer.write(
            report.getvalue()
        )

        sys.stdout.buffer.flush()


if __name__ == "__main__":
    run_report_worker()