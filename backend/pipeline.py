"""The analyze pipeline: pasted text in, finished result out.

Order:
  a. privacy filter: hide private details, keep the mapping
  b. ask the AI for points (on the filtered text only)
  c. check the points; if some failed the quote check, one retry
  d. add vague-word points, find Missing, build brief/checklist/questions,
     the copy text and the Clarivue Score
  e. put the real values back in every string

Nothing here logs or stores the text.
"""

import time

import ai_read
import builders
import links
import points
import privacy_filter
import replies
import score


def _restore_all(value, mapping):
    """Put real values back into every string, however deeply nested."""
    if isinstance(value, str):
        return privacy_filter.restore(value, mapping)
    if isinstance(value, list):
        return [_restore_all(v, mapping) for v in value]
    if isinstance(value, dict):
        return {k: _restore_all(v, mapping) for k, v in value.items()}
    return value


def analyze(text, client=None, env=None, clock=time.monotonic, retry_skip_after=None):
    """Run the whole pipeline. Return the response dictionary.

    Raises providers.AllProvidersFailed if every AI provider fails.

    client, env: for tests (a fake AI). clock: for tests.
    retry_skip_after: if the first AI call took longer than this many
    seconds, skip the retry and leave the failed points dropped.
    """
    # a. privacy filter
    filtered, mapping = privacy_filter.hide(text)

    # b. the AI call (timed, to decide about the retry)
    started = clock()
    answer = ai_read.read_request(filtered, client=client, env=env)
    took = clock() - started
    project_type = answer["project_type"]

    # c. quote check, then at most one retry
    kept, dropped = points.verify_points(answer["points"], filtered, project_type)
    recovered = []
    retry_allowed = retry_skip_after is None or took <= retry_skip_after
    if dropped and retry_allowed:
        retried = ai_read.retry_dropped(dropped, filtered, client=client, env=env)
        recovered, _ = points.verify_points(retried, filtered, project_type)

    # d. statuses, Missing, builders, score
    result = points.review(kept + recovered, filtered, project_type)
    brief = builders.build_brief(result, project_type)
    checklist = builders.build_checklist(result, project_type)
    # The link flag works on the original text, not the filtered text. No AI.
    found_links = links.find_links(text)
    questions = builders.build_questions(result, project_type, found_links)
    response = {
        "project_type": project_type,
        "provider_used": answer["provider_used"],
        "points": result["kept"],
        "dropped_count": len(dropped) - len(recovered) + len(result["dropped"]),
        "missing": result["missing"],
        "score": score.clarivue_score(result["kept"], project_type),
        "brief": brief,
        "checklist": checklist,
        "questions": questions,
        "links": found_links,
        "text": builders.to_text(brief, checklist, questions),
    }

    # e. put the real values back (the links come from the original text)
    restored = _restore_all(response, mapping)
    restored["links"] = found_links
    return restored


# ---------------------------------------------------------------------------
# Briefback: a client's reply
# ---------------------------------------------------------------------------

def _clean_type(value):
    """The project type from the page. Anything not on the list becomes "other"."""
    value = value.strip().lower() if isinstance(value, str) else ""
    return value if value in ai_read.PROJECT_TYPES else "other"


def reply(project_type, texts, carried, client=None, env=None,
          clock=time.monotonic, retry_skip_after=None):
    """Add a client's reply. Return the response dictionary.

    texts: the first request, the earlier replies, then the new reply last.
    carried: the earlier points the page sent back. They are checked again
    against their own source text (see replies.py), never trusted.

    The AI is asked once, and only about the decisions that are still open
    (no Confirmed point). It never sees the earlier texts. A decision that
    is already Confirmed is never changed. Raises
    providers.AllProvidersFailed if every AI provider fails.
    """
    project_type = _clean_type(project_type)
    new_text = texts[-1]
    source = len(texts) - 1

    # a. the earlier points, checked again by code
    earlier, earlier_dropped = replies.rebuild_earlier(texts[:-1], carried, project_type)
    open_list = replies.open_decisions(earlier, project_type)
    open_keys = {d["key"] for d in open_list}

    # b. privacy filter, then one AI call about the open decisions only
    filtered, mapping = privacy_filter.hide(new_text)
    provider_used = None
    kept, dropped, recovered = [], [], []
    if open_list:
        started = clock()
        answer = ai_read.read_reply(filtered, open_list, client=client, env=env)
        took = clock() - started
        provider_used = answer["provider_used"]

        # c. only open decisions count, then the same quote check, one retry
        wanted = [a for a in answer["answers"] if a.get("category") in open_keys]
        kept, dropped = points.verify_points(wanted, filtered, project_type)
        retry_allowed = retry_skip_after is None or took <= retry_skip_after
        if dropped and retry_allowed:
            retried = ai_read.retry_dropped(dropped, filtered, client=client, env=env)
            retried = [a for a in retried if a.get("category") in open_keys]
            recovered, _ = points.verify_points(retried, filtered, project_type)

    # d. vague words in the reply, then the real values go back in
    new_points = kept + recovered
    with_vague = points.add_vague_points(earlier + new_points, filtered, project_type)
    new_points = with_vague[len(earlier):]
    new_points = [{**p, replies.SOURCE: source} for p in _restore_all(new_points, mapping)]

    # e. Missing, builders, score
    merged = earlier + new_points
    result = {
        "kept": merged,
        "dropped": [],
        "missing": points.find_missing(merged, project_type),
    }
    brief = builders.build_brief(result, project_type)
    checklist = builders.build_checklist(result, project_type)
    # The flag stays: it comes from the first request only, never a reply.
    found_links = links.find_links(texts[0])
    questions = builders.build_questions(result, project_type, found_links)
    return {
        "project_type": project_type,
        "provider_used": provider_used,
        "points": merged,
        "dropped_count": earlier_dropped + len(dropped) - len(recovered),
        "missing": result["missing"],
        "score": score.clarivue_score(merged, project_type),
        "brief": brief,
        "checklist": checklist,
        "questions": questions,
        "links": found_links,
        "text": builders.to_text(brief, checklist, questions),
    }
