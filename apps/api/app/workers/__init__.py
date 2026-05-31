"""Background workers — long-running analysis, embedding, and generation tasks."""

# Use Celery or RQ. Entry points live here; task bodies call services/.
#
# Future:
# from app.workers.analysis_tasks import run_full_analysis
# from app.workers.embedding_tasks import index_code_chunks
