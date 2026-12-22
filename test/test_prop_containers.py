"""
Coverage for the prop `container` values (MIT-CAVE/cave_utils#126).

`"minimal"` is the container the renderer uses by default for `"head"` props,
and it is accepted on props and on layout items.
"""

import pytest
from cave_utils import Validator

SETTINGS = {"iconUrl": "https://react-icons.mitcave.com/5.4.0"}

CONTAINERS = ["vertical", "horizontal", "titled", "untitled", "minimal", "none"]


def validate_pane(prop_keys=None, item_keys=None):
    props = {"a": {"name": "A", "type": "text", **(prop_keys or {})}}
    session_data = {
        "settings": SETTINGS,
        "panes": {
            "paneState": {"left": {"type": "pane", "open": "p", "pin": True}},
            "data": {
                "p": {
                    "name": "P",
                    "props": props,
                    "values": {"a": "x"},
                    "layout": {
                        "type": "grid",
                        "data": {"a": {"type": "item", "itemId": "a", **(item_keys or {})}},
                    },
                }
            },
        },
    }
    return Validator(session_data, ignore_keys=["meta"]).log.log


@pytest.mark.parametrize("container", CONTAINERS)
def test_prop_containers(container):
    assert validate_pane(prop_keys={"container": container}) == []


@pytest.mark.parametrize("container", CONTAINERS)
def test_layout_item_containers(container):
    assert validate_pane(item_keys={"container": container}) == []


@pytest.mark.parametrize("location", ["prop_keys", "item_keys"])
def test_unknown_container(location):
    log = validate_pane(**{location: {"container": "framed"}})
    assert len(log) == 1
    assert "Invalid value(s) selected: ['framed']" in log[0]["msg"]
