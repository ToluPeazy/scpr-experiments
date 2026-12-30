"""Run cvc5 on an SMT-LIB file through its Python package. Usage: python cvc5_run.py FILE"""

import sys

import cvc5

tm = cvc5.TermManager()
solver = cvc5.Solver(tm)
solver.setOption("incremental", "true")
parser = cvc5.InputParser(solver)
parser.setFileInput(cvc5.InputLanguage.SMT_LIB_2_6, sys.argv[1])
symbols = parser.getSymbolManager()
while not (command := parser.nextCommand()).isNull():
    print(command.invoke(solver, symbols), end="")
