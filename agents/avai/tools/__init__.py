from .collection import get_collection_profile, list_poets
from .corpus import corpus_stats, get_verse, list_poems, search_verses
from .graph import graph_stats, query_knowledge_graph
from .tinai import get_tinai_context, tinai_stats
from .image import generate_image
from .analysis import analyze_word_etymology, analyze_prosody
from .colophon import get_colophon_metadata
from .crossref import find_parallel_verses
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
    "corpus_stats",
    "graph_stats",
    "tinai_stats",
]

