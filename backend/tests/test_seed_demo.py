from app.store import Store
from scripts import seed_demo


def test_seed_demo_creates_reports_and_work_orders_once(monkeypatch, tmp_path, capsys):
    database = tmp_path / "seed.sqlite3"
    monkeypatch.setenv("RELAY_DB_PATH", str(database))
    seed_demo.main()
    first = Store(database)
    reports = first.list_reports()
    orders = first.list_work_orders()
    assert len(reports) == 5
    assert len(orders) == 2
    assert all(report.title.startswith("DEMO") for report in reports)
    assert {order.assignee for order in orders} == {"Facilities team", "Accessibility team"}
    seed_demo.main()
    assert len(Store(database).list_reports()) == 5
    assert len(Store(database).list_work_orders()) == 2
