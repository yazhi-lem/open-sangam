from .collection import get_collection_profile, list_poets
from .corpus import corpus_stats, get_verse, list_poems, search_verses
from .graph import graph_stats, query_knowledge_graph
from .tinai import get_tinai_context, tinai_stats
from .image import generate_image
from .analysis import analyze_word_etymology, analyze_prosody
from .colophon import get_colophon_metadata
from .crossref import find_parallel_verses
from .research import (
    check_quotation,
    find_similes,
    trace_word,
    get_poet_profile,
    compare_verses,
    analyze_tinai_evidence,
    find_by_feeling,
    build_research_dossier,
    check_new_writing,
)
from .retrieval import retrieve_passages
from .tolerant import tolerant

# The poets call these through a model, which may send a wrong argument type.
get_verse = tolerant(get_verse)
search_verses = tolerant(search_verses)
query_knowledge_graph = tolerant(query_knowledge_graph)
get_tinai_context = tolerant(get_tinai_context)
analyze_word_etymology = tolerant(analyze_word_etymology)
analyze_prosody = tolerant(analyze_prosody)
get_colophon_metadata = tolerant(get_colophon_metadata)
find_parallel_verses = tolerant(find_parallel_verses)
retrieve_passages = tolerant(retrieve_passages)
check_quotation = tolerant(check_quotation)
find_similes = tolerant(find_similes)
trace_word = tolerant(trace_word)
get_poet_profile = tolerant(get_poet_profile)
compare_verses = tolerant(compare_verses)
analyze_tinai_evidence = tolerant(analyze_tinai_evidence)
find_by_feeling = tolerant(find_by_feeling)
build_research_dossier = tolerant(build_research_dossier)
check_new_writing = tolerant(check_new_writing)

__all__ = [
    "get_verse",
    "list_poems",
    "search_verses",
    "get_collection_profile",
    "list_poets",
    "query_knowledge_graph",
    "get_tinai_context",
    "generate_image",
    "analyze_word_etymology",
    "analyze_prosody",
    "get_colophon_metadata",
    "find_parallel_verses",
    "retrieve_passages",
    "check_quotation",
    "find_similes",
    "trace_word",
    "get_poet_profile",
    "compare_verses",
    "analyze_tinai_evidence",
    "find_by_feeling",
    "build_research_dossier",
    "check_new_writing",
    "corpus_stats",
    "graph_stats",
    "tinai_stats",
]

