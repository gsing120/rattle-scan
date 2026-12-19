"""Strong contract fixture: specific clauses, named quantities."""

from rattle_ensures import ensures, requires  # illustrative only


@requires(lambda balance, amount: 0 < amount <= balance)
@ensures(lambda result, balance, amount: result == balance - amount and result >= 0)
def transfer(balance, amount):
    """Move amount out of balance.

    Requires: amount positive and covered by balance.
    Ensures: result equals balance minus amount, never negative.
    Assumptions: amounts are integer minor units, single currency.
    """
    return balance - amount
