"""
Coverage for the layout span keys and grid overflow warnings
(MIT-CAVE/cave_static#741).

`columnSpan`/`rowSpan` are accepted on layout grids and items, must be
positive integers, and grids warn when their items need more columns or rows
than a fixed `numColumns`/`numRows` (the root grid of a pane or modal
defaults to `numColumns: 1`).
"""

import pytest
from cave_utils import Validator

SETTINGS = {"iconUrl": "https://react-icons.mitcave.com/5.4.0"}

PROPS = {key: {"name": key.upper(), "type": "text"} for key in ["a", "b", "c"]}


def get_item_ids(layout):
    if layout.get("type") == "item":
        return {layout["itemId"]}
    return set().union(*[get_item_ids(child) for child in layout.get("data", {}).values()])


def validate_pane(layout):
    # Props the layout does not use are hidden, so they do not trigger the warning about
    # props left out of a layout (MIT-CAVE/cave_utils#126)
    listed = get_item_ids(layout)
    props = {
        key: {**prop, **({} if key in listed else {"display": False})}
        for key, prop in PROPS.items()
    }
    session_data = {
        "settings": SETTINGS,
        "panes": {
            "paneState": {"left": {"type": "pane", "open": "p", "pin": True}},
            "data": {
                "p": {
                    "name": "P",
                    "props": props,
                    "values": {key: "x" for key in PROPS},
                    "layout": layout,
                }
            },
        },
    }
    return Validator(session_data, ignore_keys=["meta"]).log.log


def item(item_id, **keys):
    return {"type": "item", "itemId": item_id, **keys}


def grid(data, **keys):
    return {"type": "grid", "data": data, **keys}


def test_span_keys_are_accepted_on_items_and_grids():
    layout = grid(
        {
            "a": item("a", column=1, row=1, columnSpan=2, rowSpan=2),
            "sub": grid({"b": item("b")}, column=3, row=1, rowSpan=2),
            "c": item("c", columnSpan=3),
        },
        numColumns=3,
    )
    assert validate_pane(layout) == []


@pytest.mark.parametrize("span", [0, -1, True, False])
@pytest.mark.parametrize("key", ["columnSpan", "rowSpan"])
def test_spans_must_be_positive(key, span):
    log = validate_pane(grid({"a": item("a", **{key: span})}, numColumns=3))
    assert len(log) == 1
    assert log[0]["path"] == ["panes", "data", "p", "layout", "data", "a", key]
    assert "must be a positive integer" in log[0]["msg"]


@pytest.mark.parametrize("span", ["2", 1.5])
def test_spans_must_be_integers(span):
    log = validate_pane(grid({"a": item("a", columnSpan=span)}, numColumns=3))
    assert len(log) == 1
    assert "columnSpan" in log[0]["msg"]


def test_overflow_past_a_fixed_num_columns_warns():
    log = validate_pane(
        grid({"a": item("a", column=2, columnSpan=2)}, numColumns=2, numRows="auto")
    )
    assert len(log) == 1
    assert log[0]["path"] == ["panes", "data", "p", "layout"]
    assert "has 2 columns, but its items need 3" in log[0]["msg"]
    assert "not set" not in log[0]["msg"]


def test_auto_placed_span_wider_than_the_grid_warns():
    log = validate_pane(grid({"a": item("a", columnSpan=3)}, numColumns=2))
    assert len(log) == 1
    assert "need 3" in log[0]["msg"]


def test_overflow_past_a_fixed_num_rows_warns():
    log = validate_pane(grid({"a": item("a", row=2, rowSpan=2)}, numColumns="auto", numRows=2))
    assert len(log) == 1
    assert "has 2 rows, but its items need 3" in log[0]["msg"]


def test_pane_root_defaults_to_one_column():
    log = validate_pane(grid({"a": item("a", column=1), "b": item("b", column=2)}))
    assert len(log) == 1
    assert "defaults to 1" in log[0]["msg"]
    assert "need 2" in log[0]["msg"]


def test_nested_grids_default_to_auto():
    layout = grid(
        {"sub": grid({"a": item("a", column=3), "b": item("b", columnSpan=4)})},
        numColumns=1,
    )
    assert validate_pane(layout) == []


@pytest.mark.parametrize("num_columns", [3, "auto"])
def test_items_that_fit_do_not_warn(num_columns):
    layout = grid(
        {
            "a": item("a", column=2, columnSpan=2),
            "b": item("b", columnSpan=3),
            "c": item("c", column=1, containerStyle={"gridColumn": "1 / span 9"}),
        },
        numColumns=num_columns,
    )
    assert validate_pane(layout) == []
