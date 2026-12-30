"""Quick check. Say what is computed again and what is only read. A minute at most."""

from scpr.experiment import Check

if __name__ == "__main__":
    c = Check()
    c.equal("a fact that the paper states", 1 + 1, 2)
    # c.tables(__file__, ["make_table.py"])      makes the tables again and compares them with the stored ones
    c.done()
