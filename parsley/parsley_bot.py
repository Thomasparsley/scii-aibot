""" import lnn

model = lnn.Model()

# Variablle
x = lnn.Variable('x')

# Predicate declarations
square = lnn.Predicate(name='square')
rectangle = lnn.Predicate(name='rectangle')
foursides = lnn.Predicate(name='foursides')

# Axioms declarations
square_rect = lnn.ForAll(x,
                         lnn.Implies(
                             square(x),
                             rectangle(x),
                             name='square-rect'),
                         name='all-square-rect',
                         world=lnn.World.AXIOM)

rect_foursides = lnn.ForAll(x,
                            lnn.Implies(rectangle(x),
                                        foursides(x),
                                        name='rect-foursides'),
                            name='all-rect-foursides',
                            world=lnn.World.AXIOM)

# Query
query = lnn.Exists(x, foursides(x), name='foursided_objects')

# Add predicates and rules to the model
model.add_formulae(square, rectangle, square_rect, rect_foursides, query)

# Add facts to the model
model.add_facts({'square': {'c': lnn.Fact.TRUE, 'k': lnn.Fact.TRUE}})

# Perform inference
steps, facts_inferred = model.infer()  # Odvození

model.add_facts({'square': {'k': lnn.Fact.FALSE}})

model.print() """

from typing import Callable, Optional, List

STATE_PRINT_DEBUG = True

MAX_WORKER_AMOUNT = 80
MAX_SUPPLY = 200


class Transition:
    """Represents a transition function from one state to another."""

    function: Callable[['ParsleyBot'], bool]
    state: 'State'

    def __init__(
        self,
        function: Callable[['ParsleyBot'], bool],
        state: 'State',
    ):
        self.function = function
        self.state = state


class State:
    """Represents a state of the bot."""

    name: str
    description: str
    transitions: List[Transition]

    def __init__(
        self,
        transitions: List[Transition],
    ):
        self.transitions = transitions

    def next_state(self, bot: 'ParsleyBot') -> Optional['State']:
        for transition in self.transitions:
            if transition.function(bot):
                return transition.state

        return None

    async def do(self, bot: 'ParsleyBot'):
        pass


class ParsleyBot:
    state: State

    class DefendHQ(State):
        name = "DefendHQ"

    class Defend(State):
        name = "Defend"

    class Attack(State):
        name = "Attack"

    class Explore(State):
        name = "Explore"

    class Expand(State):
        name = "Expand"
        description = "Expand"

        async def do(self, bot: 'ParsleyBot'):
            await super().do(bot)

    class Build(State):
        pass

    async def on_step(self, iteration):

        next_state = self.state.next_state(self)

        if next_state is not None:
            if STATE_PRINT_DEBUG:
                print(f"From state {self.state.name} to state {next_state.name}.")

            self.state = next_state

        await self.state.do(self)
