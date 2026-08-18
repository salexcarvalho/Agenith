"""Domain errors for the Brainstorm canvas (feature 009)."""


class BrainstormDomainError(Exception):
    """Base error for Brainstorm domain violations."""


class CanvasNotFound(BrainstormDomainError):
    """Requested BrainstormCanvas does not exist."""


class CardNotFound(BrainstormDomainError):
    """Requested BrainstormCard does not exist (or not on this canvas)."""


class EdgeNotFound(BrainstormDomainError):
    """Requested BrainstormEdge does not exist (or not on this canvas)."""


class CrossProjectIdeaLink(BrainstormDomainError):
    """A card's referenced Idea belongs to a different Project than the canvas (FR-003)."""


class CrossProjectEdge(BrainstormDomainError):
    """An edge's two cards do not both belong to the same canvas (FR-007)."""


class SelfEdge(BrainstormDomainError):
    """An edge's from_card_id and to_card_id are the same card."""


class LaneHasCards(BrainstormDomainError):
    """Deletion of a Lane is blocked because it still contains one or more cards."""

    def __init__(self, card_count: int):
        super().__init__(f"Lane still contains {card_count} card(s)")
        self.card_count = card_count
