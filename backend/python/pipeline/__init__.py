"""pipeline — non-destructive guards around the corpus data files.

Sibling of ``normalizer`` / ``knowledge`` / ``scraper`` in backend/python. The
``data/pipeline/`` directory holds the state files these guards read and write;
the code lives here so it can be run as ``python -m pipeline.<module>`` from
backend/python, matching ``python -m knowledge.build_graph``.
"""
