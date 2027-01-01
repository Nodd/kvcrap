from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from crapette.core.cards import Card
from crapette.core.piles import FrozenError, StockPile, TableauPile, WastePile
from crapette.widgets.board_widget import BoardWidget
from crapette.widgets.card_widget import CardWidget
from crapette.widgets.pile_widgets import PileWidget


def _make_card_widget(rank: int, suit: str = "s", player: int = 0) -> SimpleNamespace:
    card = Card(rank, suit, player)
    card.face_up = True
    return SimpleNamespace(
        card=card,
        pile_widget=None,
        center=(0, 0),
        update_image=MagicMock(),
        animate_move_to_pile=MagicMock(),
    )


def _make_pile_widget(pile) -> PileWidget:
    pile_widget = PileWidget()
    pile_widget.set_pile(pile)
    return pile_widget


def test_pile_widget_tracks_card_widgets_and_syncs_backend():
    pile = TableauPile(0)
    pw = _make_pile_widget(pile)
    cw1 = _make_card_widget(1)
    cw2 = _make_card_widget(2)

    assert pw.card_widgets == []
    assert pw.top_card_widget is None

    pw.add_card_widget(cw1)
    pw.add_card_widget(cw2)

    assert pw.card_widgets == [cw1, cw2]
    assert pw.top_card_widget is cw2
    assert list(pile) == [cw1.card, cw2.card]
    assert cw1.pile_widget is pw
    assert cw2.pile_widget is pw

    popped = pw.pop_card()
    assert popped is cw2
    assert pw.card_widgets == [cw1]
    assert pw.top_card_widget is cw1
    assert list(pile) == [cw1.card]


def test_set_pile_resets_card_widgets():
    pw = _make_pile_widget(TableauPile(0))
    pw.add_card_widget(_make_card_widget(1))

    pw.set_pile(TableauPile(1))

    assert pw.card_widgets == []
    assert pw.top_card_widget is None


def test_set_card_widgets_and_clear_cards_sync_backend():
    pile = StockPile(0)
    pw = _make_pile_widget(pile)
    cw1 = _make_card_widget(1)
    cw2 = _make_card_widget(2)

    pw.set_card_widgets([cw2, cw1])

    assert pw.card_widgets == [cw2, cw1]
    assert list(pile) == [cw2.card, cw1.card]
    assert cw1.pile_widget is pw
    assert cw2.pile_widget is pw

    pw.clear_cards()

    assert pw.card_widgets == []
    assert list(pile) == []


def test_frozen_pile_does_not_desync_card_widgets():
    pile = TableauPile(0)
    pw = _make_pile_widget(pile)
    cw1 = _make_card_widget(1)
    cw2 = _make_card_widget(2)
    pw.add_card_widget(cw1)
    pile.freeze()

    with pytest.raises(FrozenError):
        pw.add_card_widget(cw2)
    assert pw.card_widgets == [cw1]
    assert cw2.pile_widget is None

    with pytest.raises(FrozenError):
        pw.pop_card()
    assert pw.card_widgets == [cw1]

    with pytest.raises(FrozenError):
        pw.set_card_widgets([cw2])
    assert pw.card_widgets == [cw1]
    assert cw2.pile_widget is None


def test_board_widget_flip_waste_to_stock_uses_card_widgets():
    stock_widget = _make_pile_widget(StockPile(0))
    waste_widget = _make_pile_widget(WastePile(0))
    cw1 = _make_card_widget(1)
    cw2 = _make_card_widget(2)
    waste_widget.add_card_widget(cw1)
    waste_widget.add_card_widget(cw2)

    board = BoardWidget.__new__(BoardWidget)
    board.game_config = SimpleNamespace(active_player=0)
    board.stock_widgets = [stock_widget]
    board.waste_widgets = [waste_widget]
    board.put_on_top = MagicMock()
    board.update_counts = MagicMock()

    board.flip_waste_to_stock()

    assert waste_widget.card_widgets == []
    assert list(waste_widget.pile) == []
    assert stock_widget.card_widgets == [cw2, cw1]
    assert list(stock_widget.pile) == [cw2.card, cw1.card]
    assert cw1.pile_widget is stock_widget
    assert cw2.pile_widget is stock_widget
    assert not cw1.card.face_up
    assert not cw2.card.face_up
    board.update_counts.assert_called_once()


def test_board_widget_flip_pile_and_place_cards_use_card_widgets():
    pw = _make_pile_widget(TableauPile(0))
    cw1 = _make_card_widget(1)
    cw2 = _make_card_widget(2)
    pw.add_card_widget(cw1)
    pw.add_card_widget(cw2)
    pw.card_pos = lambda index: (index * 10, 5)

    board = BoardWidget.__new__(BoardWidget)
    board.pile_widgets = [pw]
    board.put_on_top = MagicMock()
    board.update_counts = MagicMock()

    board.place_cards()
    assert cw1.center == (0, 5)
    assert cw2.center == (10, 5)

    board.flip_pile(pw)
    assert not cw1.card.face_up
    assert not cw2.card.face_up
    cw1.update_image.assert_called_once()
    cw2.update_image.assert_called_once()
    assert board.put_on_top.call_count == 2
    board.update_counts.assert_called_once()


def test_board_widget_update_counts_uses_card_widgets():
    stock0 = _make_pile_widget(StockPile(0))
    waste0 = _make_pile_widget(WastePile(0))
    crape0 = _make_pile_widget(TableauPile(0))
    stock0.add_card_widget(_make_card_widget(1))
    waste0.add_card_widget(_make_card_widget(2))
    cw_down = _make_card_widget(3)
    cw_down.card.face_up = False
    cw_up = _make_card_widget(4)
    crape0.add_card_widget(cw_down)
    crape0.add_card_widget(cw_up)

    board = BoardWidget.__new__(BoardWidget)
    board.board = SimpleNamespace(NB_PLAYERS=1)
    board.stock_widgets = [stock0]
    board.waste_widgets = [waste0]
    board.crape_widgets = [crape0]
    stock_label = SimpleNamespace(text="")
    crape_label = SimpleNamespace(text="")
    board.ids = {"player0stockcount": stock_label, "player0crapecount": crape_label}

    board.update_counts()

    assert stock_label.text == "1+1"
    assert crape_label.text == "1+1"


def test_card_widget_is_top_uses_pile_widget_top_card_widget():
    pw = _make_pile_widget(TableauPile(0))
    bottom = CardWidget.__new__(CardWidget)
    bottom.card = Card(1, "s", 0)
    bottom.card.face_up = True
    top = CardWidget.__new__(CardWidget)
    top.card = Card(2, "h", 0)
    top.card.face_up = True

    pw.add_card_widget(bottom)
    assert bottom.is_top is True

    pw.add_card_widget(top)
    assert bottom.is_top is False
    assert top.is_top is True

    pw.pop_card()
    assert bottom.is_top is True
