from app.processing.deduplicator import merge_jobs
from app.processing.normalizer import normalize_job
from app.processing.remote_filter import classify_remote
from app.processing.salary_parser import parse_salary_text

__all__ = ["normalize_job", "classify_remote", "parse_salary_text", "merge_jobs"]
