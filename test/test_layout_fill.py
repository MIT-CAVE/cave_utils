"""
Coverage for props left out of a layout (MIT-CAVE/cave_utils#126).

Grids may omit `data`, in which case they show the props that the layout does
not list. Without such a grid, those props are not shown, and the validator
warns about them, except for props with `display: False`.
"""

import pytest
from cave_utils import Validator

SETTINGS = {"iconUrl": "https://react-icons.mitcave.com/5.4.0"}


def make_props(hidden=()):
    return {
        key: {"name": key.upper(), "type": "text", **({"display": False} if key in hidden else {})}
        for key in ["a", "b", "c"]
    }


def item(item_id):
    return {"type": "item", "itemId": item_id}


def validate_pane(layout, hidden=()):
    props = make_props(hidden)
    pane = {"name": "P", "props": props, "values": {key: "x" for key in props}}
    if layout is not None:
        pane["layout"] = layout
    session_data = {
        "settings": SETTINGS,
        "panes": {
            "paneState": {"left": {"type": "pane", "open": "p", "pin": True}},
            "data": {"p": pane},
        },
    }
    return Validator(session_data, ignore_keys=["meta"]).log.log


def validate_global_outputs(layout):
    props = {key: {"name": key.upper(), "type": "num"} for key in ["a", "b"]}
    session_data = {
        "settings": SETTINGS,
        "globalOutputs": {
            "props": props,
            "values": {key: 1 for key in props},
            "layout": layout,
        },
    }
    return Validator(session_data, ignore_keys=["meta"]).log.log


def validate_map_feature(layout):
    session_data = {
        "settings": SETTINGS,
        "mapFeatures": {
            "data": {
                "f": {
                    "type": "node",
                    "name": "F",
                    "props": {key: {"name": key.upper(), "type": "num"} for key in ["a", "b"]},
                    "layout": layout,
                    "data": {
                        "location": {"latitude": [[0]], "longitude": [[0]]},
                        "valueLists": {"a": [1], "b": [2]},
                    },
                }
            }
        },
    }
    return Validator(session_data, ignore_keys=["meta"]).log.log


def assert_unlisted_warning(log, prop_ids, path):
    assert len(log) == 1
    assert log[0]["level"] == "warning"
    assert log[0]["path"] == path
    assert f"Props {prop_ids} are not shown" in log[0]["msg"]


def test_no_layout():
    assert validate_pane(None) == []


def test_all_listed():
    assert validate_pane({"type": "grid", "data": {k: item(k) for k in "abc"}}) == []


def test_unlisted_props_warn():
    log = validate_pane({"type": "grid", "data": {"a": item("a")}})
    assert_unlisted_warning(log, ["b", "c"], ["panes", "data", "p", "layout"])


def test_hidden_props_do_not_warn():
    assert validate_pane({"type": "grid", "data": {"a": item("a")}}, hidden=["b", "c"]) == []


def test_unlisted_props_in_nested_grids():
    layout = {
        "type": "grid",
        "data": {"a": item("a"), "sub": {"type": "grid", "data": {"b": item("b")}}},
    }
    assert_unlisted_warning(validate_pane(layout), ["c"], ["panes", "data", "p", "layout"])


@pytest.mark.parametrize(
    "fill_grid",
    [
        {"type": "grid"},
        {"type": "grid", "numColumns": 1},
        {"type": "grid", "numColumns": 1, "numRows": 2},
    ],
)
def test_grid_without_data_shows_the_rest(fill_grid):
    layout = {"type": "grid", "numColumns": 2, "data": {"a": item("a"), "rest": fill_grid}}
    assert validate_pane(layout) == []


@pytest.mark.parametrize(
    "fill_grids, unlisted",
    [
        # One cell for two props: the last one in `props` order is not shown
        ([{"numColumns": 1, "numRows": 1}], ["c"]),
        # Two fixed grids with room for both
        ([{"numColumns": 1, "numRows": 1}, {"numColumns": 1, "numRows": 1}], []),
        # A fixed grid, then an `auto` one that takes the rest
        ([{"numColumns": 1, "numRows": 1}, {"numColumns": 1}], []),
        # An `auto` grid takes them all, so a fixed one after it stays empty
        ([{"numRows": 2}, {"numColumns": 1, "numRows": 1}], []),
    ],
)
def test_fixed_grids_without_data(fill_grids, unlisted):
    layout = {
        "type": "grid",
        "numColumns": 3,
        "data": {
            "a": item("a"),
            **{f"fill{i}": {"type": "grid", **grid} for i, grid in enumerate(fill_grids)},
        },
    }
    log = validate_pane(layout)
    if unlisted:
        assert_unlisted_warning(log, unlisted, ["panes", "data", "p", "layout"])
    else:
        assert log == []


def test_fixed_root_grid_without_data():
    log = validate_pane({"type": "grid", "numColumns": 2, "numRows": 1})
    assert_unlisted_warning(log, ["c"], ["panes", "data", "p", "layout"])


def test_root_grid_without_data():
    assert validate_pane({"type": "grid", "numColumns": 2}) == []


def test_global_outputs_warn():
    log = validate_global_outputs({"type": "grid", "data": {"a": item("a")}})
    assert_unlisted_warning(log, ["b"], ["globalOutputs", "layout"])


def test_map_features_warn():
    log = validate_map_feature({"type": "grid", "data": {"a": item("a")}})
    assert_unlisted_warning(log, ["b"], ["mapFeatures", "data", "f", "layout"])
