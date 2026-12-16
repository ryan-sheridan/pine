import asyncio

from pine.services.moodle import client, service


def test_get_assignments_maps_and_sorts(monkeypatch):
    async def fake_call(url, token, wsfunction, **params):
        assert wsfunction == "mod_assign_get_assignments"
        return {
            "courses": [
                {
                    "id": 1,
                    "fullname": "Module &amp; One",
                    "shortname": "M1",
                    "assignments": [
                        {
                            "id": 11,
                            "cmid": 21,
                            "name": "Later &amp; task",
                            "duedate": 200,
                            "cutoffdate": 0,
                        },
                        {
                            "id": 12,
                            "cmid": 22,
                            "name": "No deadline",
                            "duedate": 0,
                            "cutoffdate": 0,
                        },
                    ],
                }
            ]
        }

    monkeypatch.setattr(client, "_call", fake_call)
    result = asyncio.run(service.get_assignments("https://m.example.com/", "tok"))

    assert [a["assignment"] for a in result] == ["Later & task", "No deadline"]
    assert result[0]["course"] == "Module & One"
    assert result[0]["due_epoch"] == 200
    assert result[0]["due"] is not None
    assert result[0]["url"] == "https://m.example.com/mod/assign/view.php?id=21"
    assert result[1]["due"] is None
