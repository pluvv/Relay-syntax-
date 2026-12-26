"""Populate a fresh local database with explicitly synthetic campus reports."""
from app.domain import ReportCreate, WorkOrderCreate
from app.store import Store

SAMPLES = [
    ReportCreate(title="DEMO — Water near north stairwell", description="A wet patch is spreading along the landing wall after rainfall.", category="Facilities", location_label="North block · Level 2"),
    ReportCreate(title="DEMO — Ceiling stain outside seminar room", description="A new damp mark is visible on the corridor ceiling near the stairwell.", category="Facilities", location_label="North block · Level 2"),
    ReportCreate(title="DEMO — Damp corridor floor", description="The corridor floor is damp near the north block stairwell entrance.", category="Facilities", location_label="North block · Level 2"),
    ReportCreate(title="DEMO — Library access door fault", description="The automatic entrance door does not open consistently.", category="Accessibility", location_label="Central library · Ground"),
    ReportCreate(title="DEMO — Projector remote missing", description="The remote control is missing from the seminar room equipment shelf.", category="Equipment", location_label="South block · Room 104"),
]


def main():
    store = Store()
    if store.list_reports():
        print("Database already contains reports; refusing to add duplicate demo data.")
        return
    created = []
    for sample in SAMPLES:
        report = store.create_report(sample)
        created.append(report)
        print(f"Created {report.id}: {report.title}")
    store.create_work_order(created[0].id, WorkOrderCreate(title="Inspect the north stairwell ingress", description="Inspect the landing, trace visible water ingress and record findings for the coordinator.", assignee="Facilities team"), actor="demo-seed")
    store.create_work_order(created[3].id, WorkOrderCreate(title="Assess the library entrance door", description="Check the automatic door sensor and mechanism, then report whether a repair is required.", assignee="Accessibility team"), actor="demo-seed")
    print("Created 2 synthetic work orders for the operations queue.")
    print("Synthetic demo data loaded. These records do not describe real incidents.")


if __name__ == "__main__":
    main()
