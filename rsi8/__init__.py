"""RSI-8: the improver is what gets improved, and it is scored on its job.

Built on the core of RSI-7 (``rsi7/``): a rule that searches over vectors of numbers, written as
171 numbers itself. RSI-7 selected such a rule for solving problems and found that it did not
become a better improver of rules. Here a rule is selected for improving rules (level 1), and it
searches for its own successor on that criterion (level 2). See ``rsi8/README.md``.
"""
