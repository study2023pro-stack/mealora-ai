"""One workspace per Streamlit session."""

from dataclasses import dataclass, field, replace

from src.conversation.responses import Response
from src.conversation.state import Session
from src.planning.shopping import ShoppingList
from src.planning.weekly import DAYS, plan_ingredients

WORKSPACE_KEY = "mealora_workspace"


@dataclass(frozen=True)
class Turn:
    prompt: str
    response: Response


@dataclass
class Workspace:
    page: str = "AI Assistant"
    username: str = ""
    conversation: Session = field(default_factory=Session)
    history: list[Turn] = field(default_factory=list)
    recipe_search: str = ""
    recipe_page: int = 1
    recipe_detail: str | None = None
    detail_origin: str = "Explore Recipes"
    day: str = DAYS[0]
    shopping: ShoppingList = field(default_factory=ShoppingList)
    shopping_filter: str = "All"
    reset_pending: bool = False
    planner_notice: str | None = None

    def new_conversation(self) -> None:
        self.history.clear()
        self.conversation = replace(
            self.conversation, focus=None, duration=None, pending=None, awaiting=None,
        )
        self.planner_notice = None
        self.page = "AI Assistant"

    def sync_shopping(self) -> None:
        plan = self.conversation.plan
        self.shopping.sync(plan_ingredients(plan.slots) if plan else ())

    def update_conversation(self, session: Session) -> None:
        previous = self.conversation.plan
        self.conversation = session
        if session.plan is not previous:
            self.sync_shopping()
